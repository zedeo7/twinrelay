import assert from 'node:assert/strict';
import test from 'node:test';

import { apply } from '../plugins/dsh-twinrelay/index.js';

function loadTools() {
  const tools = new Map();
  const disposers = [];
  apply({
    effect(callback) {
      const dispose = callback();
      if (typeof dispose === 'function') disposers.push(dispose);
    },
    tools: {
      register(tool) {
        tools.set(tool.name, tool);
        return () => tools.delete(tool.name);
      },
    },
  }, {
    python: process.env.TWINRELAY_TEST_PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
  });
  return { tools, disposers };
}

function childProcessBlocked(error) {
  return /EPERM/.test(String(error?.message ?? error));
}

test('registers seven uniquely named tools with schemas and cleanup', () => {
  const { tools, disposers } = loadTools();
  const names = [...tools.keys()].sort();
  assert.deepEqual(names, [
    'twinrelay_compare_answers',
    'twinrelay_connection_status',
    'twinrelay_conversation_info',
    'twinrelay_preview_task',
    'twinrelay_relay_message',
    'twinrelay_run_batch',
    'twinrelay_run_task',
  ]);
  assert.equal(disposers.length, 7);
  for (const tool of tools.values()) {
    assert.equal(typeof tool.description, 'string');
    assert.equal(tool.parameters.type, 'object');
    assert.equal(typeof tool.execute, 'function');
    assert.equal(typeof tool.output.render, 'function');
    assert.ok(tool.timeoutMs > 100000);
  }
  const relay = tools.get('twinrelay_relay_message').parameters.properties;
  assert.ok(relay.conversation_id);
  assert.deepEqual(relay.target.enum, ['codex', 'deepseek-harness']);
  assert.deepEqual(
    tools.get('twinrelay_conversation_info').parameters.required,
    ['conversation_id'],
  );
  for (const dispose of disposers) dispose();
  assert.equal(tools.size, 0);
});

test('preview is read-only and never echoes the prompt', async (t) => {
  const { tools } = loadTools();
  try {
    const result = await tools.get('twinrelay_preview_task').execute(
      { task: 'private prompt', label: 'preview' },
      { signal: new AbortController().signal },
    );
    assert.match(result.text, /"modelRequests": 0/);
    assert.doesNotMatch(result.text, /private prompt/);
    assert.equal(result.data.modelRequests, 0);
    assert.equal(result.data.permissions, 'read-only');
    assert.equal(tools.get('twinrelay_preview_task').output.render({}, result)[0].text, result.text);
  } catch (error) {
    if (childProcessBlocked(error)) {
      t.skip('This sandbox blocks Node child processes with piped stdio.');
      return;
    }
    throw error;
  }
});

test('pre-execution cancellation does not start the bridge', async () => {
  const { tools } = loadTools();
  const controller = new AbortController();
  controller.abort();
  await assert.rejects(
    tools.get('twinrelay_connection_status').execute({}, { signal: controller.signal }),
    /cancelled/,
  );
});

test('bridge errors surface as tool errors', async (t) => {
  const { tools } = loadTools();
  try {
    await assert.rejects(
      tools.get('twinrelay_run_task').execute({ task: '' }, { signal: new AbortController().signal }),
      /Provide a nonempty task/,
    );
  } catch (error) {
    if (childProcessBlocked(error)) {
      t.skip('This sandbox blocks Node child processes with piped stdio.');
      return;
    }
    throw error;
  }
});
