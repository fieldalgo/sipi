import {timedWait} from './waits.mjs';
// Real-browser check of the decoupling capacitor selection panel (sipi.decap-selection/1) on a
// staged browser workspace.
//   node workbench/tests/decap-browser.mjs STAGED_DIR
// Covers: #/power/decap opens the panel with the guide's example; save the document and
// select in the browser engine (WebAssembly); the chosen parts, the summary and the |Z| plot;
// the exported receipt against `sipi run` of the saved file on this computer (request byte for
// byte, every number within compare_receipts.py's 1e-9 relative or 1e-12 absolute, the
// ROUNDTRIP.md criterion, and the same status and counts exactly); reopen the saved document and
// select again (the same receipt); reopen the receipt (checked, not run), an edited receipt
// warned; a target no combination meets; out-of-date marking; Korean. Set SIPI_CLI to the
// command that runs the CLI (default: SIPI_PYTHON -m sipi).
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
const profile = await mkdtemp(join(tmpdir(), 'sipi-decap-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-decap-files-'));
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
  const status = () => q('#decap-status', el => el.textContent);
  const settled = () => until(async () => !/…$/.test(await status()) && await q('#decap-run', el => !el.disabled), 'decap selection settled');
  await cdp.call('Page.navigate', {url: origin + 'sipi.html#/power/decap'});
  await until(() => cdp.callFunction(function () { return Boolean(document.getElementById('decap-run')) && document.querySelector('section[data-route="power"]')?.hidden === false && document.getElementById('decap-section')?.open === true; }), 'decap panel ready', 120000);
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  const download = k => cdp.callFunction(async function (k) { const d = window.downloads.at(k); return {name: d.name, text: await (await fetch(d.href)).text()}; }, k);
  const setFile = async (name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root: doc} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: doc.nodeId, selector: '#decap-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.getElementById('decap-file').dispatchEvent(new Event('change')) || true`);
  };

  // 1. The guide's example, saved as a document.
  assert.equal(await q('#decap-target', el => el.value), '25');
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#decap-rows tr').length`), 4);
  await click('#decap-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'document saved');
  const saved = await download(-1);
  assert.equal(saved.name, 'sipi-decap-selection.json');
  assert.equal(JSON.parse(saved.text).schema, 'sipi.decap-selection/1');
  assert.match(await status(), /^Saved sipi-decap-selection\.json\. Run it with “sipi run FILE --output result\.json”\.$/);
  const savedPath = join(files, 'sipi-decap-selection.json'); await writeFile(savedPath, saved.text);
  // The browser's file is the CLI's canonical text (sipi validate writes the same bytes).
  const canonicalPath = join(files, 'canonical.json');
  run(cliCommand, ['validate', savedPath, '--output', canonicalPath]);
  assert.equal(await readFile(canonicalPath, 'utf8'), saved.text);

  // 2. Select in the browser engine: the chosen parts, the summary and the plot.
  await click('#decap-run');
  await settled();
  assert.equal(await status(), 'Calculated.');
  assert.equal(await q('#decap-summary', el => el.textContent), 'Target met with 7 parts · cost 1.07 · margin 0.997 at 62.77 kHz · 1385 combinations');
  const rows = await cdp.evaluate(`[...document.querySelectorAll('#decap-result-rows tr')].map(tr => [...tr.children].map(td => td.textContent))`);
  assert.deepEqual(rows, [['100u', '3'], ['10u', '3'], ['1u', '1'], ['100n', '0']]);
  assert.ok(await q('#decap-plot', el => el.querySelector('.decap-impedance')?.getAttribute('points').split(' ').length === 121
    && el.querySelector('.pi-target-line')?.getAttribute('points').split(' ').length === 121), '|Z| and target drawn at 121 frequencies');

  // 3. The exported receipt against `sipi run` of the saved file on this computer.
  await click('#decap-export');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'result exported');
  const receipt = await download(-1);
  assert.equal(receipt.name, 'sipi-decap-selection-result.json');
  const browserPath = join(files, 'browser.json'), cliPath = join(files, 'cli.json');
  await writeFile(browserPath, receipt.text);
  run(cliCommand, ['run', savedPath, '--output', cliPath]);
  const compared = run([python], [join(root, 'workbench/packaging/compare_receipts.py'), browserPath, cliPath]);
  console.log('browser (WebAssembly) vs native sipi run:', compared.trim());
  // The choice itself is exact: the same status and counts (the margins are within the tolerance above).
  const [web, native] = [JSON.parse(receipt.text), JSON.parse(await readFile(cliPath, 'utf8'))].map(r => r.execution.result);
  assert.equal(web.status, native.status);
  assert.deepEqual(web.selection.counts, native.selection.counts);
  assert.equal(web.combinations, native.combinations);

  // 4. Reopen the saved document and select again: the same receipt.
  await setFile('sipi-decap-selection.json', saved.text);
  await until(async () => /^Opened sipi-decap-selection\.json\. Calculate to run it\.$/.test(await status()), 'document reopened');
  assert.equal(await q('#decap-result', el => el.hidden), true);
  await click('#decap-run');
  await settled();
  await click('#decap-export');
  await until(() => cdp.evaluate('window.downloads.length === 3'), 'second result exported');
  assert.equal((await download(-1)).text, receipt.text, 'save, reopen and run again gives the same receipt');

  // 5. Reopen the receipt (checked, not run); an edited copy is warned about.
  await setFile('sipi-decap-selection-result.json', receipt.text);
  await until(async () => /^Opened sipi-decap-selection-result\.json: a result checked against its own input, not run again\.$/.test(await status()), 'receipt reopened');
  assert.equal(await q('#decap-export', el => el.disabled), false);
  const edited = JSON.parse(receipt.text); edited.request.input.search.max_parts = 3;
  await setFile('edited.json', JSON.stringify(edited));
  await until(async () => /^Warning: the receipt does not match/.test(await status()), 'edited receipt warned');
  assert.equal(await q('#decap-export', el => el.disabled), true, 'an inconsistent receipt cannot be exported');

  // 6. A target no combination meets: none, with the closest combination.
  await setFile('sipi-decap-selection.json', saved.text);
  await until(async () => /^Opened sipi-decap-selection\.json\./.test(await status()), 'document reopened again');
  await set('#decap-target', '20');
  await click('#decap-run');
  await settled();
  assert.equal(await status(), 'Calculated: no combination meets the target.');
  assert.match(await q('#decap-summary', el => el.textContent), /^No combination meets the target\. Closest: \d+ parts · cost \S+ · margin 1\.\d{3} at \S+ \S+ · 1385 combinations$/);

  // 7. An edit marks the result out of date.
  await set('#decap-max', '6');
  assert.equal(await q('#decap-stale', el => el.hidden), false);
  assert.equal(await q('#decap-export', el => el.disabled), true);

  // 8. Korean.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await q('#decap-section > summary', el => el.textContent), '디커플링 커패시터 선택');
  assert.equal(await q('#decap-run', el => el.textContent), '커패시터 고르기');
  assert.match(await q('#decap-summary', el => el.textContent), /^목표를 만족하는 조합이 없습니다\. 가장 가까운 조합: 부품 \d+개/);

  assert.deepEqual(errors, [], 'no page errors');
  assert.deepEqual(remote, [], 'no remote requests');
  console.log('decap-browser: ok');
} finally {
  for (const p of owned.reverse()) { try { p.kill(); } catch { /* gone */ } }
  await pause(300);
  await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
