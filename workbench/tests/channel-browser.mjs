import {timedWait} from './waits.mjs';
// Real-browser check of module 2 (loss & channel) on a staged browser workspace.
//   node workbench/tests/channel-browser.mjs STAGED_DIR
// Covers: a model line from the current design (RLGC table, |S| and phase plots);
// mixed-mode and NEXT/FEXT views with an explicit port order; an explicit reference
// change and .sNp export; opening that export as Touchstone with named ports; a cascade
// through explicit port pairs; refusal of joined ports with different references and of
// a file without an .sNp name; suggested export names of Touchstone files (two Korean
// names with the same data stay different, ASCII names and the network's extension are
// kept, separators/control characters are replaced, a name without letters gets one);
// keyboard focus returned to the control that started a task; layer materials (engine
// layers, a Debye edited and saved, a wideband file opened and used by a line); no remote request.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-channel-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-channel-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 300000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 300000) {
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
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: pageEvents({errors, remote})});
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  await cdp.call('Page.navigate', {url: origin + 'sipi.html#/channel'});
  await until(() => cdp.evaluate(`document.getElementById('project-bar')?.hidden === false && !!document.getElementById('ch-line-run')`), 'channel module', 60000);
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  const q = (selector, read) => cdp.query(selector, read);
  const set = (selector, value, event = 'change') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); if (e.type === 'checkbox') e.checked = value; else e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => q('#ch-status', el => el.textContent);
  const settled = async (pattern, label) => {
    await until(async () => pattern.test(await status()) || await q('#ch-status', el => el.classList.contains('error')), label);
    return status();
  };
  const setFile = async (name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: '#ch-ts-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.getElementById('ch-ts-file').dispatchEvent(new Event('change')) || true`);
  };
  const exported = async label => {
    const before = await cdp.evaluate('window.downloads.length');
    await click('#ch-export');
    await until(async () => await cdp.evaluate('window.downloads.length') > before, label, 10000);
    return lastDownload();
  };
  const lastDownload = () => cdp.evaluate(`(async () => { const d = window.downloads.at(-1); return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);

  // 1. A model line from the current (guided pair) design.
  await set('#ch-points', '11', 'input');
  await click('#ch-line-run');
  assert.match(await settled(/Line calculated/, 'line'), /Line calculated at 11 frequencies/);
  assert.match(await q('#ch-summary', el => el.textContent), /^4 ports: near:positive, near:negative, far:positive, far:negative\. Reference 50, 50, 50, 50 Ω/);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#ch-rlgc-rows tr').length`), 11);
  assert.ok(await cdp.evaluate(`document.querySelectorAll('#ch-mag polyline').length >= 1 && document.querySelectorAll('#ch-phase polyline').length >= 1`));
  assert.equal(await q('#ch-mode option[value=mixed]', el => el.disabled), false, 'default near/far order gives mixed-mode');

  // 2. Mixed-mode and crosstalk views.
  await set('#ch-mode', 'mixed');
  assert.ok((await q('#ch-entries', el => el.textContent)).includes('S(d_far, d_near)'));
  await set('#ch-mode', 'crosstalk');
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#ch-mag .plot-legend')].map(t => t.textContent)`),
    ['NEXT S(near:negative, near:positive)', 'FEXT S(far:negative, near:positive)']);

  // 3. An explicit port order changes the view.
  // Each change waits for its own view update (the page counts finished updates); the
  // intermediate order near:negative twice is refused and shows single-ended S only.
  const viewUpdate = async (selector, value, label) => {
    const before = Number(await cdp.evaluate(`document.querySelector('#ch-status').closest('[data-view-updates]')?.dataset.viewUpdates ?? 0`));
    await set(selector, value);
    await until(async () => Number(await cdp.evaluate(`document.querySelector('#ch-status').closest('[data-view-updates]')?.dataset.viewUpdates ?? 0`)) > before, label, 60000);
    return q('#ch-status', el => el.textContent);
  };
  assert.match(await viewUpdate('#ch-map0', 'near:negative', 'map change'), /Showing single-ended S only\.$/);
  assert.match(await viewUpdate('#ch-map1', 'near:positive', 'map change 2'), /^View updated\.$/);
  assert.match(await q('#ch-mag .plot-legend', el => el.textContent), /^NEXT S\(near:positive, near:negative\)/);

  // 4. Reference change on request, then .s4p export.
  await set('#ch-mode', 'single');
  await set('#ch-renorm-value', '45', 'input');
  assert.match(await viewUpdate('#ch-renorm', true, 'renormalized'), /^View updated\.$/);
  assert.match(await q('#ch-summary', el => el.textContent), /Reference 45, 45, 45, 45 Ω \(changed to 45 Ω on request\)/);
  await click('#ch-export');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'export', 10000);
  const at45 = await lastDownload();
  assert.match(at45.name, /^Line_[\w.-]+_mm\.s4p$/, 'an ASCII line label keeps its previous name'); assert.match(at45.text, /\[Reference\] 45 45 45 45/);
  assert.match(await viewUpdate('#ch-renorm', false, 'reference restored'), /^View updated\.$/);
  await click('#ch-export');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'export at 50', 10000);
  const at50 = await lastDownload();
  assert.match(at50.text, /\[Reference\] 50 50 50 50/);

  // 5. Open the export as Touchstone with explicit port names.
  await set('#ch-names', 'near:p, near:n, far:p, far:n', 'input');
  await setFile('thru.s4p', at50.text);
  assert.match(await settled(/Opened thru\.s4p/, 'touchstone'), /4 ports, 11 frequencies/);
  assert.match(await q('#ch-summary', el => el.textContent), /^4 ports: near:p, near:n, far:p, far:n\./);
  const thru = await exported('thru export');
  assert.equal(thru.name, 'thru.s4p', 'an ASCII Touchstone name and its four-port extension are kept, once');

  // 6. Cascade: line then the Touchstone thru, with the suggested far → near pairs.
  await cdp.evaluate(`document.querySelector('#ch-list input').click() || true`);
  await click('#ch-add');
  await cdp.evaluate(`document.querySelectorAll('#ch-list input')[1].click() || true`);
  await click('#ch-add');
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#ch-cascade-list .ch-pairs select').length`), 4, 'two suggested pairs');
  await click('#ch-cascade-run');
  assert.match(await settled(/Cascade calculated/, 'cascade'), /Cascade calculated: 4 ports/);
  assert.match(await q('#ch-summary', el => el.textContent), /^4 ports: near:positive, near:negative, far:p, far:n\./);

  // 7. Joined ports with different references are refused by the engine.
  await set('#ch-names', 'near:p, near:n, far:p, far:n', 'input');
  await setFile('thru45.s4p', at45.text);
  await settled(/Opened thru45\.s4p/, 'touchstone 45');
  await click('#ch-cascade-clear');
  await cdp.evaluate(`document.querySelector('#ch-list input').click() || true`); await click('#ch-add');
  await cdp.evaluate(`[...document.querySelectorAll('#ch-list label')].find(l => l.textContent.includes('thru45')).querySelector('input').click() || true`); await click('#ch-add');
  await click('#ch-cascade-run');
  await until(() => q('#ch-status', el => el.classList.contains('error')), 'reference refusal');
  assert.match(await status(), /reference/i);

  // 8. A file without an .sNp name is refused before the engine.
  await setFile('data.txt', at50.text);
  await until(async () => /Name the file \.sNp/.test(await status()), 'name refusal', 20000);

  // 9. Suggested export names: the name the app gives the download (the anchor's download
  // attribute); the browser may still adjust the saved path per OS.
  const s2p = ['# GHz S RI R 50', '1 0.1 0 0.9 -0.1 0.9 -0.1 0.1 0', '2 0.12 0.01 0.88 -0.2 0.88 -0.2 0.12 0.01', ''].join('\n');
  await set('#ch-names', '', 'input');
  const openAndExport = async (name, text) => {
    await setFile(name, text);
    await until(async () => (await status()).startsWith(`Opened ${name}:`), 'open ' + name, 60000);
    return exported('export ' + name);
  };
  const original = await openAndExport('원본.s2p', s2p), measured = await openAndExport('측정.s2p', s2p);
  assert.equal(original.name, '원본.s2p'); assert.equal(measured.name, '측정.s2p');
  assert.equal(original.text, measured.text, 'same data and settings export the same text');
  assert.equal((await openAndExport('Coupon.S2P', s2p)).name, 'Coupon.s2p');
  assert.equal((await openAndExport('결합 선로.s4p', at50.text)).name, '결합_선로.s4p');
  assert.equal((await openAndExport('★☆.s2p', s2p)).name, 'network.s2p');
  // Backslashes and control characters cannot be in a Windows file name.
  if (process.platform !== 'win32') assert.equal((await openAndExport('a\\b\u0001c.s2p', s2p)).name, 'a_b_c.s2p');

  // 10. Keyboard focus survives the lock: the control that started a task has focus again
  // when the task ends (real key presses through CDP, focus asserted before each).
  const press = async (key, code, keyCode, text) => {
    await cdp.call('Input.dispatchKeyEvent', {type: 'keyDown', key, code, windowsVirtualKeyCode: keyCode, nativeVirtualKeyCode: keyCode, ...(text ? {text} : {})});
    await cdp.call('Input.dispatchKeyEvent', {type: 'keyUp', key, code, windowsVirtualKeyCode: keyCode, nativeVirtualKeyCode: keyCode});
  };
  const focusOn = async id => {
    await cdp.callFunction(function (id) { document.getElementById(id).focus(); return true; }, id);
    assert.equal(await cdp.evaluate(`document.activeElement.id`), id, id + ' has focus');
  };
  const updates = () => cdp.evaluate(`Number(document.querySelector('[data-view-updates]')?.dataset.viewUpdates ?? 0)`);
  const seen = await updates();
  await focusOn('ch-renorm');
  await press(' ', 'Space', 32, ' ');
  await until(async () => await updates() > seen, 'reference view update by keyboard', 60000);
  assert.equal(await q('#ch-renorm', el => el.checked), true, 'the key toggled the checkbox');
  assert.equal(await cdp.evaluate(`document.activeElement?.id || document.activeElement?.tagName`), 'ch-renorm', 'focus returns to the checkbox after the view update');
  await focusOn('ch-line-run');
  await press('Enter', 'Enter', 13, '\r');
  await settled(/Line calculated/, 'line by keyboard');
  assert.equal(await cdp.evaluate(`document.activeElement?.id || document.activeElement?.tagName`), 'ch-line-run', 'focus returns to Calculate line after the calculation');

  // 11. Layer materials: the engine's layers of the current design; a multi-term Debye edited
  // in the form shows the engine's values and is saved as a sipi.dielectric file; a saved
  // wideband file opens into the form; the next line uses it (named in the label, G > 0).
  const firstG = () => cdp.evaluate(`(() => { const head = [...document.querySelectorAll('#ch-rlgc-head th')].map(t => t.textContent); const k = head.findIndex(t => t.startsWith('G(')); return Number(document.querySelector('#ch-rlgc-rows tr').children[k].textContent); })()`);
  const plainG = await firstG();   // the line just calculated by keyboard, same settings, section values
  await cdp.evaluate(`document.getElementById('ch-materials-box').open = true`);
  await until(() => cdp.evaluate(`document.querySelectorAll('#ch-materials .mat-layer').length >= 2`), 'material layers', 60000);
  const layer = await cdp.evaluate(`document.querySelector('#ch-materials .mat-layer').dataset.name`);
  const inLayer = sel => `#ch-materials .mat-layer[data-name="${layer}"] ${sel}`;
  await set(inLayer('.mat-kind'), 'debye');
  const exists = selector => cdp.callFunction(function (selector) { return !!document.querySelector(selector); }, selector);
  const text = selector => cdp.callFunction(function (selector) { return document.querySelector(selector)?.textContent ?? ''; }, selector);
  await until(() => exists(inLayer('.mat-eps_inf')), 'Debye fields', 10000);
  await set(inLayer('.mat-eps_inf'), '3.9', 'input'); await set(inLayer('.mat-strengths'), '0.3, 0.1', 'input'); await set(inLayer('.mat-relaxation_hz'), '1e8, 1e10', 'input');
  await click(inLayer('.mat-check'));
  await until(async () => /engine values/.test(await text(inLayer('.mat-values'))), 'material values', 60000);
  const beforeSave = await cdp.evaluate('window.downloads.length');
  await click(inLayer('.mat-save'));
  await until(async () => await cdp.evaluate('window.downloads.length') > beforeSave, 'material save', 60000);
  const savedMaterial = await lastDownload();
  assert.equal(savedMaterial.name, `${layer}.sipi-dielectric.json`);
  assert.deepEqual(JSON.parse(savedMaterial.text), {kind: 'debye', parameters: {eps_inf: 3.9, relaxation_hz: [1e8, 1e10], strengths: [0.3, 0.1]}, schema: 'sipi.dielectric/1'});
  const wideband = {schema: 'sipi.dielectric/1', kind: 'wideband', parameters: {eps_ref: 4.1, tan_delta_ref: 0.02, reference_hz: 1e9, low_hz: 1e3, high_hz: 1e12}};
  await click(inLayer('.mat-open'));
  {
    const path = join(files, 'fr4.json'); await writeFile(path, JSON.stringify(wideband));
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: '#ch-materials .mat-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.querySelector('#ch-materials .mat-file').dispatchEvent(new Event('change')) || true`);
  }
  await until(async () => /^Opened fr4\.json for /.test(await q('#ch-materials .mat-status', el => el.textContent)), 'material open', 60000);
  assert.equal(await q(inLayer('.mat-kind'), el => el.value), 'wideband');
  assert.equal(await q(inLayer('.mat-eps_r'), el => el.value), '4.1');
  await click('#ch-line-run');
  assert.match(await settled(/Line calculated/, 'line with a material'), /Line calculated at 11 frequencies/);
  assert.ok((await q('#ch-view-heading', el => el.textContent)).endsWith(`· materials ${layer}`), 'the line names its layer material');
  const g = await firstG();
  assert.ok(g > 0 && Math.abs(g - plainG) > 1e-3 * Math.abs(g), `the material changes G (${plainG} → ${g} S/m)`);

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, checks: 11}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5}); await rm(files, {recursive: true, force: true});
}
