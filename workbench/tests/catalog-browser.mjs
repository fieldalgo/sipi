// Real-browser check of the "any cross-section" catalog view on a staged browser workspace.
//   node workbench/tests/catalog-browser.mjs STAGED_DIR
// Covers: the catalog lists every registered template; every template's starting values
// build a valid editable document; generated fields per template; calculate with the
// right impedance label; geometry check; out-of-date marking; save as version 2 and
// reopen; automatic boxes resolved on save; a project mixing a guided pair and a catalog
// design exported and reopened.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-catalog-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-catalog-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout = 180000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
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
  const origin = await until(() => log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0], 'server launch');
  const chrome = process.env.CHROME || spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'}).stdout?.trim().split('\n')[0];
  assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port');
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target');
  const cdp = await connect(target.webSocketDebuggerUrl);
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  await cdp.call('Page.navigate', {url: origin + 'sipi.html'});
  await until(() => cdp.evaluate(`document.getElementById('project-bar')?.hidden === false`), 'workspace ready');
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  const q = (selector, read = el => el) => cdp.callFunction(`function (selector) { return (${read})(document.querySelector(selector)); }`, selector);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => q('#cat-status', el => el.textContent);
  const field = (name, value) => cdp.callFunction(function (name, value) { const i = document.querySelector(`label[data-parameter=${name}] input[type=number]`); i.value = value; i.dispatchEvent(new Event('input', {bubbles: true})); return true; }, name, value);
  const choose = template => cdp.callFunction(function (template) { const s = document.getElementById('cat-template'); s.value = template; s.dispatchEvent(new Event('change')); return true; }, template);
  const lastDownload = () => cdp.evaluate(`(async () => { const d = window.downloads.at(-1); return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);
  const setFile = async (selector, name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.callFunction(function (selector) { return document.querySelector(selector).dispatchEvent(new Event('change')) || true; }, selector);
  };

  // 1. Every registered template is offered and its starting values build a valid document.
  const engineCheck = await cdp.evaluate(`(async () => { const {BrowserTransport} = await import('./browser-transport.js'); const c = await import('./catalog.js');
    const t = new BrowserTransport(); try { const cat = await t.run({action: 'catalog'}); const bad = [];
      for (const e of cat.templates) { try { const r = await t.run(c.catalogRequest(c.newState(e), e, 'catalog-document')); if (r.schema !== 'sipi.template-section/2') bad.push([e.template, r.schema]); } catch (err) { bad.push([e.template, err.message]); } }
      return {count: cat.templates.length, forms: cat.templates.filter(e => e.form).length, bad}; } finally { await t.close(); } })()`);
  assert.deepEqual(engineCheck.bad, [], 'starting values must build every registered template');
  assert.ok(engineCheck.count > engineCheck.forms, `catalog ${engineCheck.count} beyond the ${engineCheck.forms} guided forms`);

  // 2. Add a catalog design: the catalog view replaces the guided pair view.
  await click('#design-new-catalog');
  await until(() => q('#cat-form', el => !el.hidden), 'catalog form');
  assert.equal(await q('#catalog-view', el => el.hidden), false); assert.equal(await q('#routes main', el => el.hidden), true);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('main').length`), 1, 'one main landmark');
  assert.equal(await q('#cat-template', el => el.options.length), engineCheck.count);
  assert.deepEqual(await cdp.evaluate(`[...document.getElementById('design-select').options].map(o => o.textContent)`), ['Design 1', 'Design 2']);

  // 3. Calculate the default pair, then an unequal pair with regenerated fields.
  await click('#cat-calculate');
  await until(async () => /Impedance calculated/.test(await status()), 'catalog calculation');
  assert.match(await q('#cat-metrics', el => el.textContent), /Differential impedance.*Common impedance/);
  assert.equal(await q('#cat-drawing', el => el.hidden), false);
  await choose('asymmetric_coupled_layered_microstrip');
  const names = await cdp.evaluate(`[...document.querySelectorAll('label[data-parameter]')].map(l => l.dataset.parameter)`);
  assert.ok(['left_width', 'right_width', 'lower_height', 'upper_eps_r'].every(n => names.includes(n)), names.join());
  assert.equal(await q('#cat-result', el => el.hidden), true, 'a new template starts without a result');
  await click('#cat-calculate');
  await until(async () => /Impedance calculated/.test(await status()), 'unequal pair calculation');
  assert.match(await q('#cat-metrics', el => el.textContent), /Forward differential \(Ic = 0\)/);

  // 4. Editing marks the result out of date and blocks its export.
  await field('left_width', '0.32');
  assert.deepEqual(await cdp.evaluate(`({stale: document.getElementById('cat-result').classList.contains('stale'), note: !document.querySelector('#cat-result > .stale-note').hidden, exportDisabled: document.getElementById('cat-export').disabled})`),
    {stale: true, note: true, exportDisabled: true});

  // 5. Geometry check (no solve), then save with an automatic box: version 2 with the resolved box.
  await click('#cat-preview');
  await until(async () => /Geometry checked/.test(await status()), 'geometry check');
  assert.equal(await q('label[data-parameter=box_width] input[type=checkbox]', el => el.checked), true, 'boxes start automatic');
  await click('#cat-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'design saved');
  const saved = JSON.parse((await lastDownload()).text);
  assert.equal(saved.schema, 'sipi.template-section/2'); assert.equal(saved.box_rule, 'v2');
  assert.equal(saved.template, 'asymmetric_coupled_layered_microstrip');
  assert.ok(saved.parameters.box_width > 0, 'automatic box resolved into the saved parameters');
  assert.equal(saved.parameters.left_width, 0.32 * 1e-3);

  // 6. Reopen it in the catalog view: exact values and version kept.
  await choose('microstrip');
  await setFile('#cat-file', 'unequal.json', JSON.stringify(saved));
  await until(async () => /Opened unequal\.json/.test(await status()), 'design reopened');
  assert.equal(await q('#cat-template', el => el.value), 'asymmetric_coupled_layered_microstrip');
  assert.equal(await q('label[data-parameter=left_width] input[type=number]', el => el.value), '0.32');
  await click('#cat-save');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'saved again');
  assert.deepEqual(JSON.parse((await lastDownload()).text).parameters, saved.parameters, 'unedited values saved exactly');

  // 7. A project with a guided pair and a catalog design, exported and reopened.
  await click('#project-export');
  await until(() => cdp.evaluate('window.downloads.length === 3'), 'project export');
  const project = JSON.parse((await lastDownload()).text);
  assert.deepEqual(project.designs.map(d => JSON.parse(d.source_text).template), ['coupled_microstrip', 'asymmetric_coupled_layered_microstrip']);
  await cdp.evaluate(`(() => { const s = document.getElementById('design-select'); s.value = s.options[0].value; s.dispatchEvent(new Event('change')); return true; })()`);
  await until(() => q('#catalog-view', el => el.hidden), 'guided view for a pair design');
  await click('#project-new');
  await setFile('#project-file', 'mixed.json', JSON.stringify(project));
  await until(() => cdp.evaluate(`document.getElementById('design-select').options.length === 2`), 'mixed project reopened');
  await cdp.evaluate(`(() => { const s = document.getElementById('design-select'); s.value = s.options[1].value; s.dispatchEvent(new Event('change')); return true; })()`);
  await until(() => q('#catalog-view', el => !el.hidden), 'catalog view for the catalog design');
  assert.equal(await q('label[data-parameter=left_width] input[type=number]', el => el.value), '0.32');

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, templates: engineCheck.count, guided: engineCheck.forms, checks: 7}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
