/** Native DeepSeek Harness tools for delegating read-only tasks to Codex. */
import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const PACKAGE_DIR = dirname(fileURLToPath(import.meta.url));
const BRIDGE = fileURLToPath(new URL('./server/dsh_mcp.py', import.meta.url));
const LOCAL_CONFIG = new URL('./twinrelay.local.json', import.meta.url);
const DEFAULT_TIMEOUT_MS = 115000;
const MAX_BRIDGE_BYTES = 4 * 1024 * 1024;

export const inject = ['tools'];

function asObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? value : {};
}

function readLocalConfig() {
  try {
    return asObject(JSON.parse(readFileSync(LOCAL_CONFIG, 'utf8')));
  } catch {
    return {};
  }
}

function textSetting(value) {
  return typeof value === 'string' && value.trim() ? value.trim() : '';
}

function resolveSettings(config) {
  const local = readLocalConfig();
  const row = asObject(config);
  const merged = { ...local, ...row };
  const timeout = Number(merged.toolTimeoutMs);
  return {
    python: textSetting(merged.python) || textSetting(process.env.TWINRELAY_PYTHON)
      || (process.platform === 'win32' ? 'python' : 'python3'),
    codex: textSetting(merged.codex) || textSetting(process.env.DSH_BRIDGE_CODEX),
    toolTimeoutMs: Number.isFinite(timeout) && timeout >= 1000 && timeout <= 300000
      ? timeout
      : DEFAULT_TIMEOUT_MS,
  };
}

function stopProcessTree(child) {
  if (!child || child.exitCode !== null || !child.pid) return;
  if (process.platform === 'win32') {
    const killer = spawn('taskkill', ['/pid', String(child.pid), '/T', '/F'], {
      stdio: 'ignore', windowsHide: true,
    });
    killer.once('error', () => child.kill());
    return;
  }
  try {
    process.kill(-child.pid, 'SIGTERM');
  } catch {
    child.kill();
  }
}

function invokeBridge(settings, name, args, signal, timeoutMs, tempRoot) {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new Error('TwinRelay task was cancelled.'));
      return;
    }

    const env = { ...process.env };
    if (settings.codex) env.DSH_BRIDGE_CODEX = settings.codex;
    if (tempRoot) env.TWINRELAY_TMP = tempRoot;

    let child;
    try {
      child = spawn(settings.python, [BRIDGE, '--to-codex', '--call'], {
        cwd: PACKAGE_DIR,
        env,
        windowsHide: true,
        detached: process.platform !== 'win32',
        stdio: ['pipe', 'pipe', 'pipe'],
      });
    } catch (error) {
      reject(new Error(`Could not start TwinRelay's Python bridge: ${error.message}`));
      return;
    }

    let settled = false;
    let stdout = '';
    let stderr = '';
    let timer;

    const onAbort = () => {
      stopProcessTree(child);
      finish(new Error('TwinRelay task was cancelled.'));
    };

    function finish(error, value) {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      signal?.removeEventListener('abort', onAbort);
      if (error) reject(error);
      else resolve(value);
    }

    signal?.addEventListener('abort', onAbort, { once: true });
    if (signal?.aborted) {
      onAbort();
      return;
    }

    timer = setTimeout(() => {
      stopProcessTree(child);
      finish(new Error(`TwinRelay task timed out after ${Math.round(timeoutMs / 1000)} seconds.`));
    }, timeoutMs);
    timer.unref?.();

    child.stdout.setEncoding('utf8');
    child.stderr.setEncoding('utf8');
    child.stdout.on('data', (chunk) => {
      if (stdout.length < MAX_BRIDGE_BYTES) stdout += chunk.slice(0, MAX_BRIDGE_BYTES - stdout.length);
    });
    child.stderr.on('data', (chunk) => {
      if (stderr.length < 4000) stderr += chunk.slice(0, 4000 - stderr.length);
    });
    child.stdin.on('error', () => {});
    child.stdin.end(JSON.stringify({ name, arguments: args }));

    child.once('error', (error) => {
      finish(new Error(`Could not start TwinRelay's Python bridge: ${error.message}`));
    });
    child.once('close', (code, exitSignal) => {
      if (settled) return;
      let parsed;
      try {
        parsed = JSON.parse(stdout.trim() || 'null');
      } catch {
        parsed = null;
      }
      if (!parsed || !Array.isArray(parsed.content)) {
        const detail = (stderr.trim() || `exit ${code ?? exitSignal ?? 'unknown'}`).slice(0, 1000);
        finish(new Error(`TwinRelay bridge returned no valid result (${detail}).`));
        return;
      }
      const text = parsed.content
        .filter((block) => block?.type === 'text' && typeof block.text === 'string')
        .map((block) => block.text)
        .join('\n');
      const data = asObject(parsed.structuredContent);
      if (parsed.isError) {
        if (data.error && typeof data.error === 'object') {
          finish(null, { text, data });
          return;
        }
        finish(new Error(text || 'TwinRelay task failed.'));
        return;
      }
      finish(null, { text, data: Object.keys(data).length ? data : { text } });
    });
  });
}

const OUTPUT = {
  schema: {
    type: 'object',
    properties: {
      text: { type: 'string' },
      data: { type: 'object', additionalProperties: true },
    },
    required: ['text', 'data'],
    additionalProperties: false,
  },
  render: (_args, value) => [{ type: 'text', text: value.text }],
};

const TASK_FIELDS = {
  task: {
    type: 'string', minLength: 1, maxLength: 16000,
    description: 'The self-contained task for Codex to complete.',
  },
  label: {
    type: 'string', maxLength: 80,
    description: 'Optional caller-side label. It is not sent to Codex.',
  },
  workspace: {
    type: 'string',
    description: 'Existing absolute directory where Codex starts. It is not a file-access boundary; omit to use a temporary directory.',
  },
};

function taskSchema() {
  return {
    type: 'object',
    properties: structuredClone(TASK_FIELDS),
    required: ['task'],
    additionalProperties: false,
  };
}

async function tempRootFor(ctx, exec) {
  const workingDirectory = typeof ctx.get === 'function' ? ctx.get('workingDirectory') : undefined;
  if (!workingDirectory || !exec?.agent) return '';
  try {
    return await workingDirectory.ensure(exec.agent, exec.signal);
  } catch {
    return '';
  }
}

function makeTools(settings, ctx) {
  const timeoutMs = settings.toolTimeoutMs + 5000;
  const call = (name, args, signal, tempRoot) => invokeBridge(
    settings, name, asObject(args), signal, settings.toolTimeoutMs, tempRoot,
  );
  const execute = (name) => async (args, exec) => {
    const tempRoot = await tempRootFor(ctx, exec);
    return call(name, args, exec?.signal, tempRoot);
  };
  const common = { output: OUTPUT, timeoutMs, isConcurrencySafe: () => true };

  return [
    {
      ...common,
      name: 'twinrelay_run_task',
      description: 'Send one read-only review or analysis task to Codex and return its final answer. '
        + 'Codex works in a read-only sandbox, cannot edit files, and cannot hand the task back through TwinRelay. '
        + 'The task and any context Codex reads may be sent to OpenAI and use your Codex allowance.',
      parameters: taskSchema(),
      execute: execute('run_task'),
    },
    {
      ...common,
      name: 'twinrelay_run_batch',
      description: 'Send one to three independent read-only tasks to Codex concurrently. '
        + 'Results keep input order, and one failed task does not discard successful answers. '
        + 'Each task is a separate Codex model run.',
      parameters: {
        type: 'object',
        properties: {
          tasks: {
            type: 'array', minItems: 1, maxItems: 3,
            description: 'Independent tasks to run concurrently. Results preserve this order.',
            items: taskSchema(),
          },
        },
        required: ['tasks'],
        additionalProperties: false,
      },
      execute: execute('run_batch'),
    },
    {
      ...common,
      name: 'twinrelay_compare_answers',
      description: 'Use only when the user explicitly asks for independent answers from both Codex and a separate '
        + 'DeepSeek Harness run. Sends the same task to both concurrently and keeps both answers and failures separate. '
        + 'This starts two model runs.',
      parameters: taskSchema(),
      execute: execute('compare_answers'),
    },
    {
      ...common,
      name: 'twinrelay_relay_message',
      description: 'Start or continue a persistent, read-only TwinRelay conversation with Codex or '
        + 'DeepSeek Harness. Omit conversation_id to create one and reuse the returned ID in either app. '
        + 'Only linked conversation excerpts are shared. This calls a model.',
      parameters: {
        type: 'object',
        properties: {
          ...structuredClone(TASK_FIELDS),
          conversation_id: {
            type: 'string', format: 'uuid',
            description: 'Existing linked conversation ID to continue. Omit to create a new conversation.',
          },
          target: {
            type: 'string', enum: ['codex', 'deepseek-harness'],
            description: 'Agent to answer this turn. Defaults to Codex.',
          },
        },
        required: ['task'],
        additionalProperties: false,
      },
      execute: execute('relay_message'),
    },
    {
      ...common,
      name: 'twinrelay_conversation_info',
      description: 'Look up a linked TwinRelay conversation by its TwinRelay UUID or by a native Codex/DSH session ID '
        + 'stored in the link. Omit conversation_id to list every linked conversation, optionally filtered by a '
        + 'case-insensitive workspace path substring. Returns workspace, native session IDs, turn count, and recent '
        + 'turn times locally without calling a model. A standalone native session that was never linked is not a '
        + 'TwinRelay conversation.',
      parameters: {
        type: 'object',
        properties: {
          conversation_id: {
            type: 'string', minLength: 1,
            description: 'TwinRelay UUID returned by twinrelay_relay_message, or a native session ID stored in a link.',
          },
          workspace: {
            type: 'string',
            description: 'When listing, keep only linked workspaces containing this path text (case-insensitive).',
          },
          scope: {
            type: 'string', enum: ['current', 'all'],
            description: 'Search only the active data root or every explicitly registered root. Defaults to current.',
          },
          include_archived: {
            type: 'boolean',
            description: 'Include archived links when listing. Defaults to false.',
          },
        },
        additionalProperties: false,
      },
      execute: execute('conversation_info'),
    },
    {
      ...common,
      name: 'twinrelay_preview_task',
      description: 'Preview where a task would go, its starting directory, limits, and character count without '
        + 'contacting a model. The prompt is not returned.',
      parameters: taskSchema(),
      execute: execute('preview_task'),
    },
    {
      ...common,
      name: 'twinrelay_connection_status',
      description: 'Check how TwinRelay resolves the local Codex executable, including a stale configured path, PATH, '
        + 'and current Codex Desktop version directories. Does not call a model or check login and network access.',
      parameters: {
        type: 'object', properties: {}, additionalProperties: false,
      },
      execute: execute('connection_status'),
    },
    {
      ...common,
      name: 'twinrelay_doctor',
      description: 'Run a local TwinRelay health check covering Python, Codex discovery, DSH host, registered data '
        + 'roots, desktop connector, and recent bridge failures. Does not call a model.',
      parameters: {
        type: 'object', properties: {}, additionalProperties: false,
      },
      execute: execute('doctor'),
    },
    {
      ...common,
      name: 'twinrelay_update_conversation',
      description: 'Update a linked conversation label or archived flag without deleting files or native history. '
        + 'Archived links are hidden from default listings but can still be continued.',
      parameters: {
        type: 'object',
        properties: {
          conversation_id: { type: 'string', format: 'uuid' },
          label: { type: 'string', maxLength: 80, description: 'New label; an empty string clears it.' },
          archived: { type: 'boolean' },
          scope: { type: 'string', enum: ['current', 'all'] },
        },
        required: ['conversation_id'],
        additionalProperties: false,
      },
      execute: execute('update_conversation'),
    },
    {
      ...common,
      name: 'twinrelay_link_conversation',
      description: 'Adopt an existing native session into a new TwinRelay link without calling a model or copying '
        + 'history. This release validates Codex local session metadata; DSH native-session adoption is not yet available.',
      parameters: {
        type: 'object',
        properties: {
          target: { type: 'string', enum: ['codex', 'deepseek-harness'] },
          session_id: { type: 'string', minLength: 1, maxLength: 200 },
          workspace: { type: 'string', description: 'Existing absolute workspace directory recorded by the native session.' },
          label: { type: 'string', maxLength: 80 },
        },
        required: ['target', 'session_id', 'workspace'],
        additionalProperties: false,
      },
      execute: execute('link_conversation'),
    },
    {
      ...common,
      name: 'twinrelay_register_data_root',
      description: 'Explicitly register, relabel, or unregister a TwinRelay data root for scope=all lookups. '
        + 'Unregistering never deletes conversation files.',
      parameters: {
        type: 'object',
        properties: {
          path: { type: 'string', description: 'TwinRelay data home or its conversations directory. Defaults to the active root.' },
          label: { type: 'string', maxLength: 80 },
          remove: { type: 'boolean' },
        },
        additionalProperties: false,
      },
      execute: execute('register_data_root'),
    },
  ];
}

export function apply(ctx, config = {}) {
  const settings = resolveSettings(config);
  for (const tool of makeTools(settings, ctx)) {
    ctx.effect(() => ctx.tools.register(tool));
  }
}
