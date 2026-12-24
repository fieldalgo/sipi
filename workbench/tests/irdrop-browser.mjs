import {timedWait} from './waits.mjs';
// Real-browser check of the DC voltage drop panel (sipi.ir-drop/1) on a staged browser workspace.
//   node workbench/tests/irdrop-browser.mjs STAGED_DIR
// Covers: #/power/irdrop opens the panel with the guide's plane; save the document and
// calculate in the browser engine (WebAssembly); the terminal table and the drop map; the
// exported receipt against `sipi run` of the saved file on this computer (request byte for
// byte, every number within compare_receipts.py's 1e-9 relative or 1e-12 absolute, the
// ROUNDTRIP.md criterion); reopen the saved document and calculate again (the same receipt);
// reopen the receipt (checked, not run), an edited receipt warned; out-of-date marking;
// Korean. Set SIPI_CLI to the command that runs the CLI (default: SIPI_PYTHON -m sipi).
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const python = process.env.SIPI_PYTHON || 'python';
const cliCommand = (process.env.SIPI_CLI || `${python} -m sipi`).split(' ').filter(Boolean);
const profile = await mkdtemp(join(tmpdir(), 'sipi-irdrop-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-irdrop-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 600000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 600000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(200); }
  throw new Error('Timed out: ' + label);
}
function run(command, args) {
  const r = spawnSync(command[0], [...command.slice(1), ...args], {encoding: 'utf8', cwd: root});
  assert.equal(r.status, 0, `${command.join(' ')} ${args.join(' ')}\n${r.stdout}\n${r.stderr}`);
  return r.stdout;
}
try {
  const server = spawn(python, ['-u', staticServer, '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
  owned.push(server); let log = ''; server.stdout.on('data', d => log += d); server.stderr.on('data', d => log += d);
  const origin = await until(() => log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0], 'server launch', 30000);
  const chrome = process.env.CHROME || spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'}).stdout?.trim().split('\n')[0];
  assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--lang=en-US', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: pageEvents({errors, remote, acceptDialogs: true})});
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  const q = (selector, read) => cdp.query(selector, read);
  const set = (selector, value, event = 'input') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => q('#ir-status', el => el.textContent);
  const settled = () => until(async () => !/…$/.test(await status()) && await q('#ir-run', el => !el.disabled), 'voltage drop calculation settled');
  await cdp.call('Page.navigate', {url: origin + 'sipi.html#/power/irdrop'});
  await until(() => cdp.callFunction(function () { return Boolean(document.getElementById('ir-run')) && document.querySelector('section[data-route="power"]')?.hidden === false && document.getElementById('ir-section')?.open === true; }), 'voltage drop panel ready', 120000);
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  const download = k => cdp.callFunction(async function (k) { const d = window.downloads.at(k); return {name: d.name, text: await (await fetch(d.href)).text()}; }, k);
  const setFile = async (name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root: doc} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: doc.nodeId, selector: '#ir-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.getElementById('ir-file').dispatchEvent(new Event('change')) || true`);
  };

  // 1. The guide's plane, saved as a document.
  assert.equal(await q('#ir-outline', el => el.value), '0, 0\n60, 0\n60, 40\n0, 40');
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#ir-rows tr').length`), 3);
  await click('#ir-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'document saved');
  const saved = await download(-1);
  assert.equal(saved.name, 'sipi-ir-drop.json');
  assert.equal(JSON.parse(saved.text).schema, 'sipi.ir-drop/1');
  assert.match(await status(), /^Saved sipi-ir-drop\.json\. Run it with “sipi run FILE --output result\.json”\.$/);
  const savedPath = join(files, 'sipi-ir-drop.json'); await writeFile(savedPath, saved.text);
  // The browser's file is the CLI's canonical text (sipi validate writes the same bytes).
  const canonicalPath = join(files, 'canonical.json');
  run(cliCommand, ['validate', savedPath, '--output', canonicalPath]);
  assert.equal(await readFile(canonicalPath, 'utf8'), saved.text);

  // 2. Calculate in the browser engine: the terminal table and the map.
  await click('#ir-run');
  await settled();
  assert.equal(await status(), 'Calculated.');
  assert.match(await q('#ir-summary', el => el.textContent), /^Largest drop 13\.\d\d mV at cpu · copper loss 0\.16\d\d W · largest current density \S+ A\/mm² · \d+ mesh nodes$/);
  const rows = await cdp.evaluate(`[...document.querySelectorAll('#ir-result-rows tr')].map(tr => [...tr.children].map(td => td.textContent))`);
  assert.deepEqual(rows.map(r => [r[0], r[1]]), [['vrm', 'Source'], ['cpu', 'Sink'], ['mem', 'Sink']]);
  assert.match(rows[1][6], /^13\.\d\d mV$/); assert.match(rows[2][6], /^12\.\d\d mV$/);
  assert.ok(await q('#ir-map', el => !el.hidden && el.querySelectorAll('polygon').length > 1000), 'drop map drawn');

  // 3. The exported receipt against `sipi run` of the saved file on this computer.
  await click('#ir-export');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'result exported');
  const receipt = await download(-1);
  assert.equal(receipt.name, 'sipi-ir-drop-result.json');
  const browserPath = join(files, 'browser.json'), cliPath = join(files, 'cli.json');
  await writeFile(browserPath, receipt.text);
  run(cliCommand, ['run', savedPath, '--output', cliPath]);
  const compared = run([python], [join(root, 'workbench/packaging/compare_receipts.py'), browserPath, cliPath]);
  console.log('browser (WebAssembly) vs native sipi run:', compared.trim());

  // 4. Reopen the saved document and calculate again: the same receipt.
  await setFile('sipi-ir-drop.json', saved.text);
  await until(async () => /^Opened sipi-ir-drop\.json\. Calculate to run it\.$/.test(await status()), 'document reopened');
  assert.equal(await q('#ir-result', el => el.hidden), true);
  await click('#ir-run');
  await settled();
  await click('#ir-export');
  await until(() => cdp.evaluate('window.downloads.length === 3'), 'second result exported');
  assert.equal((await download(-1)).text, receipt.text, 'save, reopen and run again gives the same receipt');

  // 5. Reopen the receipt (checked, not run); an edited copy is warned about.
  await setFile('sipi-ir-drop-result.json', receipt.text);
  await until(async () => /^Opened sipi-ir-drop-result\.json: a result checked against its own input, not run again\.$/.test(await status()), 'receipt reopened');
  assert.equal(await q('#ir-export', el => el.disabled), false);
  const edited = JSON.parse(receipt.text); edited.request.input.plane.thickness_m = 70e-6;
  await setFile('edited.json', JSON.stringify(edited));
  await until(async () => /^Warning: the receipt does not match/.test(await status()), 'edited receipt warned');
  assert.equal(await q('#ir-export', el => el.disabled), true, 'an inconsistent receipt cannot be exported');

  // 6. An edit marks the result out of date.
  await setFile('sipi-ir-drop-result.json', receipt.text);
  await until(async () => /^Opened sipi-ir-drop-result\.json: a result checked/.test(await status()), 'receipt reopened again');
  await set('#ir-thickness', '70');
  assert.equal(await q('#ir-stale', el => el.hidden), false);
  assert.equal(await q('#ir-export', el => el.disabled), true);

  // 7. Korean.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await q('#ir-section > summary', el => el.textContent), 'DC 전압 강하(IR drop)');
  assert.equal(await q('#ir-run', el => el.textContent), '전압 강하 계산');
  assert.equal(await cdp.evaluate(`document.querySelector('#ir-result-rows tr:nth-child(2) td:nth-child(2)').textContent`), '부하');

  assert.deepEqual(errors, [], 'no page errors');
  assert.deepEqual(remote, [], 'no remote requests');
  console.log('irdrop-browser: ok');
} finally {
  for (const p of owned.reverse()) { try { p.kill(); } catch { /* gone */ } }
  await pause(300);
  await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
