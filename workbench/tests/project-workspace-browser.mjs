// Real-browser check of the shell's project workspace on a staged browser workspace.
//   node workbench/tests/project-workspace-browser.mjs STAGED_DIR
// Covers browser storage across reloads, design copy/switch/rename/delete, export as an
// engine project, reopening it, adding version-1 and version-2 designs with their versions
// kept, refusal of other files, and controls locked during a calculation.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-project-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-project-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout = 120000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
async function connect(url) {
  const ws = new WebSocket(url); let id = 0; const pending = new Map();
  await new Promise((ok, fail) => { ws.addEventListener('open', ok, {once: true}); ws.addEventListener('error', fail, {once: true}); });
  const dialogs = [];
  ws.addEventListener('message', event => {
    const data = JSON.parse(event.data);
    if (data.id && pending.has(data.id)) { const p = pending.get(data.id); pending.delete(data.id); data.error ? p.reject(new Error(JSON.stringify(data.error))) : p.resolve(data.result); }
    else if (data.method === 'Runtime.exceptionThrown') errors.push(data.params.exceptionDetails);
    else if (data.method === 'Page.javascriptDialogOpening') { dialogs.push(data.params.message); ws.send(JSON.stringify({id: ++id, method: 'Page.handleJavaScriptDialog', params: {accept: true}})); }
    else if (data.method === 'Network.requestWillBeSent' && /^https?:/.test(data.params.request.url) && !data.params.request.url.startsWith('http://127.0.0.1:')) remote.push(data.params.request.url);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => { const n = ++id; pending.set(n, {resolve, reject}); ws.send(JSON.stringify({id: n, method, params})); });
  return {call, dialogs, async callFunction(declaration, ...args) {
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
  let loads = 0;
  const open = async () => {
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads)});
    await until(() => cdp.callFunction(function (loads) { return location.search === '?load=' + loads && document.getElementById('project-bar')?.hidden === false; }, loads), 'workspace ready');
    await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  };
  const value = id => cdp.callFunction(function (id) { return document.getElementById(id).value; }, id);
  const note = () => cdp.evaluate(`document.getElementById('storage-note').textContent`);
  const designs = () => cdp.evaluate(`[...document.getElementById('design-select').options].map(o => o.textContent)`);
  const type = (id, text, event = 'input') => cdp.callFunction(function (id, text, event) { const e = document.getElementById(id); e.value = text; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, id, text, event);
  const choose = id => cdp.callFunction(function (label) { const s = document.getElementById('design-select'); s.value = [...s.options].find(o => o.textContent === label).value; s.dispatchEvent(new Event('change')); return true; }, id);
  const click = id => cdp.callFunction(function (id) { return document.getElementById(id).click(); }, id);
  const setFile = async (name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: '#project-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.getElementById('project-file').dispatchEvent(new Event('change')) || true`);
  };
  const lastDownload = () => cdp.evaluate(`(async () => { const d = window.downloads.at(-1); return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);

  // 1. A new browser profile starts one design stored in this browser; edits survive a reload.
  await open();
  assert.deepEqual(await designs(), ['Design 1']);
  assert.match(await note(), /Stored in this browser only/);
  await type('width', '0.27');
  assert.match(await note(), /Export the project to keep a file/);
  await pause(600); await open();
  assert.equal(await value('width'), '0.27', 'edit restored from browser storage');

  // 2. Copy, edit, rename and switch designs; each keeps its own inputs.
  await click('design-copy');
  assert.deepEqual(await designs(), ['Design 1', 'Design 2']);
  await type('width', '0.22'); await type('design-label', 'Narrow', 'change');
  assert.deepEqual(await designs(), ['Design 1', 'Narrow']);
  await choose('Design 1'); assert.equal(await value('width'), '0.27');
  await choose('Narrow'); assert.equal(await value('width'), '0.22');
  await click('design-copy'); assert.equal((await designs()).length, 3);
  await click('design-delete');
  assert.deepEqual(await designs(), ['Design 1', 'Narrow'], 'unexported design deleted after confirmation');

  // 3. Export: an engine project with both designs as version-2 editable sections.
  await type('project-title', 'Board A', 'change');
  await click('project-export');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'project export');
  const exported = await lastDownload();
  assert.equal(exported.name, 'sipi-project.json');
  const project = JSON.parse(exported.text);
  assert.equal(project.schema, 'sipi.project/1'); assert.equal(project.title, 'Board A');
  assert.deepEqual(project.designs.map(d => d.label), ['Design 1', 'Narrow']);
  assert.deepEqual(project.designs.map(d => JSON.parse(d.source_text).schema), ['sipi.template-section/2', 'sipi.template-section/2']);
  assert.equal(JSON.parse(project.designs[1].source_text).parameters.width, 0.22 * 1e-3);
  assert.match(await note(), /^Exported at /);
  assert.equal(await cdp.evaluate(`document.getElementById('design-delete').disabled`), true, 'saved designs cannot be removed');
  assert.equal(await cdp.evaluate(`document.getElementById('project-title').readOnly`), true);

  // 4. New project (an unexported edit asks first), then reopen the exported file.
  await type('gap', '0.25');
  const asked = cdp.dialogs.length;
  await click('project-new');
  assert.equal(cdp.dialogs.length, asked + 1, 'unexported changes ask before a new project');
  assert.deepEqual(await designs(), ['Design 1']); assert.equal(await value('width'), '0.3');
  await setFile('board.json', exported.text);
  await until(async () => (await designs()).length === 2, 'project opened');
  assert.equal(await value('project-title'), 'Board A');
  await choose('Narrow'); assert.equal(await value('width'), '0.22');
  assert.match(await note(), /Opened from board\.json|Stored in this browser only/);

  // 5. A version-1 design file is added and saved again as version 1.
  // The engine writes a genuine version-1 file (a relabelled version-2 file would not load).
  const base = JSON.parse(project.designs[0].source_text);
  const v1 = await cdp.callFunction(async function (template, parameters) { const {BrowserTransport} = await import('./browser-transport.js'); const t = new BrowserTransport();
    try { return (await t.run({action: 'template-document', template, parameters})).document_text; } finally { await t.close(); } }, base.template, {...base.parameters, width: 0.35e-3});
  assert.equal(JSON.parse(v1).schema, 'sipi.template-section/1');
  await setFile('legacy.json', v1);
  await until(async () => (await designs()).includes('legacy'), 'version-1 design added');
  assert.equal(await value('width'), '0.35');
  await click('project-export');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'second export');
  const second = JSON.parse((await lastDownload()).text);
  assert.deepEqual(second.designs.map(d => [d.label, JSON.parse(d.source_text).schema]),
    [['Design 1', 'sipi.template-section/2'], ['Narrow', 'sipi.template-section/2'], ['legacy', 'sipi.template-section/1']]);

  // 6. Other files are refused and leave the workspace unchanged.
  await setFile('other.json', JSON.stringify({schema: 'sipi.impedance-study/1'}));
  await until(async () => /^Not opened: /.test(await note()), 'refusal');
  assert.equal((await designs()).length, 3);
  await setFile('broken.json', '{');
  await until(async () => /not JSON/.test(await note()), 'invalid JSON refusal');

  // 7. Project controls are locked while a calculation runs.
  await click('calculate');
  await until(() => cdp.evaluate(`document.getElementById('project-export').disabled && document.getElementById('design-select').disabled`), 'locked while calculating', 20000);
  await until(() => cdp.evaluate(`!document.getElementById('result').hidden && !document.getElementById('project-export').disabled`), 'unlocked after the result');

  assert.ok(cdp.dialogs.length >= 2, 'delete and new project asked for confirmation');
  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, designs: second.designs.length, dialogs: cdp.dialogs.length, checks: 7}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
