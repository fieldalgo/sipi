// Browser-runtime baseline measurement for a staged browser workspace.
// It measures; it does not assert numerical results. No automation package is required.
//
//   node workbench/tests/web-baseline-browser.mjs STAGED_DIR OUTPUT.json [--design] [--mobile]
//
// STAGED_DIR is the output of workbench/packaging/browser.py. The record keeps
// the manifest hash, engine commit and browser version beside every timing.
import {spawn, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const [stagedArg, outputArg, ...flags] = process.argv.slice(2);
assert.ok(stagedArg && outputArg, 'Usage: web-baseline-browser.mjs STAGED_DIR OUTPUT.json [--design] [--mobile]');
const staged = resolve(stagedArg), output = resolve(outputArg);
const withDesign = flags.includes('--design'), mobile = flags.includes('--mobile');
const manifestText = await readFile(join(staged, 'runtime-manifest.json'), 'utf8');
const manifest = JSON.parse(manifestText);
const profile = await mkdtemp(join(tmpdir(), 'sipi-baseline-'));
const owned = [], errors = [], remoteRequests = [];
const transfers = new Map(); // requestId -> {url, bytes}
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout = 90000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
class CDP {
  constructor(url) {
    this.id = 0; this.pending = new Map(); this.ws = new WebSocket(url);
    this.ready = new Promise((ok, fail) => { this.ws.addEventListener('open', ok, {once: true}); this.ws.addEventListener('error', fail, {once: true}); });
    this.ws.addEventListener('message', event => {
      const data = JSON.parse(event.data);
      if (data.id) {
        const p = this.pending.get(data.id); if (!p) return;
        clearTimeout(p.timer); this.pending.delete(data.id);
        data.error ? p.reject(new Error(JSON.stringify(data.error))) : p.resolve(data.result);
      } else if (data.method === 'Target.attachedToTarget') {
        const {sessionId} = data.params;
        (async () => {
          await this.call('Network.enable', {}, sessionId);
          await this.call('Runtime.enable', {}, sessionId);
          await this.call('Runtime.runIfWaitingForDebugger', {}, sessionId);
        })().catch(error => errors.push({workerAttach: error.message}));
      } else if (data.method === 'Runtime.exceptionThrown') errors.push(data.params.exceptionDetails);
      else if (data.method === 'Network.requestWillBeSent') {
        const url = data.params.request.url;
        if (/^https?:/.test(url) && !url.startsWith('http://127.0.0.1:')) remoteRequests.push(url);
        transfers.set((data.sessionId || '') + data.params.requestId, {url, bytes: 0});
      } else if (data.method === 'Network.loadingFinished') {
        const row = transfers.get((data.sessionId || '') + data.params.requestId);
        if (row) row.bytes = data.params.encodedDataLength;
      }
    });
  }
  async call(method, params = {}, sessionId, timeout = 30000) {
    await this.ready; const id = ++this.id;
    return new Promise((ok, fail) => {
      const timer = setTimeout(() => { this.pending.delete(id); fail(new Error('CDP timeout ' + method)); }, timeout);
      this.pending.set(id, {resolve: ok, reject: fail, timer});
      this.ws.send(JSON.stringify({id, method, params, ...(sessionId ? {sessionId} : {})}));
    });
  }
  async callFunction(declaration, ...args) {
    // Fixed function source; values travel as CDP call arguments and never become code.
    const global = await this.call('Runtime.evaluate', {expression: 'globalThis'});
    const r = await this.call('Runtime.callFunctionOn', {functionDeclaration: String(declaration), objectId: global.result.objectId,
      arguments: args.map(value => ({value})), awaitPromise: true, returnByValue: true}, undefined, 600000);
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
    return r.result.value;
  }
  async evaluate(expression, timeout = 600000) {
    const r = await this.call('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true}, undefined, timeout);
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
    return r.result.value;
  }
}

// Example presets of the pair preview (workbench/ui/pair-preview.js), as engine requests in SI.
const presets = [
  {id: 'surface', template: 'coupled_microstrip', width: .3, gap: .2, height: .2, thickness: .035, eps_r: 4, box_width: 8, air_height: 2},
  {id: 'compact', template: 'coupled_microstrip', width: .18, gap: .15, height: .12, thickness: .018, eps_r: 4.1, box_width: 8, air_height: 2},
  {id: 'buried', template: 'coupled_stripline', width: .3, gap: .2, height: 1, thickness: .035, eps_r: 4, box_width: 8},
  {id: 'thin', template: 'coupled_stripline', width: .16, gap: .16, height: .6, thickness: .018, eps_r: 3.8, box_width: 8},
];
function request(preset, action) {
  const mm = v => v * 1e-3, stripline = preset.template === 'coupled_stripline';
  const parameters = {width: mm(preset.width), gap: mm(preset.gap), thickness: mm(preset.thickness), eps_r: preset.eps_r,
    box_width: mm(preset.box_width), [stripline ? 'plane_spacing' : 'substrate_height']: mm(preset.height),
    ...(stripline ? {} : {air_height: mm(preset.air_height)})};
  return {action, template: preset.template, parameters};
}

const record = {schema: 'sipi.web-baseline/1', started: new Date().toISOString(), staged: staged,
  manifest_sha256: createHash('sha256').update(manifestText).digest('hex'),
  engine_commit: manifest.engine_commit, shared_commit: manifest.shared_commit, pyodide: manifest.pyodide,
  staged_bytes: manifest.staged_bytes ?? null, mobile_emulation: mobile, runs: []};
try {
  const server = spawn(process.env.SIPI_PYTHON || 'python', ['-u', '-m', 'http.server', '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
  owned.push(server); let serverLog = '';
  server.stdout.on('data', d => serverLog += d); server.stderr.on('data', d => serverLog += d);
  const origin = await until(() => serverLog.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0], 'server launch');
  const found = spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'});
  const chrome = process.env.CHROME || found.stdout?.trim().split('\n')[0];
  assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');
  const browser = spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--disable-background-networking', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()});
  owned.push(browser);
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port');
  const version = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json();
  record.browser = version.Browser;
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target');
  const cdp = new CDP(target.webSocketDebuggerUrl);
  await cdp.call('Network.enable'); await cdp.call('Runtime.enable'); await cdp.call('Page.enable');
  await cdp.call('Network.setCacheDisabled', {cacheDisabled: false});
  await cdp.call('Target.setAutoAttach', {autoAttach: true, waitForDebuggerOnStart: true, flatten: true});
  if (mobile) await cdp.call('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await cdp.call('Page.navigate', {url: origin + 'pair-preview.html'});
  await until(() => cdp.evaluate('document.readyState === "complete" && document.documentElement.dataset.runtime'), 'page load');
  assert.equal(await cdp.evaluate('document.documentElement.dataset.runtime'), 'browser', 'Measure a staged browser workspace');
  await cdp.evaluate(`(async () => { const {BrowserTransport} = await import('./browser-transport.js'); window.__t = new BrowserTransport(); return true; })()`);
  const run = async (label, input) => {
    const started = Date.now();
    const value = await cdp.callFunction(function (input) { return window.__t.run(input).then(r => ({ok: true, runtime: r.runtime ?? r.execution?.runtime ?? null, engine: r.engine ?? null, document: r.document ?? null, z: r.line ? [r.line.z_diff, r.line.z_common] : null}), e => ({ok: false, message: e.message})); }, input);
    const row = {label, action: input.action, wall_ms: Date.now() - started, ok: value.ok, message: value.message, runtime: value.runtime, z: value.z};
    record.runs.push(row); console.log(JSON.stringify(row));
    return value;
  };
  const lossLine = (document, thickness) => ({schema: 'sipi.transmission-line/8', cross_section: document, frequency_hz: [1e9, 5e9, 10e9], materials: {},
    conductor: {kind: 'surface', conductivity: 58e6, ground_thickness: thickness, relative_permeability: 1, roughness: {kind: 'smooth'}}, length_m: 1, reference_ohms: 50});
  for (const preset of presets) {
    const input = request(preset, 'analyze');
    await run(`analyze:${preset.id}`, input);
    const geometry = await run(`loss-document:${preset.id}`, {...input, action: 'document'});
    if (geometry.ok) await run(`loss:${preset.id}`, {action: 'saved-analyze', text: JSON.stringify(lossLine(geometry.document, input.parameters.thickness)), diagnostics: ['modes']});
  }
  if (withDesign) {
    const design = {...request(presets[0], 'design'), design: {target: 100, bounds: [1e-4, 6e-4], tolerance: 0.1}};
    await run('design:surface', design);
    await run('after-design:surface', request(presets[0], 'analyze'));
  }
  // Cancel during a calculation, then measure the next calculation (includes engine reload).
  const cancelStarted = Date.now();
  await cdp.callFunction(function (input) { window.__c = window.__t.run(input).catch(e => e.name); return true; }, request(presets[2], 'analyze'));
  await pause(1000); await cdp.evaluate('window.__t.cancel().then(() => window.__c)');
  record.cancel = {cancel_ms: Date.now() - cancelStarted};
  await run('after-cancel:surface', request(presets[0], 'analyze'));
  // Transfer accounting: a file fetched twice is listed with count > 1.
  const byUrl = {};
  for (const {url, bytes} of transfers.values()) {
    if (!url.startsWith(origin)) continue;
    const path = url.slice(origin.length); byUrl[path] ??= {count: 0, bytes: 0};
    byUrl[path].count++; byUrl[path].bytes += bytes;
  }
  record.transfers = byUrl;
  record.transfer_bytes = Object.values(byUrl).reduce((s, r) => s + r.bytes, 0);
  record.repeated = Object.entries(byUrl).filter(([, r]) => r.count > 1).map(([path, r]) => ({path, count: r.count}));
  record.remote_requests = remoteRequests; record.errors = errors;
  record.finished = new Date().toISOString();
  await writeFile(output, JSON.stringify(record, null, 2));
  console.log(JSON.stringify({output, transfer_bytes: record.transfer_bytes, repeated: record.repeated.length, remote: remoteRequests.length}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true});
}
