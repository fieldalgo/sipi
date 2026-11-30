// Real-browser check of target searches, tolerance studies and computer receipts in the
// catalog view, on a staged browser workspace.
//   node workbench/tests/catalog-tools-browser.mjs STAGED_DIR
// With a real engine the search and the receipt each run one width search (minutes): the
// catalog's coupled microstrip at 100 Ω with the default 0.5 Ω tolerance (step 2).
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-tools-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-tools-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout = 600000) {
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
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const cdp = await connect(target.webSocketDebuggerUrl);
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  let loads = 0;
  const open = async () => {
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads)});
    await until(() => cdp.callFunction(function (loads) { return location.search === '?load=' + loads && document.getElementById('project-bar')?.hidden === false; }, loads), 'workspace ready', 120000);
    await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
    await cdp.evaluate(`document.getElementById('design-new-catalog').click() || true`);
    await until(() => cdp.evaluate(`document.getElementById('cat-form')?.hidden === false && document.getElementById('cat-calculate')?.disabled === false`), 'catalog design', 180000);
  };
  const q = (selector, read = el => el) => cdp.callFunction(`function (selector) { return (${read})(document.querySelector(selector)); }`, selector);
  const set = (selector, value, event = 'input') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => q('#cat-status', el => el.textContent);
  const setFile = async (name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: '#cat-receipt-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.getElementById('cat-receipt-file').dispatchEvent(new Event('change')) || true`);
  };
  await open();

  // 1. A form template (coupled microstrip) offers width searches and reviewed study inputs.
  assert.equal(await q('#cat-template', el => el.value), 'coupled_microstrip');
  assert.equal(await q('#cat-tools-note', el => el.textContent), '');
  assert.deepEqual(await cdp.evaluate(`[...document.getElementById('cat-search-variable').options].map(o => o.value)`), ['width']);
  const studyInputs = await cdp.evaluate(`[...document.getElementById('cat-study-var1').options].map(o => o.value)`);
  assert.ok(['width', 'gap', 'eps_r', 'substrate_height'].every(n => studyInputs.includes(n)) && !studyInputs.includes('box_width'), studyInputs.join());

  // 2. Find a width, then use it: the field changes and later results are cleared.
  //    The default tolerance (0.5 Ω) is left as the form gives it; the search stops at half
  //    of it. Native run of this request on the real engine: width 0.3207 mm, search
  //    100.069 Ω, refined 100.123 Ω, 11 evaluations (at the earlier 0.1 Ω default searched
  //    to the full tolerance the refined check missed by 0.023 Ω).
  assert.equal(await q('#cat-tolerance', el => el.value), '0.5');
  await set('#cat-target', '100'); await set('#cat-lower', '0.1'); await set('#cat-upper', '0.6');
  await click('#cat-search-run');
  await until(async () => /Value found/.test(await status()) || /error/.test(await q('#cat-status', el => el.className)), 'search');
  assert.match(await status(), /Value found/, await status());
  const summary = await q('#cat-search-summary', el => el.textContent);
  assert.match(summary, /^Width [\d.]+ mm: initial [\d.]+ Ω, refined [\d.]+ Ω \(target 100 Ω\)/);
  const found = summary.match(/^Width ([\d.]+) mm/)[1];
  await click('#cat-search-apply');
  assert.equal(await q('label[data-parameter=width] input[type=number]', el => el.value), found);
  assert.equal(await q('#cat-search-result', el => el.hidden), true, 'an applied value clears the search result');

  // 3. A corners study over two inputs: four rows, a summary, and an export.
  await set('#cat-study-mode', 'corners', 'change');
  await set('#cat-study-var1', 'gap', 'change'); await set('#cat-study-var2', 'eps_r', 'change');
  assert.ok(Number(await q('#cat-study-low1', el => el.value)) < Number(await q('#cat-study-high1', el => el.value)), 'bounds prefilled around the value');
  await click('#cat-study-run');
  await until(async () => /Study (complete|incomplete)/.test(await status()) || /error/.test(await q('#cat-status', el => el.className)), 'study');
  assert.match(await status(), /Study (complete|incomplete)/, await status());
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#cat-study-rows tr').length`), 4);
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#cat-study-head th')].map(t => t.textContent)`), ['Gap', 'εr', 'Differential impedance (symmetric pair) · Ω', 'Status']);
  await click('#cat-study-export');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'study export', 10000);
  await set('label[data-parameter=gap] input[type=number]', '0.21');
  assert.equal(await q('#cat-study-result', el => el.hidden), true, 'an edit clears the study');

  // 4. A receipt from the engine for the saved search: consistent, applicable; an edited copy warns.
  const receipt = await cdp.evaluate(`(async () => { const {BrowserTransport} = await import('./browser-transport.js'); const c = await import('./catalog.js'); const t = new BrowserTransport();
    try { const cat = await t.run({action: 'catalog'}); const e = cat.templates.find(x => x.template === 'coupled_microstrip');
      const s = c.newState(e); const doc = await t.run(c.catalogRequest(s, e, 'catalog-document'));
      const search = c.searchRequest(e, doc.parameters, null, {variable: 'width', target: 100, lower: 0.1, upper: 0.6, tolerance: 0.5});
      const saved = await t.run({...search, action: 'design-document'});
      return (await t.run({action: 'saved-receipt', text: saved.document_text})).receipt; } finally { await t.close(); } })()`);
  assert.equal(receipt.schema, 'sipi.execution-receipt/1');
  await setFile('result.json', JSON.stringify(receipt));
  await until(async () => /Opened result\.json/.test(await status()) || /Not opened/.test(await status()), 'receipt opened');
  assert.match(await q('#cat-receipt-summary', el => el.textContent), /^Receipt consistent with its own input\. Status complete\./);
  assert.equal(await q('#cat-receipt-apply', el => el.hidden), false);
  await click('#cat-receipt-apply');
  assert.match(await status(), /set from the computer's result/);
  const edited = structuredClone(receipt); edited.request.request_id = '0'.repeat(64);
  await setFile('edited.json', JSON.stringify(edited));
  await until(async () => /Opened edited\.json/.test(await status()), 'edited receipt opened');
  assert.match(await q('#cat-receipt-summary', el => el.textContent), /^Warning: the receipt does not match/);
  assert.equal(await q('#cat-receipt-apply', el => el.hidden), true, 'an inconsistent receipt cannot be applied');
  await setFile('other.json', '{"schema":"sipi.execution/1"}');
  await until(async () => /^Not opened: /.test(await status()), 'other file refused');

  // 5. A template without a guided form: Calculate only.
  await set('#cat-template', 'split_gap_broadside_stripline', 'change');
  assert.match(await q('#cat-tools-note', el => el.textContent), /not validated for this cross-section yet/);
  assert.equal(await q('#cat-search-run', el => el.disabled), true); assert.equal(await q('#cat-study-run', el => el.disabled), true);
  assert.equal(await q('#cat-calculate', el => el.disabled), false);

  // 6. On a phone the search is not started; the shell offers to save it for a computer.
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await cdp.call('Emulation.setTouchEmulationEnabled', {enabled: true, maxTouchPoints: 5});
  await open();
  await click('#cat-search-run');
  await until(() => q('#handoff', el => !el.hidden), 'hand-off shown', 120000);
  assert.match(await status(), /limited to a computer/);
  await click('#handoff-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'hand-off saved', 120000);
  const saved = await cdp.evaluate(`(async () => { const d = window.downloads[0]; return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);
  assert.equal(saved.name, 'sipi-width-search.json');
  assert.match(JSON.parse(saved.text).schema, /^sipi\.impedance-design\//);

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, found_width_mm: found, handoff: JSON.parse(saved.text).schema, checks: 6}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
