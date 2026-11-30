// Real-browser check of the TDR/TDT panel of module 2 on a staged browser workspace.
//   node workbench/tests/tdr-browser.mjs STAGED_DIR
// A synthetic lossless 60 Ω, 1 ns line (0–20 GHz every 100 MHz, written here) is opened in
// module 2. Covers: the window rule beside the inputs and as the default; a TDR reading the
// line impedance; the distance axis; a short window flagged and the engine's wrap note with
// guidance; TDT; the engine's refusal of mixed-mode on two ports in its own words; out-of-date
// marking; export, save and reopen of the document and receipt; layer peeling; the phone
// hand-off and 390 px; Korean; no remote request. Time budget: about 1 min.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-tdr-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-tdr-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout = 180000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
// A lossless 60 Ω line of 1 ns between 50 Ω ports: S11 = Γ(1 − e^(−2jθ))/(1 − Γ²e^(−2jθ)),
// S21 = (1 − Γ²)e^(−jθ)/(1 − Γ²e^(−2jθ)), θ = ωτ.
function line60() {
  const g = 10 / 110, tau = 1e-9, lines = ['! synthetic 60 ohm line', '# Hz S RI R 50'];
  const mul = ([a, b], [c, d]) => [a * c - b * d, a * d + b * c], div = ([a, b], [c, d]) => { const n = c * c + d * d; return [(a * c + b * d) / n, (b * c - a * d) / n]; };
  for (let k = 0; k <= 200; k++) {
    const f = k * 100e6, th = 2 * Math.PI * f * tau, e1 = [Math.cos(th), -Math.sin(th)], e2 = [Math.cos(2 * th), -Math.sin(2 * th)];
    const den = [1 - g * g * e2[0], -g * g * e2[1]];
    const s11 = div([g * (1 - e2[0]), -g * e2[1]], den), s21 = div(mul([1 - g * g, 0], e1), den);
    lines.push([f, s11[0], s11[1], s21[0], s21[1], s21[0], s21[1], s11[0], s11[1]].join(' '));
  }
  return lines.join('\n') + '\n';
}
async function connect(url) {
  const ws = new WebSocket(url); let id = 0; const pending = new Map();
  await new Promise((ok, fail) => { ws.addEventListener('open', ok, {once: true}); ws.addEventListener('error', fail, {once: true}); });
  ws.addEventListener('message', event => {
    const data = JSON.parse(event.data);
    if (data.id && pending.has(data.id)) { const p = pending.get(data.id); pending.delete(data.id); data.error ? p.reject(new Error(JSON.stringify(data.error))) : p.resolve(data.result); }
    else if (data.method === 'Runtime.exceptionThrown') errors.push(data.params.exceptionDetails);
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
  const set = (selector, value, event = 'input') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); if (e.type === 'checkbox') e.checked = value; else e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const text = id => q('#' + id, el => el.textContent);
  const settled = async (pattern, label, timeout) => {
    await until(async () => pattern.test(await text('tdr-status')) || await q('#tdr-status', el => el.classList.contains('error')), label, timeout);
    return text('tdr-status');
  };
  const setFile = async (input, name, body) => {
    const path = join(files, name); await writeFile(path, body);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: input});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.callFunction(function (selector) { return document.querySelector(selector).dispatchEvent(new Event('change')) || true; }, input);
  };
  const lastDownload = () => cdp.evaluate(`(async () => { const d = window.downloads.at(-1); return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);
  const channel = line60();
  let loads = 0;
  const open = async () => {
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads) + '#/channel'});
    await until(() => cdp.callFunction(function (loads) { return location.search === '?load=' + loads && document.getElementById('project-bar')?.hidden === false && !!document.getElementById('tdr-run'); }, loads), 'modules mounted', 60000);
    await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
    await set('#ch-names', 'near:s, far:s');
    await setFile('#ch-ts-file', 'line60.s2p', channel);
    await until(() => cdp.evaluate(`document.querySelectorAll('#ch-list label').length === 1 && document.getElementById('tdr-source').options.length === 1`), 'channel opened');
  };

  // 1. The window rule beside the inputs and as the default; data from 0 Hz.
  await open();
  assert.equal(await q('#tdr-duration', el => el.value), '10'); assert.equal(await q('#tdr-dc', el => el.value), 'auto');
  assert.equal(await text('tdr-dc-info'), 'Automatic: chosen by the engine’s rules when you calculate or save.'); assert.equal(await q('#tdr-port', el => el.value), 'near:s');
  assert.match(await text('tdr-window-help'), /^Data spacing 100\.0 MHz up to 20\.00 GHz: make the window at least 1\/Δf = 10\.00 ns/);

  // 2. A TDR reads the line impedance; the exported receipt holds the engine values.
  await click('#tdr-run');
  assert.match(await settled(/TDR calculated/, 'tdr'), /^TDR calculated: \d+ samples\.$/);
  assert.match(await text('tdr-summary'), /^TDR · single-ended · reference 50 Ω · rise 30\.0 ps/);
  assert.ok(await cdp.evaluate(`document.querySelectorAll('#tdr-values polyline').length >= 1 && document.querySelectorAll('#tdr-impedance polyline').length >= 1`));
  assert.ok((await cdp.evaluate(`[...document.querySelectorAll('#tdr-notes .eye-guidance')].map(p => p.textContent)`)).some(g => /^First-order reading: /.test(g)));
  await click('#tdr-export'); await until(() => cdp.evaluate('window.downloads.length === 1'), 'export', 10000);
  const receipt = await lastDownload(), parsed = JSON.parse(receipt.text);
  assert.equal(receipt.name, 'sipi-tdr-result.json'); assert.equal(parsed.request.input.schema, 'sipi.tdr/1');
  // Automatic low-frequency handling: the data start at 0 Hz, so the engine's rule gives "given".
  assert.equal(parsed.request.input.time_domain.dc, 'given');
  assert.match(await text('tdr-dc-info'), /^Automatic: given at 0 Hz — the data start at 0 Hz\.$/);
  const r = parsed.execution.result, inside = r.time_s.findIndex(t => t > 1e-9);   // t = 1 ns: half way along the line
  assert.ok(Math.abs(r.impedance_ohms[inside] - 60) < 0.5, 'Z inside the 60 Ω line: ' + r.impedance_ohms[inside]);

  // 3. Distance from εeff; the axis switches to millimetres.
  assert.equal(await q('#tdr-axis option[value=distance]', el => el.disabled), true, 'no distance without a velocity');
  await set('#tdr-distance', 'eps_eff', 'change'); await set('#tdr-eps', '2.25');
  assert.equal(await q('#tdr-result', el => el.classList.contains('stale')), true); assert.equal(await q('#tdr-export', el => el.disabled), true);
  await click('#tdr-run'); await settled(/TDR calculated/, 'distance');
  await set('#tdr-axis', 'distance', 'change');
  assert.equal(await cdp.evaluate(`[...document.querySelectorAll('#tdr-impedance .plot-label')].map(t => t.textContent)[0]`), 'Distance · mm');

  // 4. A window shorter than 1/Δf is flagged beside the input; the engine reports the wrap.
  await set('#tdr-duration', '4');
  assert.equal(await q('#tdr-window-help', el => el.classList.contains('error')), true);
  await click('#tdr-run'); await settled(/TDR calculated/, 'short window');
  assert.ok((await cdp.evaluate(`[...document.querySelectorAll('#tdr-notes p:not(.eye-guidance)')].map(p => p.textContent)`)).some(n => /wrap/.test(n)), 'the engine note in its own words');
  assert.ok((await cdp.evaluate(`[...document.querySelectorAll('#tdr-notes .eye-guidance')].map(p => p.textContent)`)).some(g => /^Window: /.test(g)));
  await set('#tdr-duration', '10');

  // 5. Layer peeling adds the peeled profile; TDT has no impedance plot and no peeling.
  await set('#tdr-peel', true, 'change'); await set('#tdr-peel-until', '2.5');
  await click('#tdr-run'); await settled(/TDR calculated/, 'peeled');
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#tdr-impedance .plot-legend')].map(t => t.textContent)`), ['Z(t), first-order', 'Layer-peeled Z']);
  await set('#tdr-kind', 'tdt', 'change');
  assert.equal(await q('#tdr-peel', el => el.disabled), true); assert.equal(await q('#tdr-out', el => el.value), 'far:s');
  await click('#tdr-run'); assert.match(await settled(/TDT calculated/, 'tdt'), /^TDT calculated/);
  assert.equal(await q('#tdr-impedance', el => el.hidden), true);

  // 6. Mixed-mode on a two-port network is refused by the engine in its own words.
  await set('#tdr-kind', 'tdr', 'change'); await set('#tdr-basis', 'mixed-mode', 'change');
  await click('#tdr-run');
  await until(() => q('#tdr-status', el => el.classList.contains('error')), 'mixed-mode refusal');
  assert.match(await text('tdr-status'), /four/);
  await set('#tdr-basis', 'single-ended', 'change');

  // 7. Save the document and reopen it and the receipt.
  await click('#tdr-save'); await until(() => cdp.evaluate('window.downloads.length === 2'), 'save', 10000);
  const saved = await lastDownload();
  assert.equal(saved.name, 'sipi-tdr.json'); assert.equal(JSON.parse(saved.text).schema, 'sipi.tdr/1');
  await set('#tdr-rise', '45');
  await setFile('#tdr-file', 'saved-tdr.json', saved.text);
  assert.match(await settled(/Opened saved-tdr\.json\./, 'open document'), /Calculate to run it/);
  assert.equal(await q('#tdr-rise', el => el.value), '30'); assert.equal(await q('#tdr-peel', el => el.checked), true);
  await setFile('#tdr-file', 'result.json', receipt.text);
  assert.match(await settled(/Opened result\.json: /, 'open receipt'), /checked against its own input/);
  const edited = JSON.parse(receipt.text); edited.request.input.rise.t20_80_s = 4e-11;
  await setFile('#tdr-file', 'edited.json', JSON.stringify(edited));
  await until(() => q('#tdr-status', el => el.classList.contains('error')), 'edited receipt');
  assert.match(await text('tdr-status'), /does not match its own input/);

  // 8. Korean: interface translated; engine notes in their own words with Korean guidance.
  await click('#tdr-run'); await settled(/TDR calculated/, 'before korean');
  const notes = await cdp.evaluate(`[...document.querySelectorAll('#tdr-notes p:not(.eye-guidance)')].map(p => p.textContent)`);
  await click('#lang-toggle'); await pause(200);
  assert.equal(await text('tdr-heading'), 'TDR과 TDT');
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#tdr-notes p:not(.eye-guidance)')].map(p => p.textContent)`), notes);
  assert.ok((await cdp.evaluate(`[...document.querySelectorAll('#tdr-notes .eye-guidance')].map(p => p.textContent)`)).every(g => /안내: /.test(g)));
  assert.match(await text('tdr-summary'), /^TDR · 단일 종단 · 기준 임피던스 50 Ω/);
  await click('#lang-toggle'); await pause(200);

  // 8b. Automatic low-frequency handling by the engine's rules (dc-choice, no field solve).
  //     An opened document keeps its own dc; Automatic on an RLGC model without 0 Hz picks
  //     "model"; Touchstone data without 0 Hz fall back to "extrapolate" with the engine's
  //     reason in its own words and a guidance line.
  const rlgcDoc = {...JSON.parse(saved.text), network: {kind: 'rlgc', frequency_hz: Array.from({length: 200}, (_, k) => (k + 1) * 100e6), length_m: 0.15,
    reference_ohms: 50, names: ['s'], R: [[0]], L: [[60 / 1.5e8]], G: [[0]], C: [[1 / (60 * 1.5e8)]]}};
  rlgcDoc.time_domain = {...rlgcDoc.time_domain, dc: 'extrapolate'}; delete rlgcDoc.layer_peeling;
  await setFile('#tdr-file', 'rlgc-tdr.json', JSON.stringify(rlgcDoc));
  await settled(/Opened rlgc-tdr\.json\./, 'open rlgc document');
  assert.equal(await q('#tdr-dc', el => el.value), 'extrapolate', 'an opened document keeps its dc');
  await set('#tdr-dc', 'auto', 'change');
  await click('#tdr-run'); assert.match(await settled(/TDR calculated/, 'rlgc auto'), /^TDR calculated/);
  assert.match(await text('tdr-dc-info'), /^Automatic: model at 0 Hz — every nested model has a 0 Hz response/);
  await click('#tdr-export'); await until(() => cdp.evaluate('window.downloads.length === 3'), 'export model', 10000);
  assert.equal(JSON.parse((await lastDownload()).text).request.input.time_domain.dc, 'model');
  const bandpass = channel.split('\n').filter(line => !/^0 /.test(line)).join('\n');
  await setFile('#ch-ts-file', 'bandpass.s2p', bandpass);
  await until(() => cdp.evaluate(`[...document.getElementById('tdr-source').options].some(o => /bandpass/.test(o.textContent))`), 'bandpass network listed');
  await cdp.evaluate(`(() => { const s = document.getElementById('tdr-source'); s.value = [...s.options].find(o => /bandpass/.test(o.textContent)).value; s.dispatchEvent(new Event('change')); return true; })()`);
  assert.equal(await q('#tdr-dc', el => el.value), 'auto');
  await click('#tdr-run'); assert.match(await settled(/TDR calculated/, 'bandpass auto'), /^TDR calculated/);
  const info = await cdp.evaluate(`[...document.querySelectorAll('#tdr-dc-info p')].map(p => [p.textContent, p.hasAttribute('data-i18n-skip'), p.className])`);
  assert.match(info[0][0], /^Automatic: extrapolate to 0 Hz/);
  assert.ok(/^dc 'model': network: Touchstone data hold no model to evaluate at 0 Hz/.test(info[1][0]) && info[1][1], 'the engine reason, as written');
  assert.match(info[2][0], /^Unavailable model: /);
  const dcNotes = await cdp.evaluate(`[...document.querySelectorAll('#tdr-notes p')].map(p => p.textContent)`);
  const at = dcNotes.findIndex(n => /^DC extrapolated to /.test(n));
  assert.ok(at >= 0 && /^Extrapolation: /.test(dcNotes[at + 1]), 'engine DC note with guidance: ' + dcNotes.join(' | '));
  await click('#lang-toggle'); await pause(200);
  const infoKo = await cdp.evaluate(`[...document.querySelectorAll('#tdr-dc-info p')].map(p => p.textContent)`);
  assert.match(infoKo[0], /^자동: 0 Hz로 외삽/); assert.equal(infoKo[1], info[1][0]); assert.match(infoKo[2], /^모델 계산 불가: /);
  await click('#lang-toggle'); await pause(200);

  // 9. Phone: a light TDR runs; a fine time step is saved for a computer; no overflow at 390 px.
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await cdp.call('Emulation.setTouchEmulationEnabled', {enabled: true, maxTouchPoints: 5});
  await open();
  await click('#tdr-run'); await settled(/TDR calculated/, 'light tdr on a phone');
  await set('#tdr-dt', '0.05');
  await click('#tdr-run');
  await until(() => q('#handoff', el => !el.hidden), 'hand-off', 20000);
  await click('#handoff-save'); await until(() => cdp.evaluate('window.downloads.length === 1'), 'hand-off download', 20000);
  const handoff = await lastDownload();
  assert.equal(handoff.name, 'sipi-tdr.json'); assert.equal(JSON.parse(handoff.text).time_domain.dt_s, 5e-14);
  assert.ok(await cdp.evaluate('document.scrollingElement.scrollWidth - innerWidth') <= 0, 'no horizontal overflow at 390 px');

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, checks: 9}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
