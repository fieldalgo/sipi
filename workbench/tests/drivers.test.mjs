// The browser-check drivers pass values to page code only as call arguments.
//   node --test workbench/tests/drivers.test.mjs
// Every evaluate( in a driver takes one fixed string (or a constant bound to one), every
// callFunction( takes a function literal, and only cdp.mjs opens a DevTools WebSocket.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readdir, readFile} from 'node:fs/promises';

const dir = new URL('./', import.meta.url);

// End index (exclusive) of the string literal starting at src[i]; `${` marks interpolation.
function literalEnd(src, i) {
  const quote = src[i]; let interpolated = false; i++;
  while (i < src.length && src[i] !== quote) {
    if (src[i] === '\\') i++;
    else if (quote === '`' && src[i] === '$' && src[i + 1] === '{') interpolated = true;
    i++;
  }
  return {end: i + 1, interpolated};
}

// Problems of one driver source: [line, message] pairs.
export function problems(src) {
  const out = []; const line = i => src.slice(0, i).split('\n').length;
  const constants = new Map();
  for (const m of src.matchAll(/\bconst ([A-Z][A-Z0-9_]*)\s*=\s*(?=['"`])/g)) {
    const {end, interpolated} = literalEnd(src, m.index + m[0].length);
    constants.set(m[1], !interpolated && /^\s*[;,\n]/.test(src.slice(end)));
  }
  for (const m of src.matchAll(/\bevaluate\(\s*/g)) {
    let i = m.index + m[0].length; const at = line(m.index);
    if (`'"\``.includes(src[i])) {
      const {end, interpolated} = literalEnd(src, i);
      if (interpolated) out.push([at, 'evaluate() of a template with ${…}']);
      else if (!/^\s*[),]/.test(src.slice(end))) out.push([at, 'evaluate() of a string built by concatenation']);
      continue;
    }
    const name = src.slice(i).match(/^([A-Za-z_$][\w$]*)\s*\)/)?.[1];
    if (!(name && constants.get(name))) out.push([at, 'evaluate() of an expression that is not one fixed string']);
  }
  for (const m of src.matchAll(/\bcallFunction\(\s*/g)) {
    if (!/^(?:async\s+)?(?:function\b|\([^()]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)/.test(src.slice(m.index + m[0].length)))
      out.push([line(m.index), 'callFunction() needs a function literal']);
  }
  for (const m of src.matchAll(/\bnew WebSocket\(/g)) out.push([line(m.index), 'a DevTools connection outside cdp.mjs']);
  return out;
}

test('the guard finds values spliced into page code', () => {
  const flagged = [
    'cdp.evaluate(`document.getElementById(${JSON.stringify(id)}).click()`)',
    "cdp.evaluate(`document.querySelector('[data-template=${name}]').click()`)",
    "cdp.evaluate('document.getElementById('+JSON.stringify(id)+').click()')",
    'cdp.evaluate(expression)',
    'cdp.callFunction(`function (s) { return (${read})(s); }`, s)',
    'const ws = new WebSocket(url);',
    'const CODE = `a${b}`; cdp.evaluate(CODE)',
  ];
  for (const src of flagged) assert.ok(problems(src).length, src);
  const allowed = [
    "cdp.evaluate('document.title')",
    'cdp.evaluate(`document.querySelectorAll("#x tr").length`)',
    'const LEFTOVERS = `[...document.body.children].length`;\nawait cdp.evaluate(LEFTOVERS)',
    'cdp.callFunction(function (id) { return document.getElementById(id).value; }, id)',
    'cdp.callFunction(async function (m) { return (await import(m)).x; }, m)',
  ];
  for (const src of allowed) assert.deepEqual(problems(src), [], src);
});

test('no browser-check driver builds page code from values', async () => {
  const files = (await readdir(dir)).filter(f => /(?:^|-)browser\.mjs$/.test(f)).sort();
  assert.ok(files.length >= 50, `${files.length} drivers found`);
  const found = [];
  for (const file of files) for (const [at, message] of problems(await readFile(new URL(file, dir), 'utf8'))) found.push(`${file}:${at}: ${message}`);
  assert.deepEqual(found, []);
});

// Measurement tools that drive the page through cdp.mjs follow the same rule.
test('no browser measurement tool builds page code from values', async () => {
  const tool = new URL('../../tools/web_cost/browser_search_timing.mjs', import.meta.url);
  assert.deepEqual(problems(await readFile(tool, 'utf8')), []);
});

// The timing tool takes the template to search as --template; a value that is not a catalog
// template name is refused before any browser starts.
test('the search timing tool refuses a template name it cannot be', async () => {
  const {spawnSync} = await import('node:child_process');
  const {fileURLToPath} = await import('node:url');
  const tool = new URL('../../tools/web_cost/browser_search_timing.mjs', import.meta.url);
  for (const name of ['Coupled', 'a b', "x');alert(1)//"]) {
    const run = spawnSync(process.execPath, [fileURLToPath(tool), 'missing-stage', '--template', name], {encoding: 'utf8'});
    assert.notEqual(run.status, 0, name);
    assert.match(run.stderr, /--template takes a catalog template name/, name);
  }
});
