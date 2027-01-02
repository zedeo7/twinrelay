import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

import { apply } from '../plugins/dsh-twinrelay/index.js';

function loadTools(config = {}) {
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
    ...config,
  });
  return { tools, disposers };
}

function childProcessBlocked(error) {
  return /EPERM/.test(String(error?.message ?? error));
}

test('registers eleven uniquely named tools with schemas and cleanup', () => {
  const { tools, disposers } = loadTools();
  const names = [...tools.keys()].sort();
  assert.deepEqual(names, [
    'twinrelay_compare_answers',
    'twinrelay_connection_status',
    'twinrelay_conversation_info',
    'twinrelay_doctor',
    'twinrelay_link_conversation',
    'twinrelay_preview_task',
    'twinrelay_register_data_root',
    'twinrelay_relay_message',
    'twinrelay_run_batch',
    'twinrelay_run_task',
    'twinrelay_update_conversation',
  ]);
  assert.equal(disposers.length, 11);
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
  const conversation = tools.get('twinrelay_conversation_info').parameters;
  assert.equal(conversation.required, undefined);
  assert.ok(conversation.properties.conversation_id);
  assert.ok(conversation.properties.workspace);
  assert.deepEqual(conversation.properties.scope.enum, ['current', 'all']);
  assert.equal(tools.get('twinrelay_doctor').parameters.additionalProperties, false);
  assert.deepEqual(tools.get('twinrelay_link_conversation').parameters.required,
    ['target', 'session_id', 'workspace']);
  assert.deepEqual(tools.get('twinrelay_update_conversation').parameters.required, ['conversation_id']);
  assert.ok(tools.get('twinrelay_register_data_root').parameters.properties.remove);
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

test('conversation info can list links and resolve a stored native session ID', async (t) => {
  const root = mkdtempSync(join(tmpdir(), 'twinrelay-links-'));
  const previous = process.env.TWINRELAY_DATA_HOME;
  process.env.TWINRELAY_DATA_HOME = root;
  const id = '00000000-0000-4000-8000-000000000042';
  try {
    mkdirSync(join(root, 'conversations', id), { recursive: true });
    writeFileSync(join(root, 'conversations', id, 'conversation.json'), JSON.stringify({
      schemaVersion: 1,
      conversationId: id,
      workspace: 'C:\\Work\\S2R+\\app',
      label: 'S2R review',
      sessions: { 'deepseek-harness': 'session-main-s2r' },
      turns: [{ target: 'deepseek-harness', task: 'private', answer: 'private', at: '2027-01-02T02:00:00+00:00' }],
      turnCount: 1,
    }));
    const { tools } = loadTools();
    const signal = new AbortController().signal;
    const listing = await tools.get('twinrelay_conversation_info').execute({}, { signal });
    assert.equal(listing.data.total, 1);
    assert.equal(listing.data.conversations[0].conversationId, id);
    assert.doesNotMatch(listing.text, /private/);
    const filtered = await tools.get('twinrelay_conversation_info').execute(
      { workspace: 's2r+' }, { signal },
    );
    assert.equal(filtered.data.total, 1);
    const alias = await tools.get('twinrelay_conversation_info').execute(
      { conversation_id: 'session-main-s2r' }, { signal },
    );
    assert.equal(alias.data.conversationId, id);
    assert.equal(alias.data.matchedBy, 'nativeSessionId');
    const updated = await tools.get('twinrelay_update_conversation').execute(
      { conversation_id: id, label: 'updated link', archived: true }, { signal },
    );
    assert.equal(updated.data.label, 'updated link');
    assert.equal(updated.data.archived, true);
    const hidden = await tools.get('twinrelay_conversation_info').execute({}, { signal });
    assert.equal(hidden.data.total, 0);
    const shown = await tools.get('twinrelay_conversation_info').execute({ include_archived: true }, { signal });
    assert.equal(shown.data.total, 1);
    const doctor = await tools.get('twinrelay_doctor').execute({}, { signal });
    assert.ok(Array.isArray(doctor.data.checks));
    assert.ok(doctor.data.checks.some((check) => check.id === 'python'));
    const missing = await tools.get('twinrelay_conversation_info').execute(
      { conversation_id: 'session-main' }, { signal },
    );
    assert.equal(missing.data.ok, false);
    assert.equal(missing.data.error.code, 'conversation_not_found');
    assert.match(missing.text, /Conversation not found.*omit conversation_id/);
  } catch (error) {
    if (childProcessBlocked(error)) {
      t.skip('This sandbox blocks Node child processes with piped stdio.');
      return;
    }
    throw error;
  } finally {
    if (previous === undefined) delete process.env.TWINRELAY_DATA_HOME;
    else process.env.TWINRELAY_DATA_HOME = previous;
    rmSync(root, { recursive: true, force: true });
  }
});

test('native Codex delegation reaches the fake CLI and surfaces structured errors', async (t) => {
  if (process.platform !== 'win32') {
    t.skip('The deterministic fake Codex executable is a Windows command wrapper.');
    return;
  }
  const root = mkdtempSync(join(tmpdir(), 'twinrelay-fake-codex-'));
  const names = [
    'TWINRELAY_DATA_HOME', 'TWINRELAY_STATE_HOME', 'FAKE_CODEX_MODE', 'TWINRELAY_TEST_PYTHON',
    'DSH_CODEX_DELEGATED',
  ];
  const previous = Object.fromEntries(names.map((name) => [name, process.env[name]]));
  process.env.TWINRELAY_DATA_HOME = join(root, 'data');
  process.env.TWINRELAY_STATE_HOME = join(root, 'state');
  process.env.TWINRELAY_TEST_PYTHON = process.env.TWINRELAY_TEST_PYTHON || 'python';
  delete process.env.DSH_CODEX_DELEGATED;
  process.env.FAKE_CODEX_MODE = 'success';
  try {
    const fake = join(process.cwd(), 'tests', 'fake_codex.cmd');
    const { tools } = loadTools({ codex: fake });
    const signal = new AbortController().signal;
    const ok = await tools.get('twinrelay_run_task').execute({ task: 'hello' }, { signal });
    assert.match(ok.text, /FAKE_CODEX_OK/);
    process.env.FAKE_CODEX_MODE = 'usage_limit';
    const failed = await tools.get('twinrelay_run_task').execute({ task: 'secret prompt 123' }, { signal });
    assert.equal(failed.data.ok, false);
    assert.equal(failed.data.error.code, 'codex_usage_limit');
    assert.equal(failed.data.error.retryable, true);
    assert.match(failed.data.error.retryHint, /6:55/);
    assert.doesNotMatch(failed.text, /secret prompt 123/);
  } catch (error) {
    if (childProcessBlocked(error)) {
      t.skip('This sandbox blocks Node child processes with piped stdio.');
      return;
    }
    throw error;
  } finally {
    for (const name of names) {
      if (previous[name] === undefined) delete process.env[name];
      else process.env[name] = previous[name];
    }
    rmSync(root, { recursive: true, force: true });
  }
});
