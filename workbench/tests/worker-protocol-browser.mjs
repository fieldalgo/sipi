// Real-browser check of the Worker message protocol on a staged browser workspace.
//   node workbench/tests/worker-protocol-browser.mjs STAGED_DIR
// Covers: unchanged replies for {id, input}; hello identity; ordered progress stages;
// manifest SHA-256 pinning (match, mismatch, malformed); unknown message types.
import {spawn, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const manifestHash = createHash('sha256').update(await readFile(join(staged, 'runtime-manifest.json'))).digest('hex');
const profile = await mkdtemp(join(tmpdir(), 'sipi-worker-'));
const owned = [], errors = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout = 90000) {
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
const request = {action: 'analyze', template: 'coupled_microstrip', parameters: {width: 3e-4, gap: 2e-4, substrate_height: 2e-4, thickness: 3.5e-5, eps_r: 4, box_width: 8e-3, air_height: 2e-3}};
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
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable');
  await cdp.call('Page.navigate', {url: origin + 'pair-preview.html'});
  await until(() => cdp.evaluate('document.readyState === "complete"'), 'page load');
  // Raw Worker helpers: collect every message for an id until its reply, then 500 ms more.
  await cdp.evaluate(`(() => { window.raw = () => { const w = new Worker('./worker.js'); let n = 0; const log = [];
    w.onmessage = e => log.push(e.data);
    return {close: () => w.terminate(), send: async message => { const id = ++n; const start = log.length; w.postMessage({id, ...message});
      while (!log.slice(start).some(m => m.id === id && m.type !== 'progress')) await new Promise(r => setTimeout(r, 50));
      await new Promise(r => setTimeout(r, 500)); return log.slice(start).filter(m => m.id === id); }}; }; return true; })()`);

  // 1. The existing {id, input} form gets exactly one reply and no progress messages.
  const legacy = await cdp.callFunction(async function (request) { const w = raw(); try { return await w.send({input: request}); } finally { w.close(); } }, request);
  assert.equal(legacy.length, 1, 'one reply for the existing message form');
  assert.equal(legacy[0].status, 'complete', JSON.stringify(legacy[0]).slice(0, 400));
  assert.equal(legacy[0].result.runtime.manifest_sha256, manifestHash);

  // 2–3. hello with progress, then a calculation with progress, on one Worker with the right pin.
  const pinned = await cdp.callFunction(async function (request, manifestHash) { const w = raw(); try {
    const hello = await w.send({type: 'hello', progress: true, manifest_sha256: manifestHash});
    const calc = await w.send({input: request, progress: true, manifest_sha256: manifestHash});
    const unknown = await w.send({type: 'shutdown'});
    const malformed = await w.send({input: {}, manifest_sha256: 'ABC'});
    const after = await w.send({input: request});
    return {hello, calc, unknown, malformed, after}; } finally { w.close(); } }, request, manifestHash);
  const stages = pinned.hello.filter(m => m.type === 'progress').map(m => m.stage);
  const order = ['manifest', 'verify', 'runtime', 'packages', 'engine'];
  assert.deepEqual([...new Set(stages)], order, 'loading stages in order');
  const verify = pinned.hello.filter(m => m.stage === 'verify');
  assert.ok(verify.every((m, i) => i === 0 || m.loaded >= verify[i - 1].loaded), 'verify progress is monotonic');
  assert.equal(verify.at(-1).loaded, verify.at(-1).total, 'every declared byte verified');
  const hello = pinned.hello.at(-1);
  assert.equal(hello.status, 'complete');
  assert.equal(hello.result.manifest_sha256, manifestHash);
  assert.equal(typeof hello.result.sipi, 'string');
  assert.ok(hello.result.engine_commit && hello.result.pyodide && hello.result.wasm_heap_bytes > 0);
  assert.deepEqual(pinned.calc.filter(m => m.type === 'progress').map(m => m.stage), ['calculating'], 'loaded engine: calculation stage only');
  assert.equal(pinned.calc.at(-1).status, 'complete');
  assert.match(pinned.unknown[0].message, /Unknown Worker message type/);
  assert.ok(!pinned.unknown[0].fatal);
  assert.match(pinned.malformed[0].message, /64 lowercase hex/);
  assert.equal(pinned.after.at(-1).status, 'complete', 'refused messages leave the engine usable');

  // 4. A wrong pin is refused before the engine loads, and is fatal.
  const wrong = await cdp.callFunction(async function (pin) { const w = raw(); try { return await w.send({type: 'hello', progress: true, manifest_sha256: pin}); } finally { w.close(); } }, '0'.repeat(64));
  const reply = wrong.at(-1);
  assert.equal(reply.status, 'error'); assert.ok(reply.fatal); assert.match(reply.message, /expected SHA-256/);
  assert.deepEqual(wrong.filter(m => m.type === 'progress').map(m => m.stage), ['manifest'], 'nothing past the manifest');

  // 5. BrowserTransport: progress callback and info().
  const viaTransport = await cdp.callFunction(async function (request, manifestHash) { const {BrowserTransport} = await import('./browser-transport.js');
    const stages = []; const t = new BrowserTransport({manifestSha256: manifestHash, onProgress: p => stages.push(p.stage)});
    try { const info = await t.info(); const result = await t.run(request); return {info, stages, ok: !!result.runtime}; } finally { await t.close(); } }, request, manifestHash);
  assert.equal(viaTransport.info.manifest_sha256, manifestHash);
  assert.ok(viaTransport.ok);
  assert.deepEqual([...new Set(viaTransport.stages)], [...order, 'calculating']);
  assert.deepEqual(errors, [], 'no uncaught page or Worker exceptions');
  console.log(JSON.stringify({staged, manifest_sha256: manifestHash, sipi: hello.result.sipi, stages: order, checks: 5}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true});
}
