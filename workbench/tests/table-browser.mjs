import {timedWait} from './waits.mjs';
// Real-browser check of the CSV tables of Saved analysis (`sipi table` in the web) on a staged
// browser workspace.   node workbench/tests/table-browser.mjs STAGED_DIR
// Cases and their native CLI outputs come from ibis_table_cases.py, run with SIPI_PYTHON (a Python
// with SIPI and this checkout's tests). Through the page's own controls: every stackup table
// imports to the CLI's JSON (T1); every document exports to the CLI's CSV in its units (T2); a
// receipt gives the CLI's result tables, all and one section (T3); the IPC-2581 example gives the
// CLI's draft with its notes (T4); a CSV exported in the page imports back to the same document
// (T5). Byte-identical comparisons; no remote request, no uncaught exception. About 2 min.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const here = dirname(fileURLToPath(import.meta.url));
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const python = process.env.SIPI_PYTHON || 'python';
const profile = await mkdtemp(join(tmpdir(), 'sipi-table-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-table-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 180000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 180000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
try {
  const casePath = join(files, 'cases.json');
  const made = spawnSync(python, [join(here, 'ibis_table_cases.py'), casePath], {encoding: 'utf8'});
  assert.equal(made.status, 0, made.stderr);
  const {table} = JSON.parse(await readFile(casePath, 'utf8'));
  const server = spawn(python, ['-u', staticServer, '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
  owned.push(server); let log = ''; server.stdout.on('data', d => log += d); server.stderr.on('data', d => log += d);
  const origin = await until(() => log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0], 'server launch', 30000);
  const chrome = process.env.CHROME || spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'}).stdout?.trim().split('\n')[0];
  assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--lang=en-US', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: pageEvents({errors, remote})});
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Page.navigate', {url: origin + 'saved.html'});
  await until(() => cdp.evaluate(`document.readyState === 'complete' && !!document.querySelector('#table-import')`), 'saved page', 60000);
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  const value = (selector, read) => cdp.callFunction(function (selector, read) { const e = document.querySelector(selector); return read === 'text' ? e.textContent : e.value; }, selector, read);
  const set = (selector, v, event = 'change') => cdp.callFunction(function (selector, v, event) { const e = document.querySelector(selector); e.value = v; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, v, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => value('#table-status', 'text');
  let changes = 0;
  // Each task ends with a new status text; the counter tells this task's status from the last one.
  const waitStatus = async (before, label) => {
    await until(async () => (await status()) !== before && !(await cdp.evaluate(`document.querySelector('#table-export').disabled`)), label);
    const s = await status();
    if (await cdp.evaluate(`document.querySelector('#table-status').classList.contains('error')`)) throw new Error(`${label}: ${s}`);
    return s;
  };
  const setFile = async (input, name, body) => {
    const path = join(files, `${++changes}-${name}`); await writeFile(path, body);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: input});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.callFunction(function (selector) { return document.querySelector(selector).dispatchEvent(new Event('change')) || true; }, input);
  };
  const download = async (before, label) => {
    await until(async () => await cdp.evaluate('window.downloads.length') > before, label);
    return cdp.evaluate(`(async () => { const d = window.downloads.at(-1); return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);
  };
  const fresh = async () => { await cdp.evaluate(`document.querySelector('#table-status').textContent = ''`); return ''; };

  // T1: every stackup table imports to the CLI's document (the CLI adds one newline).
  for (const [i, c] of table.imports.entries()) {
    const before = await fresh();
    await setFile('#table-import-file', 'stackup.csv', c.text);
    assert.match(await waitStatus(before, `import ${i}`), /^Imported \d+-stackup\.csv as sipi\./);
    assert.equal(await value('#input-text') + '\n', c.cli, `T1 import ${i}`);
  }
  // T2: every document exports to the CLI's CSV with its units.
  for (const [i, c] of table.exports.entries()) {
    await set('#input-text', c.text, 'input');
    await set('#table-length', c.options.length_unit ?? 'm'); await set('#table-frequency', c.options.frequency_unit ?? 'Hz');
    await set('#table-order', c.options.layer_order ?? 'top-down');
    const before = await fresh(), n = await cdp.evaluate('window.downloads.length');
    await click('#table-export');
    const got = await download(n, `export ${i}`); await waitStatus(before, `export ${i} status`);
    assert.equal(got.name, 'sipi-stackup.csv');
    assert.equal(got.text, c.cli, `T2 export ${i}`);
    // T5: the exported CSV imports back to the same document.
    const again = await fresh();
    await setFile('#table-import-file', 'again.csv', got.text);
    await waitStatus(again, `round trip ${i}`);
    assert.equal(await value('#input-text'), c.text, `T5 round trip ${i}`);
  }
  // T3: result tables of a receipt, all and one section.
  for (const c of table.results) {
    await set('#table-section', c.section ?? '', 'input');
    const before = await fresh(), n = await cdp.evaluate('window.downloads.length');
    await setFile('#table-results-file', 'receipt.json', c.text);
    const got = await download(n, `results ${c.section}`); await waitStatus(before, 'results status');
    assert.equal(got.name, c.section ? `sipi-result-${c.section}.csv` : 'sipi-result.csv');
    assert.equal(got.text, c.cli, `T3 results ${c.section}`);
  }
  // T4: the IPC-2581 draft and its notes.
  for (const c of table.ipc2581) {
    await set('#table-ipc-length', c.length_unit);
    const before = await fresh(), n = await cdp.evaluate('window.downloads.length');
    await setFile('#table-ipc-file', 'board.xml', c.text);
    const got = await download(n, `ipc2581 ${c.length_unit}`); await waitStatus(before, 'ipc status');
    assert.equal(got.text, c.cli, `T4 ipc2581 ${c.length_unit}`);
    const notes = await value('#table-notes', 'text');
    assert.ok(notes.includes('Missing: CORE1: tan_delta') && notes.includes('Not used: CadData/Step'), notes);
  }
  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, imports: table.imports.length, exports: table.exports.length, results: table.results.length, ipc2581: table.ipc2581.length}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5}); await rm(files, {recursive: true, force: true});
}
