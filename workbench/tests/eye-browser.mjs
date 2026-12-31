import {timedWait} from './waits.mjs';
// Real-browser check of module 3 (eye & signal quality) on a staged browser workspace.
//   node workbench/tests/eye-browser.mjs STAGED_DIR
// A synthetic differential 4-port (0–20 GHz, written here) is opened in module 2 and used
// as the eye channel; no field solve. Covers: channel and differential link preset; an eye
// calculation with pulse, bit-eye histogram, statistical BER map with the target outline
// and bathtubs; out-of-date marking; export, save and reopen of the document and receipt;
// the engine time budget; cancelling a running calculation; the phone hand-off and no
// overflow at 390 px; the result in Korean; masks, equalization search and edge jitter;
// keyboard focus on Cancel during a run and back on the run button; no remote request. Time budget: about 2 min.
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
const profile = await mkdtemp(join(tmpdir(), 'sipi-eye-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-eye-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const python = process.env.SIPI_PYTHON || 'python';
const cliCommand = (process.env.SIPI_CLI || `${python} -m sipi`).split(' ').filter(Boolean);
function run(command, args) {
  const r = spawnSync(command[0], [...command.slice(1), ...args], {encoding: 'utf8', cwd: root});
  assert.equal(r.status, 0, `${command.join(' ')} ${args.join(' ')}\n${r.stdout}\n${r.stderr}`);
  return r.stdout;
}
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 180000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 180000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
// Ports near:p, near:n, far:p, far:n: each conductor a delayed low-pass through, S11 = 0.02.
function differentialThrough() {
  const lines = ['! synthetic differential through', '# Hz S RI R 50'];
  for (let k = 0; k <= 400; k++) {
    const f = k * 50e6, w = 2 * Math.PI * f, mag = 0.95 * Math.exp(-((f / 15e9) ** 2)), tau = 600e-12;
    const t = [mag * Math.cos(w * tau), -mag * Math.sin(w * tau)], r = [0.02, 0], z = [0, 0];
    const S = [[r, z, t, z], [z, r, z, t], [t, z, r, z], [z, t, z, r]];
    lines.push([f, ...S.flatMap(row => row.flat())].join(' '));
  }
  return lines.join('\n') + '\n';
}
try {
  const server = spawn(process.env.SIPI_PYTHON || 'python', ['-u', staticServer, '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
  owned.push(server); let log = ''; server.stdout.on('data', d => log += d); server.stderr.on('data', d => log += d);
  const origin = await until(() => log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0], 'server launch', 30000);
  const chrome = process.env.CHROME || spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'}).stdout?.trim().split('\n')[0];
  assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--lang=en-US', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: pageEvents({errors, remote})});
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  const q = (selector, read) => cdp.query(selector, read);
  const set = (selector, value, event = 'input') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); if (e.type === 'checkbox') e.checked = value; else e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const text = id => q('#' + id, el => el.textContent);
  const settled = async (pattern, label, timeout) => {
    await until(async () => pattern.test(await text('eye-status')) || await q('#eye-status', el => el.classList.contains('error')), label, timeout);
    return text('eye-status');
  };
  const setFile = async (input, name, body) => {
    const path = join(files, name); await writeFile(path, body);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: input});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.callFunction(function (selector) { return document.querySelector(selector).dispatchEvent(new Event('change')) || true; }, input);
  };
  const lastDownload = () => cdp.evaluate(`(async () => { const d = window.downloads.at(-1); return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);
  const channel = differentialThrough();
  let loads = 0;
  const open = async () => {
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads) + '#/channel'});
    await until(() => cdp.callFunction(function (loads) { return location.search === '?load=' + loads && document.getElementById('project-bar')?.hidden === false && !!document.getElementById('eye-run'); }, loads), 'modules mounted', 60000);
    await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
    await set('#ch-names', 'near:p, near:n, far:p, far:n');
    await setFile('#ch-ts-file', 'through.s4p', channel);
    await until(() => cdp.evaluate(`document.querySelectorAll('#ch-list label').length === 1`), 'channel opened');
    await cdp.evaluate(`location.hash = '#/eye'`);
    await until(() => cdp.evaluate(`!document.querySelector('#routes > section[data-route=eye]').hidden`), 'eye route', 5000);
  };

  // 1. The channel from module 2 with a differential link and data from 0 Hz.
  await open();
  assert.equal(await q('#eye-source', el => el.options.length), 1);
  assert.equal(await q('#eye-dc', el => el.value), 'auto', 'new forms start on Automatic');
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#eye-link tr')].map(r => [r.querySelector('th').textContent, ...[...r.querySelectorAll('input')].map(i => i.value)])`),
    [['near:p', '0.5', '0', '50'], ['near:n', '-0.5', '0', '50'], ['far:p', '0', '1', '50'], ['far:n', '0', '-1', '50']]);

  // 2. An eye calculation and its drawings.
  await set('#eye-dfe', true, 'change');
  await click('#eye-run');
  assert.match(await settled(/Eye calculated/, 'eye'), /^Eye calculated: \d+ engine warnings\.$/);
  assert.match(await q('#eye-dc-info', el => el.textContent), /^Automatic: given at 0 Hz — the data start at 0 Hz\./, 'the file starts at 0 Hz');
  const metrics = await cdp.evaluate(`[...document.querySelectorAll('#eye-metrics tr')].map(r => [...r.children].map(c => c.textContent))`);
  assert.deepEqual(metrics.map(r => r[0]), ['Peak distortion', 'Bit eye', 'Statistical eye at BER 1e-12']);
  for (const row of metrics) { assert.ok(Number(row[1]) > 0 && Number(row[2]) > 0, row.join(' ')); assert.match(row[4], /^-?[\d.]+(e-?\d+)?, -?[\d.]+(e-?\d+)?$/, 'two DFE weights'); }
  assert.ok(await cdp.evaluate(`document.querySelectorAll('#eye-pulse polyline').length >= 1`));
  assert.ok(await cdp.evaluate(`Number(document.querySelector('#eye-bit-map image.eye-cells').dataset.cells) > 100 && document.querySelector('#eye-bit-map image').getAttribute('href').startsWith('data:image/png')`), 'bit-eye histogram cells on a canvas');
  assert.ok(await cdp.evaluate(`document.querySelectorAll('#eye-pulse .plot-marker').length > 10`), 'cursor markers on the pulse');
  assert.match(await cdp.evaluate(`[...document.querySelectorAll('#eye-bathtub-t .plot-legend')].map(t => t.textContent).join(' | ')`), /Target BER 1e-12: width [\d.]+ UI/);
  assert.equal(await q('#eye-which-field', el => el.hidden), true, 'NRZ has one statistical eye');
  const guidance = await cdp.evaluate(`[...document.querySelectorAll('#eye-warnings .eye-guidance')].map(p => p.textContent)`);
  assert.ok(guidance.length >= 1 && guidance.every(g => /^(Band edge|Causality|Window length|Passivity|Engine warning): /.test(g)), 'a guidance line per warning: ' + guidance);
  assert.ok(await cdp.evaluate(`document.querySelectorAll('#eye-ber-map .eye-contour').length > 4`), 'target BER outline');
  assert.ok(await cdp.evaluate(`document.querySelectorAll('#eye-bathtub-t polyline').length >= 1 && document.querySelectorAll('#eye-bathtub-v polyline').length >= 1`));
  assert.ok(await cdp.evaluate(`document.querySelectorAll('#eye-diag tr').length >= 10`), 'engine diagnostics');

  // 2b. PAM4: three eyes, each with its own statistical map and bathtubs.
  await set('#eye-modulation', 'pam4', 'change');
  await click('#eye-run'); await settled(/Eye calculated/, 'pam4');
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#eye-metrics th')].map(c => c.textContent)`),
    ['Peak distortion · lower', 'Peak distortion · middle', 'Peak distortion · upper', 'Bit eye · lower', 'Bit eye · middle', 'Bit eye · upper',
     'Statistical eye at BER 1e-12 · lower', 'Statistical eye at BER 1e-12 · middle', 'Statistical eye at BER 1e-12 · upper']);
  assert.equal(await q('#eye-which-field', el => el.hidden), false);
  const middle = await cdp.evaluate(`document.querySelector('#eye-bathtub-t .plot-legend').textContent`);
  await set('#eye-which', '2', 'change');
  const upper = await cdp.evaluate(`document.querySelector('#eye-bathtub-t .plot-legend').textContent`);
  assert.notEqual(upper, middle, 'the upper eye is read at its own threshold');
  await set('#eye-modulation', 'nrz', 'change');
  await click('#eye-run'); await settled(/Eye calculated/, 'back to nrz');

  // 2c. Mask, equalization search and transmitted-edge jitter (optional engine blocks).
  await set('#eye-mask', true, 'change'); await set('#eye-mask-w', '0.3'); await set('#eye-mask-h', '60'); await set('#eye-mask-flat', '0.1');
  await set('#eye-search', true, 'change'); await set('#eye-search-ffe', '0, 1 | 1\n-0.05, 0.95 | 1\n-0.1, 0.9 | 1');
  await set('#eye-edge', true, 'change');
  await click('#eye-run'); await settled(/Eye calculated/, 'mask, search, edge jitter');
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#eye-mask-rows tr')].map(r => r.children[0].textContent)`), ['Bit eye', 'Statistical eye']);
  assert.match(await cdp.evaluate(`document.querySelector('#eye-mask-rows tr').children[5].textContent`), /^(Within mask|Mask violated)$/);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#eye-bit-map polygon.eye-mask').length`), 1);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#eye-ber-map polygon.eye-mask').length`), 1);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#eye-search-rows tr').length`), 3);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#eye-search-rows tr.eye-best').length`), 1);
  assert.match(await text('eye-search-note'), /^3 candidates evaluated; candidate \d gave the eyes above\./);
  assert.ok((await cdp.evaluate(`[...document.querySelectorAll('#eye-metrics th')].map(c => c.textContent)`)).includes('Edge-jitter eye'));
  assert.match(await text('eye-edge-note'), /^Edge-jitter eye from \d+ symbols: RMS edge jitter/);
  // In Korean, the new tables are translated and their numbers unchanged.
  const maskNumbers = await cdp.evaluate(`[...document.querySelectorAll('#eye-mask-rows td')].map(c => c.textContent).slice(0, 4)`);
  await click('#lang-toggle'); await pause(200);
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#eye-mask-rows th')].map(c => c.textContent)`), ['비트 아이', '통계 아이']);
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#eye-mask-rows td')].map(c => c.textContent).slice(0, 4)`), maskNumbers);
  assert.match(await text('eye-search-note'), /^후보 3개를 평가했고/);
  await click('#lang-toggle'); await pause(200);
  // Using a candidate writes it into the form and marks the result out of date.
  await cdp.evaluate(`document.querySelectorAll('#eye-search-rows button')[2].click() || true`);
  assert.equal(await q('#eye-ffe', el => el.checked), true); assert.equal(await q('#eye-ffe-taps', el => el.value), '-0.1, 0.9'); assert.equal(await q('#eye-ffe-main', el => el.value), '1');
  assert.equal(await q('#eye-search', el => el.checked), false);
  assert.equal(await q('#eye-result', el => el.classList.contains('stale')), true);
  assert.match(await text('eye-status'), /^Setting applied to the form\./);
  await set('#eye-ffe', false, 'change'); await set('#eye-mask', false, 'change'); await set('#eye-edge', false, 'change');
  await click('#eye-run'); await settled(/Eye calculated/, 'options off');
  assert.equal(await q('#eye-mask-box', el => el.hidden), true); assert.equal(await q('#eye-search-box', el => el.hidden), true);

  // 2d. Aggressors: one synchronous and one asynchronous. A search with aggressors runs; edge
  // jitter with a synchronous aggressor whose symbols do not divide the victim's is refused by
  // the engine in its own words (the page does not block it).
  await click('#eye-aggr-add'); await click('#eye-aggr-add');
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#eye-aggr-rows .cmp-row').length`), 2);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#eye-aggr-rows .cmp-row')[0].querySelectorAll('input')[1].value`), 'near:p=0.5, near:n=-0.5', 'the victim drive is the default');
  await cdp.evaluate(`(() => { const row = document.querySelectorAll('#eye-aggr-rows .cmp-row')[1]; const inputs = [...row.querySelectorAll('input')];
    const rate = inputs.at(-1); rate.value = '12.5'; rate.dispatchEvent(new Event('input')); const offset = inputs.at(-3); offset.value = '0.37'; offset.dispatchEvent(new Event('input')); return true; })()`);
  await click('#eye-run'); await settled(/Eye calculated/, 'aggressors');
  const withAggressors = await cdp.evaluate(`document.querySelectorAll('#eye-metrics td')[0].textContent`);
  await set('#eye-search', true, 'change'); await set('#eye-search-ffe', '0, 1 | 1\n-0.1, 0.9 | 1');
  await click('#eye-run'); await settled(/Eye calculated/, 'search with aggressors');
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#eye-search-rows tr').length`), 2);
  await set('#eye-search', false, 'change');
  await set('#eye-edge', true, 'change');            // the default synchronous aggressor is PRBS9 (511), the victim PRBS7 (127)
  await click('#eye-run');
  await until(() => q('#eye-status', el => el.classList.contains('error')), 'refused combination');
  assert.match(await text('eye-status'), /must divide the victim pattern/);
  await set('#eye-edge', false, 'change');
  while (await cdp.evaluate(`document.querySelectorAll('#eye-aggr-rows button').length`)) await cdp.evaluate(`document.querySelector('#eye-aggr-rows button').click() || true`);
  await click('#eye-run'); await settled(/Eye calculated/, 'aggressors removed');
  assert.notEqual(await cdp.evaluate(`document.querySelectorAll('#eye-metrics td')[0].textContent`), withAggressors, 'crosstalk changed the eye');

  // 3. Editing marks the result out of date; a new calculation clears it.
  await set('#eye-swing', '0.6');
  assert.equal(await q('#eye-result', el => el.classList.contains('stale')), true);
  assert.equal(await q('#eye-export', el => el.disabled), true);
  await click('#eye-run'); await settled(/Eye calculated/, 'eye again');
  assert.equal(await q('#eye-result', el => el.classList.contains('stale')), false);

  // 4. Export the receipt, save the document, reopen both.
  await click('#eye-export');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'export', 10000);
  const receipt = await lastDownload();
  assert.equal(receipt.name, 'sipi-eye-result.json');
  const parsed = JSON.parse(receipt.text);
  assert.equal(parsed.schema, 'sipi.execution-receipt/1'); assert.equal(parsed.request.input.schema, 'sipi.eye/1');
  assert.equal(parsed.request.input.signal.swing_v, 0.6); assert.deepEqual(parsed.request.input.rx.dfe, {phase: 'main-cursor', taps: 2});
  assert.equal(parsed.request.controls.max_input_bytes, 262144, 'the `sipi run` default limit for an input under 256 KiB');
  await click('#eye-save');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'save', 10000);
  const saved = await lastDownload();
  assert.equal(saved.name, 'sipi-eye.json');
  assert.deepEqual(JSON.parse(saved.text), parsed.request.input);
  assert.match(await text('eye-status'), /Run it with “sipi run FILE --output result\.json”/);
  await set('#eye-swing', '0.9');
  await setFile('#eye-file', 'saved-eye.json', saved.text);
  assert.match(await settled(/Opened saved-eye\.json\./, 'open document'), /Calculate to run it/);
  assert.equal(await q('#eye-swing', el => el.value), '0.6', 'the form shows the saved document');
  assert.equal(await q('#eye-source', el => el.selectedOptions[0].textContent), 'saved-eye.json · touchstone');
  await setFile('#eye-file', 'result.json', receipt.text);
  assert.match(await settled(/Opened result\.json: /, 'open receipt'), /checked against its own input/);
  assert.equal(await q('#eye-result', el => el.hidden), false);
  assert.equal(await q('#eye-export', el => el.disabled), false);

  // 4b. Aggressor jitter: the form reads and writes both fields (the document saved after
  // opening equals its canonical form byte for byte), and the browser engine's receipt agrees
  // with `sipi run` of the same file within compare_receipts.py's 1e-9 relative / 1e-12 absolute
  // (sipi-lab notes/aggressor-jitter-2026-12-31, J11).
  const jitterDoc = JSON.parse(saved.text);
  jitterDoc.tx.edge_jitter = {rj_ui: 0.02, dj_ui: 0, sj_ui: 0, sj_frequency_hz: 0, seed: 1};
  jitterDoc.link.aggressors = [
    {name: 'near', drive: {'near:n': 1}, pattern: {kind: 'prbs', order: 7, bits: null}, offset_ui: 0.5, swing_v: 0.3,
      edge_jitter: {rj_ui: 0.03, dj_ui: 0.02, sj_ui: 0.01, sj_frequency_hz: 1e8, seed: 2}, timing_jitter: {rj_ui: 0.02, dj_ui: 0.04, sj_ui: 0}},
    {name: 'far', drive: {'near:p': 1}, pattern: {kind: 'bits', bits: '0110100'}, offset_ui: 0.37, swing_v: 0.2, bit_rate_bps: 12.5e9,
      edge_jitter: {rj_ui: 0.02, dj_ui: 0, sj_ui: 0, sj_frequency_hz: 0, seed: 3}, timing_jitter: {rj_ui: 0.01, dj_ui: 0, sj_ui: 0}}];
  const jitterPath = join(files, 'jitter-input.json'), canonicalPath = join(files, 'jitter.json');
  await writeFile(jitterPath, JSON.stringify(jitterDoc));
  run(cliCommand, ['validate', jitterPath, '--output', canonicalPath]);
  const canonical = await readFile(canonicalPath, 'utf8');
  await setFile('#eye-file', 'jitter.json', canonical);
  assert.match(await settled(/Opened jitter\.json\./, 'open aggressor jitter'), /Calculate to run it/);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#eye-aggr-rows details.aggr-jitter[open]').length`), 2, 'filled jitter fields open');
  const downloads = await cdp.evaluate('window.downloads.length');
  await click('#eye-save');
  await until(() => cdp.callFunction(function (n) { return window.downloads.length === n; }, downloads + 1), 'save with jitter', 10000);
  assert.equal((await lastDownload()).text, canonical, 'the form writes both jitter fields back unchanged');
  await click('#eye-run'); await settled(/Eye calculated/, 'aggressor jitter', 240000);
  await click('#eye-export');
  await until(() => cdp.callFunction(function (n) { return window.downloads.length === n; }, downloads + 2), 'export with jitter', 10000);
  const jitterReceipt = await lastDownload();
  const browserPath = join(files, 'browser.json'), cliPath = join(files, 'cli.json');
  await writeFile(browserPath, jitterReceipt.text);
  run(cliCommand, ['run', canonicalPath, '--output', cliPath]);
  console.log('aggressor jitter, browser (WebAssembly) vs native sipi run:',
    run([python], [join(root, 'workbench/packaging/compare_receipts.py'), browserPath, cliPath]).trim());
  const notes = JSON.parse(jitterReceipt.text).execution.result.diagnostics.notes;
  assert.ok(notes.includes("aggressor 'far': timing_jitter has no effect: a free-running aggressor's phase is already uniform in the statistical eye"));
  await setFile('#eye-file', 'saved-eye-again.json', saved.text);    // back to the document without jitter
  assert.match(await settled(/Opened saved-eye-again\.json\./, 'reopen without jitter'), /Calculate to run it/);

  // 5. The engine's time budget stops a run.
  await set('#eye-max-seconds', '0.000001');
  await click('#eye-run');
  await until(() => q('#eye-status', el => el.classList.contains('error')), 'time budget');
  assert.match(await text('eye-status'), /^Stopped by the 0\.000001 s time budget: /);
  await set('#eye-max-seconds', '30');

  // 6. Cancelling a running calculation: no result is retained and the next run works.
  await set('#eye-spu', '64'); await set('#eye-prbs-order', '15'); await set('#eye-max-samples', String(2 ** 25));
  await click('#eye-run');
  await until(() => q('#eye-cancel', el => !el.disabled), 'running');
  await pause(300);
  await click('#eye-cancel');
  await until(async () => /cancelled/i.test(await text('eye-status')), 'cancelled', 60000);
  assert.match(await text('eye-status'), /^Calculation cancelled\. No result retained\.$/);
  await set('#eye-spu', '16'); await set('#eye-prbs-order', '7');
  await click('#eye-run'); await settled(/Eye calculated/, 'after cancel', 180000);

  // 6b. Keyboard focus: Enter on the run button moves focus to Cancel while the task runs and back
  // to the run button afterwards (real key presses through CDP; focus asserted before the key).
  await cdp.evaluate(`document.getElementById('eye-run').focus() || true`);
  assert.equal(await cdp.evaluate(`document.activeElement.id`), 'eye-run', 'run button has focus');
  for (const type of ['keyDown', 'keyUp']) await cdp.call('Input.dispatchKeyEvent', {type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13, ...(type === 'keyDown' ? {text: '\r'} : {})});
  await until(() => cdp.evaluate(`document.getElementById('eye-run').disabled`), 'eye started by keyboard', 20000);
  assert.equal(await cdp.evaluate(`document.activeElement?.id || document.activeElement?.tagName`), 'eye-cancel', 'focus on Cancel while the task runs');
  await settled(/Eye calculated/, 'eye by keyboard', 180000);
  assert.equal(await cdp.evaluate(`document.activeElement?.id || document.activeElement?.tagName`), 'eye-run', 'focus back on the run button afterwards');

  // 7. The result in Korean: interface text translated; numbers and engine warnings unchanged.
  const englishMetrics = await cdp.evaluate(`[...document.querySelectorAll('#eye-metrics td')].map(c => c.textContent)`);
  const warnings = await cdp.evaluate(`[...document.querySelectorAll('#eye-warnings p:not(.eye-guidance)')].map(p => p.textContent)`);
  await click('#lang-toggle'); await pause(200);
  assert.match(await text('eye-title'), /NRZ·PAM4 아이 분석/);
  assert.ok((await cdp.evaluate(`[...document.querySelectorAll('#eye-warnings .eye-guidance')].map(p => p.textContent)`)).every(g => /안내: |엔진 경고: /.test(g)), 'Korean guidance next to the original');
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#eye-metrics th')].map(c => c.textContent)`), ['최대 왜곡(PDA)', '비트 아이', 'BER 1e-12에서 통계 아이']);
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#eye-metrics td')].map(c => c.textContent)`), englishMetrics);
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#eye-warnings p:not(.eye-guidance)')].map(p => p.textContent)`), warnings, 'engine warnings in their own words');
  const leftovers = await cdp.evaluate(`(() => { const out = []; const w = document.createTreeWalker(document.querySelector('#routes > section[data-route=eye]'), NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) { const el = n.parentElement; if (!el.getClientRects().length || el.closest('#eye-warnings p, #eye-notes, #eye-diag, #eye-link th, option')) continue;
      const words = (n.data.replace(/[-+]?\\d[\\d.]*e[-+]?\\d+/gi, ' ').match(/[A-Za-z]{3,}/g) ?? []).filter(x => !/^(?:PRBS|NRZ|FFE|CTLE|DFE|BER|ISI|GHz|log|sipi|eye|PDA|EMF|mV|UI|ns|ps|SJ|RJ|DJ)$/i.test(x));
      if (words.length && !/[\\uac00-\\ud7a3]/.test(n.data)) out.push(n.data.trim()); } return out; })()`);
  assert.deepEqual(leftovers, [], 'no English interface text in Korean');
  await click('#lang-toggle'); await pause(200);

  // 8. Phone: a light eye runs; a large one is saved for a computer; no overflow at 390 px.
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await cdp.call('Emulation.setTouchEmulationEnabled', {enabled: true, maxTouchPoints: 5});
  await open();
  await click('#eye-run'); await settled(/Eye calculated/, 'light eye on a phone');
  assert.equal(await q('#handoff', el => el.hidden), true);
  await set('#eye-prbs-order', '15');
  await click('#eye-run');
  await until(() => q('#handoff', el => !el.hidden), 'hand-off', 20000);
  assert.match(await text('eye-status'), /limited to a computer/);
  await click('#handoff-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'hand-off download', 20000);
  const handoff = await lastDownload();
  assert.equal(handoff.name, 'sipi-eye.json'); assert.equal(JSON.parse(handoff.text).schema, 'sipi.eye/1');
  assert.ok(await cdp.evaluate('document.scrollingElement.scrollWidth - innerWidth') <= 0, 'no horizontal overflow at 390 px');

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, checks: 11}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5}); await rm(files, {recursive: true, force: true});
}
