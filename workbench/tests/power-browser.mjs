// Real-browser check of module 4 (power delivery, sipi.pdn/1) on a staged browser workspace.
//   node workbench/tests/power-browser.mjs STAGED_DIR
// Covers: a new document with the recommended switches; calculate (|Z| against the target,
// the check and violation tables with the engine's dips labels, engine notes in their own
// words with a guidance line); export and reopen of the receipt, an edited receipt warned;
// out-of-date marking; Korean; a heavy document saved for a computer on a 390 px phone.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-power-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-power-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout = 600000) {
  if (process.env.SIPI_TEST_TRACE) console.error("waiting: " + label);
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(200); }
  throw new Error('Timed out: ' + label);
}
async function connect(url) {
  const ws = new WebSocket(url); let id = 0; const pending = new Map();
  await new Promise((ok, fail) => { ws.addEventListener('open', ok, {once: true}); ws.addEventListener('error', fail, {once: true}); });
  ws.addEventListener('message', event => {
    const data = JSON.parse(event.data);
    if (data.id && pending.has(data.id)) { const p = pending.get(data.id); pending.delete(data.id); data.error ? p.reject(new Error(JSON.stringify(data.error))) : p.resolve(data.result); }
    else if (data.method === 'Runtime.exceptionThrown') errors.push(data.params.exceptionDetails);
    else if (data.method === 'Page.javascriptDialogOpening') ws.send(JSON.stringify({id: ++id, method: 'Page.handleJavaScriptDialog', params: {accept: true}}));
    else if (data.method === 'Network.requestWillBeSent' && /^https?:/.test(data.params.request.url) && !data.params.request.url.startsWith('http://127.0.0.1:')) remote.push(data.params.request.url);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => { const n = ++id; pending.set(n, {resolve, reject}); ws.send(JSON.stringify({id: n, method, params})); });
  return {call, async callFunction(declaration, ...args) {
    // Fixed function source; values travel as CDP call arguments and never become code.
    const global = await call('Runtime.evaluate', {expression: 'globalThis'});
    const r = await call('Runtime.callFunctionOn', {functionDeclaration: String(declaration), objectId: global.result.objectId,
      arguments: args.map(value => ({value})), awaitPromise: true, returnByValue: true});
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
    return r.result.value;
  }, async evaluate(expression) {
    const r = await call('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true});
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
    return r.result.value;
  }};
}
try {
  const server = spawn(process.env.SIPI_PYTHON || 'python', ['-u', '-m', 'http.server', '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
  owned.push(server); let log = ''; server.stdout.on('data', d => log += d); server.stderr.on('data', d => log += d);
  const origin = await until(() => log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0], 'server launch', 30000);
  const chrome = process.env.CHROME || spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'}).stdout?.trim().split('\n')[0];
  assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--lang=en-US', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const cdp = await connect(target.webSocketDebuggerUrl);
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  const q = (selector, read = el => el) => cdp.callFunction(`function (selector) { return (${read})(document.querySelector(selector)); }`, selector);
  const set = (selector, value, event = 'input') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => q('#pi-status', el => el.textContent);
  const settled = () => until(async () => !/…$/.test(await status()) && await q('#pi-run', el => !el.disabled), 'power calculation settled');
  let loads = 0;
  const open = async () => {
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads) + '#/power'});
    await until(() => cdp.callFunction(function (loads) { return location.search === '?load=' + loads && Boolean(document.getElementById('pi-run')) && document.querySelector('section[data-route="power"]')?.hidden === false; }, loads), 'power module ready', 120000);
    await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  };
  const download = k => cdp.callFunction(async function (k) { const d = window.downloads.at(k); return {name: d.name, text: await (await fetch(d.href)).text()}; }, k);
  const setFile = async (name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: '#pi-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.getElementById('pi-file').dispatchEvent(new Event('change')) || true`);
  };

  // 1. A new document: the engine example with seeds, minima, details and no plane network.
  await open();
  assert.equal(await q('#pi-outline', el => el.value), '0, 0\n100, 0\n100, 80\n0, 80');
  assert.deepEqual(await cdp.evaluate(`['pi-seeds', 'pi-minima', 'pi-output', 'pi-method'].map(id => document.getElementById(id).value)`), ['on', 'on', 'set', 'modal']);
  assert.deepEqual(await cdp.evaluate(`[document.getElementById('pi-plane-network').checked, document.getElementById('pi-details').checked]`), [false, true]);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#pi-port-rows tr').length`), 3);
  assert.match(await q('#pi-target-help', el => el.textContent), /^Target 25 mΩ = supply × ripple \/ current step, judged from 10 kHz to 100 MHz\.$/);
  assert.match(await q('#pi-cost', el => el.textContent), /^0\.68 wavelengths across at the highest frequency; 3 ports × up to 1201 frequencies = 10,809 values\.$/);
  await click('#pi-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'document saved');
  const saved = await download(-1);
  assert.equal(saved.name, 'sipi-pdn.json');
  const doc = JSON.parse(saved.text);
  assert.equal(doc.schema, 'sipi.pdn/1');
  assert.deepEqual(doc.refinement, {max_added_frequencies: 1000, tolerance: 0.01, seed_resonances: true, minima: true});
  assert.deepEqual(doc.output, {plane_network: false, violation_details: true});
  assert.match(await status(), /^Saved sipi-pdn\.json\. Run it with “sipi run FILE --output result\.json”\.$/);

  // 2. Calculate: |Z| against the target, the tables and the engine's own words.
  await click('#pi-run');
  await settled();
  assert.match(await status(), /^Calculated: the target is (not )?met/, await status());
  assert.match(await q('#pi-summary', el => el.textContent), /^modal method · 3 ports · \d+ frequencies · .* · target (not met|met at every sample)$/);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#pi-plot polyline[data-load="ic"]').length`), 1);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#pi-plot .pi-target-line').length`), 1);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#pi-check-rows tr').length`), 1);
  const bands = await cdp.evaluate(`[...document.querySelectorAll('#pi-violation-rows tr')].map(tr => [...tr.children].map(td => [td.textContent, td.hasAttribute('data-i18n-skip')]))`);
  assert.ok(bands.length >= 1 && bands[0].length === 7, JSON.stringify(bands));
  assert.deepEqual(bands[0][6], ['refined', true], 'the engine label of dips, as written');
  const notes = await cdp.evaluate(`[...document.querySelectorAll('#pi-notes p')].map(p => [p.className, p.textContent, p.lang])`);
  const sample = notes.findIndex(([, text]) => /^Only the frequency samples are judged/.test(text));
  assert.ok(sample >= 0 && notes[sample][2] === 'en' && notes[sample + 1][0] === 'eye-guidance' && /^Only the samples are judged/.test(notes[sample + 1][1]), JSON.stringify(notes));
  assert.ok(notes.some(([cls, text]) => cls === 'pi-diagnostic' && /^passivity: \{/.test(text)), 'diagnostic values shown raw');

  // 3. Export the receipt and reopen it; an edited copy is warned about.
  assert.equal(await q('#pi-export', el => el.disabled), false);
  await click('#pi-export');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'result exported');
  const receipt = await download(-1);
  assert.equal(receipt.name, 'sipi-pdn-result.json');
  assert.equal(JSON.parse(receipt.text).schema, 'sipi.execution-receipt/1');
  await setFile('sipi-pdn-result.json', receipt.text);
  await until(async () => /^Opened sipi-pdn-result\.json: a result checked against its own input, not run again\.$/.test(await status()), 'receipt reopened');
  assert.equal(await q('#pi-result', el => el.hidden), false);
  const edited = JSON.parse(receipt.text); edited.request.input.reference_ohms = 25;
  await setFile('edited.json', JSON.stringify(edited));
  await until(async () => /^Warning: the receipt does not match/.test(await status()), 'edited receipt warned');
  assert.equal(await q('#pi-export', el => el.disabled), true, 'an inconsistent receipt cannot be exported');

  // 4. An edit marks the result out of date.
  await setFile('sipi-pdn-result.json', receipt.text);
  await until(async () => /^Opened sipi-pdn-result\.json: a result checked/.test(await status()), 'receipt reopened again');
  await set('#pi-voltage', '1.2');
  assert.equal(await q('#pi-stale', el => el.hidden), false);
  assert.equal(await q('#pi-export', el => el.disabled), true);

  // 5. Korean: interface in Korean, engine notes as written with Korean guidance.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await q('#pi-heading', el => el.textContent), '전원 분배망(PDN)');
  assert.equal(await q('#pi-run', el => el.textContent), 'PDN 임피던스 계산');
  const koNotes = await cdp.evaluate(`[...document.querySelectorAll('#pi-notes p')].map(p => p.textContent)`);
  assert.ok(koNotes.some(t => /^Only the frequency samples are judged/.test(t)), 'engine note kept in its own words');
  assert.ok(koNotes.some(t => /^표본만 판정합니다/.test(t)), 'guidance in Korean');
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);

  // 6. A phone at 390 px: a pair to 3 GHz is heavy and saved for a computer; nothing runs.
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await cdp.call('Emulation.setTouchEmulationEnabled', {enabled: true, maxTouchPoints: 5});
  await open();
  await set('#pi-stop', '3e9');
  assert.match(await q('#pi-cost', el => el.textContent), /^2\.1 wavelengths across .* Heavy: saved for a computer on phones and small devices\.$/);
  await click('#pi-run');
  await until(() => q('#handoff', el => !el.hidden), 'hand-off shown', 120000);
  assert.match(await status(), /limited to a computer/);
  await click('#handoff-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'hand-off saved', 120000);
  const handoff = await download(0);
  assert.equal(handoff.name, 'sipi-pdn.json');
  assert.equal(JSON.parse(handoff.text).frequency_hz.at(-1), 3e9);
  assert.equal(await cdp.evaluate('document.documentElement.scrollWidth <= innerWidth'), true, 'no horizontal scroll at 390 px');
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await cdp.evaluate('document.documentElement.scrollWidth <= innerWidth'), true, 'no horizontal scroll at 390 px in Korean');

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, bands: bands.length, receipt: receipt.name, handoff: handoff.name, checks: 6}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
