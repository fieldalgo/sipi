import {timedWait} from './waits.mjs';
// Real-browser check of module 4 (power delivery, sipi.pdn/1) on a staged browser workspace.
//   node workbench/tests/power-browser.mjs STAGED_DIR
// Covers: a new document with the recommended switches; calculate (|Z| against the target,
// the check and violation tables with the engine's dips labels, engine notes in their own
// words with a guidance line); export and reopen of the receipt, an edited receipt warned;
// out-of-date marking; keyboard focus on Cancel during a run and back on the run button;
// material files for the plane dielectric (kept, filled and saved unchanged, used by the analysis);
// Korean; a heavy document saved for a computer on a 390 px phone.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-power-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-power-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 600000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 600000) {
  if (process.env.SIPI_TEST_TRACE) console.error("waiting: " + label);
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(200); }
  throw new Error('Timed out: ' + label);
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
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: pageEvents({errors, remote, acceptDialogs: true})});
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  const q = (selector, read) => cdp.query(selector, read);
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
  assert.match(await q('#pi-bands-heading', el => el.textContent), /25 mΩ target/);
  assert.match(await q('#pi-summary', el => el.textContent), /^modal method · 3 ports · \d+ frequencies · .* · target (not met|met at every sample)$/);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#pi-plot polyline[data-load="ic"]').length`), 1);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#pi-plot .pi-target-line').length`), 1);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#pi-check-rows tr').length`), 1);
  const bands = await cdp.evaluate(`[...document.querySelectorAll('#pi-violation-rows tr')].map(tr => [...tr.children].map(td => [td.textContent, td.hasAttribute('data-i18n-skip')]))`);
  assert.ok(bands.length >= 1 && bands[0].length === 7, JSON.stringify(bands));
  assert.deepEqual(bands[0][6], ['refined', true], 'the engine label of dips, as written');
  const buttons = await cdp.evaluate(`[...document.querySelectorAll('#pi-band-buttons button strong')].map(e => e.textContent)`);
  assert.deepEqual(buttons, bands.map(([port, low, high]) => port[0] + ' · ' + (low[0] === high[0] ? low[0] : low[0] + ' – ' + high[0])));
  await click('#pi-band-buttons button:last-child');
  assert.equal(await cdp.evaluate("document.activeElement.id"), 'pi-plot');
  assert.ok(await q('#pi-plot', el => el.querySelector('.pi-band-range, .pi-band-point') !== null));
  assert.equal(await cdp.evaluate('location.hash'), '#/power');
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

  assert.ok(await q('#pi-bands', el => el.hidden), 'no band actions for an inconsistent receipt');

  // 4. An edit marks the result out of date.
  await setFile('sipi-pdn-result.json', receipt.text);
  await until(async () => /^Opened sipi-pdn-result\.json: a result checked/.test(await status()), 'receipt reopened again');
  assert.ok(await q('#pi-bands', el => !el.hidden), 'checked receipt restores band actions');
  await set('#pi-voltage', '1.2');
  assert.ok(await q('#pi-bands', el => el.hidden), 'old bands hidden after editing');
  assert.equal(await q('#pi-stale', el => el.hidden), false);
  assert.equal(await q('#pi-export', el => el.disabled), true);

  // 4b. Keyboard focus: Enter on the run button moves focus to Cancel while the task runs and back
  // to the run button afterwards (real key presses through CDP; focus asserted before the key).
  await cdp.evaluate(`document.getElementById('pi-run').focus() || true`);
  assert.equal(await cdp.evaluate(`document.activeElement.id`), 'pi-run', 'run button has focus');
  for (const type of ['keyDown', 'keyUp']) await cdp.call('Input.dispatchKeyEvent', {type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13, ...(type === 'keyDown' ? {text: '\r'} : {})});
  await until(() => cdp.evaluate(`document.getElementById('pi-run').disabled`), 'power calculation started by keyboard', 20000);
  assert.equal(await cdp.evaluate(`document.activeElement?.id || document.activeElement?.tagName`), 'pi-cancel', 'focus on Cancel while the task runs');
  await settled();
  assert.equal(await cdp.evaluate(`document.activeElement?.id || document.activeElement?.tagName`), 'pi-run', 'focus back on the run button afterwards');

  // 4c. Material files for the plane-pair dielectric: a Debye file is kept as opened; a wideband
  // file fills the fields and is saved again, alone and inside the PDN analysis, unchanged.
  const materialFile = async (name, doc) => {
    const path = join(files, name); await writeFile(path, JSON.stringify(doc));
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: '#pi-mat-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.getElementById('pi-mat-file').dispatchEvent(new Event('change')) || true`);
    await until(async () => (await status()).startsWith(`Opened ${name} as the plane-pair dielectric.`) || /error/.test(await q('#pi-status', el => el.className)), 'material ' + name);
  };
  const saveMaterial = async () => {
    const before = await cdp.evaluate('window.downloads.length');
    await click('#pi-mat-save');
    await until(async () => await cdp.evaluate('window.downloads.length') > before, 'material saved');
    return download(-1);
  };
  const debye = {schema: 'sipi.dielectric/1', kind: 'debye', parameters: {eps_inf: 3.9, strengths: [0.3, 0.1], relaxation_hz: [1e8, 1e10]}};
  await materialFile('debye.json', debye);
  assert.equal(await q('#pi-dielectric', el => el.value), 'kept');
  assert.deepEqual(JSON.parse((await saveMaterial()).text), debye);
  const wideband = {schema: 'sipi.dielectric/1', kind: 'wideband', parameters: {eps_ref: 4.123456789012345, tan_delta_ref: 0.0175, reference_hz: 2e9, low_hz: 1e3, high_hz: 1e12}};
  await materialFile('fr4.json', wideband);
  assert.equal(await q('#pi-dielectric', el => el.value), 'wideband');
  assert.equal(await q('#pi-ref-ghz', el => el.value), '2');
  const savedMaterial = await saveMaterial();
  assert.equal(savedMaterial.name, 'plane-pair.sipi-dielectric.json');
  assert.deepEqual(JSON.parse(savedMaterial.text), wideband, 'the opened numbers are saved unchanged');
  {
    const before = await cdp.evaluate('window.downloads.length');
    await click('#pi-save');
    await until(async () => await cdp.evaluate('window.downloads.length') > before, 'analysis saved with the material');
    assert.deepEqual(JSON.parse((await download(-1)).text).plane_pair.dielectric, wideband, 'the PDN analysis uses the opened material');
  }
  await materialFile('axes.json', {schema: 'sipi.dielectric/2', kind: 'principal-axes', parameters: {angle_rad: 0, axis1: debye, axis2: debye}});
  assert.match(await status(), /A plane pair needs a sipi\.dielectric\/1 material\./);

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
  console.log(JSON.stringify({staged, bands: bands.length, receipt: receipt.name, handoff: handoff.name, checks: 8}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5}); await rm(files, {recursive: true, force: true});
}
