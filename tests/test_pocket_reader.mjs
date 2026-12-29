import test from 'node:test';
import assert from 'node:assert/strict';
import { parsePocketMarkdown } from '../plugins/deepseek-harness/server/pocket_reader.mjs';

test('parses work output with a table, long code, headings and list', () => {
  const wide = 'row_' + 'x'.repeat(320);
  const blocks = parsePocketMarkdown([
    '## Review', '', '| File | Observation |', '| --- | :--- |', '| `pickup.py` | Round after conversion |', '',
    '```python', wide, '```', '', '3. Test empty input', '4. Test units', '',
    '> Completed', '', '<strong>literal HTML</strong>',
  ].join('\n'));
  assert.deepEqual(blocks.map(b => b.type), ['heading', 'table', 'code', 'list', 'quote', 'paragraph']);
  assert.deepEqual(blocks[1].rows, [['`pickup.py`', 'Round after conversion']]);
  assert.equal(blocks[2].text, wide);
  assert.equal(blocks[3].start, 3);
  assert.equal(blocks[5].text, '<strong>literal HTML</strong>');
});

test('keeps long output and unclosed incremental code as text', () => {
  const text='中文工作记录\n'.repeat(450);
  const [code] = parsePocketMarkdown('~~~text\r\n'+text);
  assert.equal(code.type, 'code');
  assert.equal(code.text, text);
});

test('an unrelated fence cannot prematurely close a code block', () => {
  const [code, trailing] = parsePocketMarkdown('````diff\n```\n+ one\n````\nlast');
  assert.equal(code.text, '```\n+ one');
  assert.equal(trailing.text, 'last');
});
