const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');

function section(start, end) {
  const from = html.indexOf(start);
  const to = html.indexOf(end, from);
  assert.ok(from >= 0 && to > from);
  return html.slice(from, to);
}

test('terminal reports unknown commands without sending typed input', () => {
  const events = [];
  const output = [];
  const context = {
    print: (line) => output.push(line),
    esc: (line) => line,
    COMMANDS: { help: { run: () => output.push('help ran') } },
    window: { passerby: { event: (...args) => events.push(args) } },
  };
  vm.runInNewContext(section('const exec =', '// ===== BOOT SEQUENCE') +
    "exec('private@example.test'); exec('constructor'); exec('HELP');", context);
  assert.deepEqual(events, [
    ['terminal', 'command-unknown'],
    ['terminal', 'command-unknown'],
    ['terminal', 'command', 'help'],
  ]);
  assert.match(output[3], /command not found: constructor/);
  assert.equal(output[5], 'help ran');
});

test('article fragment replaces history even with terminal recall in scope', () => {
  const location = { hash: '', pathname: '/', search: '?ref=example' };
  const urls = [];
  const context = {
    location,
    window: { history: { replaceState: (_state, _title, url) => {
      urls.push(url);
      location.hash = url.startsWith('#') ? url : '';
    } } },
  };
  vm.runInNewContext(section('const setHash =', 'const openArticleModal =') +
    "const history = []; setHash('#article/persona-what-i-learned'); setHash('');", context);
  assert.deepEqual(urls, ['#article/persona-what-i-learned', '/?ref=example']);
});

test('block polling retains its deadline through body parsing and avoids overlap', async () => {
  let tick;
  let finishBody;
  let requests = 0;
  const deadlines = new Set();
  const val = { textContent: '', classList: { add() {}, remove() {} } };
  const context = {
    AbortController,
    document: { hidden: false, getElementById: () => val, addEventListener() {} },
    setInterval: (callback) => { tick = callback; return 1; },
    setTimeout: (callback) => { deadlines.add(callback); return callback; },
    clearTimeout: (callback) => deadlines.delete(callback),
    fetch: async () => {
      requests++;
      return { ok: true, json: () => new Promise((resolve) => { finishBody = resolve; }) };
    },
  };
  vm.runInNewContext(section('// ===== ETH BLOCK', '// ===== UTILITIES'), context);
  await Promise.resolve();
  assert.equal(deadlines.size, 1);
  await tick();
  assert.equal(requests, 1);
  finishBody({ result: '0x2a' });
  await new Promise(setImmediate);
  assert.equal(deadlines.size, 0);
  assert.equal(val.textContent, '42');
});

test('block polling aborts a failed response before trying the fallback', async () => {
  const requests = [];
  const val = { textContent: '', classList: { add() {}, remove() {} } };
  const context = {
    AbortController,
    document: { hidden: false, getElementById: () => val, addEventListener() {} },
    setInterval: () => 1,
    setTimeout: () => 1,
    clearTimeout() {},
    fetch: async (_url, options) => {
      requests.push(options.signal);
      if (requests.length === 1) return { ok: false };
      return { ok: true, json: async () => ({ result: requests[0].aborted ? '0x2a' : '0x2b' }) };
    },
  };
  vm.runInNewContext(section('// ===== ETH BLOCK', '// ===== UTILITIES'), context);
  await new Promise(setImmediate);
  assert.equal(requests.length, 2);
  assert.equal(val.textContent, '42');
});
