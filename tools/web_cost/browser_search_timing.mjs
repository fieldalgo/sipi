// Copyright 2026 Yongha Kim (FieldAlgo)
// SPDX-License-Identifier: Apache-2.0
// Time the slow catalog width search in a real browser, through the page and its Worker.
// A measurement tool, not a test: it changes no product code or limit and asserts nothing
// about the times; the JSON records what happened.
//
//   node tools/web_cost/browser_search_timing.mjs STAGED_DIR --out timing.json \
//     [--chrome PATH] [--template NAME] [--targets 100,101,140] [--case-timeout-minutes 20]
//
// STAGED_DIR is the output of workbench/packaging/browser.py. It is served from 127.0.0.1 by
// a small static server in this process. The browser is CHROME (or --chrome), else the
// platform's usual Chrome or Chromium, started headless with the flags of the browser checks.
//
// Each target runs on a freshly loaded page, one at a time:
//   1. the engine is loaded with "Load the engine now" (timed on its own);
//   2. the catalog view opens (its template list is a light request, not timed);
//   3. the template (--template, default coupled_coated_unbacked_coplanar) keeps the catalog
//      starting values; the width search runs at the target with bounds 0.1-0.6 mm and
//      tolerance 0.5 Ohm (timed, from the click to the page's finished, limit or error message).
//      The default targets are those of the default template; pass --targets for another one.
// The page releases the Worker after a long calculation, so a fresh page per target keeps
// every search on an engine that has just loaded. The WebAssembly heap is the size the page
// shows after the run (the heap only grows, so this is its peak); the page reports it only
// for completed calculations.
import {spawn, spawnSync} from 'node:child_process';
import {createServer} from 'node:http';
import {existsSync} from 'node:fs';
import {mkdtemp, readFile, writeFile, rm, stat} from 'node:fs/promises';
import os from 'node:os';
import {extname, join, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

import {chromiumEnv} from '../../workbench/tests/chromium-env.mjs';
import {connect, pageEvents} from '../../workbench/tests/cdp.mjs';

const DEFAULT_TEMPLATE = 'coupled_coated_unbacked_coplanar';
const LOWER_MM = 0.1, UPPER_MM = 0.6, TOLERANCE_OHM = 0.5;
const RETRY_TEXT = 'stopped at the mesh point limit';
const LIMIT_TEXT = /exceeded the (?:fifteen|five)-minute limit/;

const args = process.argv.slice(2);
const option = (name, fallback) => { const i = args.indexOf(name); if (i < 0) return fallback; const v = args[i + 1]; args.splice(i, 2); return v; };
const out = option('--out', 'browser-search-timing.json');
const chromeOption = option('--chrome');
const TEMPLATE = option('--template', DEFAULT_TEMPLATE);
const targets = option('--targets', '100,101,140').split(',').map(Number);
const caseTimeout = Number(option('--case-timeout-minutes', '20')) * 60000;
const staged = resolve(args[0] || '.validation/sipi-web');
if (!targets.every(t => Number.isFinite(t) && t > 0)) throw new Error('--targets takes positive numbers, e.g. 100,101,140');
if (!/^[a-z][a-z0-9_]*$/.test(TEMPLATE)) throw new Error('--template takes a catalog template name, e.g. ' + DEFAULT_TEMPLATE);

const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(250); }
  throw new Error('Timed out: ' + label);
}

// The runner's Chrome: CHROME, --chrome, a Chrome or Chromium on PATH, or the usual install path.
function findChrome() {
  const given = chromeOption || process.env.CHROME;
  if (given) return given;
  const candidates = {
    darwin: ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium'],
    win32: [process.env.PROGRAMFILES, process.env['PROGRAMFILES(X86)'], process.env.LOCALAPPDATA].filter(Boolean)
      .map(base => join(base, 'Google', 'Chrome', 'Application', 'chrome.exe')),
  }[process.platform] ?? [];
  const found = candidates.find(path => existsSync(path));
  if (found) return found;
  if (process.platform !== 'win32') {
    const which = spawnSync('which', ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'], {encoding: 'utf8'});
    const path = which.stdout?.trim().split('\n')[0];
    if (path) return path;
  }
  throw new Error('Chrome or Chromium is required (set CHROME or pass --chrome).');
}

// A static server for the staged directory; explicit content types, so no platform table
// (for example the Windows registry) decides how scripts and WebAssembly are served.
const TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.wasm': 'application/wasm', '.txt': 'text/plain; charset=utf-8',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.ico': 'image/x-icon', '.zip': 'application/zip', '.whl': 'application/zip',
  '.tar': 'application/x-tar', '.py': 'text/plain; charset=utf-8'};
function serve(root) {
  const server = createServer(async (request, response) => {
    try {
      const path = decodeURIComponent(new URL(request.url, 'http://127.0.0.1').pathname);
      let file = resolve(root, '.' + path);
      if (file !== root && !file.startsWith(root + sep)) { response.writeHead(403).end(); return; }
      if ((await stat(file)).isDirectory()) file = join(file, 'index.html');
      const body = await readFile(file);
      response.writeHead(200, {'Content-Type': TYPES[extname(file).toLowerCase()] ?? 'application/octet-stream', 'Cache-Control': 'no-store'});
      response.end(body);
    } catch { response.writeHead(404).end(); }
  });
  return new Promise(ok => server.listen(0, '127.0.0.1', () => ok(server)));
}

function gitCommit() {
  if (process.env.GITHUB_SHA) return process.env.GITHUB_SHA;
  const tool = fileURLToPath(new URL('.', import.meta.url));
  const git = spawnSync('git', ['-C', tool, 'rev-parse', 'HEAD'], {encoding: 'utf8'});
  return git.status === 0 ? git.stdout.trim() : null;
}

const number = text => { const m = /([\d.]+)/.exec(text ?? ''); return m ? Number(m[1]) : null; };
const owned = [], errors = [], remote = [];
const profile = await mkdtemp(join(os.tmpdir(), 'sipi-timing-'));
const cpus = os.cpus();
const manifest = JSON.parse(await readFile(join(staged, 'runtime-manifest.json'), 'utf8'));
const report = {
  tool: 'tools/web_cost/browser_search_timing.mjs',
  started: new Date().toISOString(),
  request: {template: TEMPLATE, variable: 'width', targets_ohm: targets, lower_mm: LOWER_MM, upper_mm: UPPER_MM, tolerance_ohm: TOLERANCE_OHM,
    path: 'catalog view, page Worker; fresh page and engine load per target; catalog starting values'},
  environment: {
    os: {platform: process.platform, release: os.release(), arch: process.arch, runner_os: process.env.RUNNER_OS ?? null,
      runner_arch: process.env.RUNNER_ARCH ?? null, image: process.env.ImageOS ? `${process.env.ImageOS} ${process.env.ImageVersion ?? ''}`.trim() : null},
    cpu: {model: cpus[0]?.model?.trim() ?? null, count: cpus.length, available_parallelism: os.availableParallelism?.() ?? null},
    memory_bytes: os.totalmem(),
    node: process.version,
    browser: null,
    sipi_commit: gitCommit(),
    staged: {engine_commit: manifest.engine_commit ?? null, shared_commit: manifest.shared_commit ?? null,
      status: manifest.status ?? null, pyodide: manifest.pyodide ?? null, engine_ref: manifest.engine_ref ?? null},
  },
  cases: [],
};
const save = () => writeFile(out, JSON.stringify(report, null, 2) + '\n', 'utf8');
let failed = false;
try {
  const server = await serve(staged); owned.push(() => server.close());
  const origin = `http://127.0.0.1:${server.address().port}/`;
  const chrome = findChrome();
  const browser = spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run',
    '--no-default-browser-check', '--lang=en-US', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()});
  owned.push(() => browser.kill());
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 60000);
  const version = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json();
  report.environment.browser = {path: chrome, product: version.Browser, user_agent: version['User-Agent'], protocol: version['Protocol-Version']};
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 60000);
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: pageEvents({errors, remote, acceptDialogs: true})});
  owned.unshift(async () => {
    try { const b = await connect(version.webSocketDebuggerUrl); await b.call('Browser.close', {}, undefined, 10000); } catch { /* killed below */ }
  });
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  const q = (selector, read) => cdp.query(selector, read);
  const set = (selector, value, event = 'input') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const details = () => cdp.evaluate(`Object.fromEntries([...document.querySelectorAll('#engine-details dt')].map(dt => [dt.textContent, dt.nextElementSibling?.textContent ?? null]))`);
  report.environment.hardware_concurrency = null;

  for (const [index, target] of targets.entries()) {
    const record = {target_ohm: target, outcome: null, message: null, engine_load_s: null, elapsed_s: null, page_reported_s: null,
      mesh_retry: null, width_mm: null, history_width_mm: null, initial_ohm: null, refined_ohm: null, heap_mb_after_load: null, heap_mb_after_search: null,
      engine_loaded_before: null, engine_reloaded_during_search: null, starting_values: null};
    report.cases.push(record);
    try {
      // The workspace keeps its projects in the origin's storage and would reopen the previous
      // case's catalog design (which loads the engine); every case starts from empty storage.
      await cdp.call('Page.navigate', {url: 'about:blank'});
      await cdp.call('Storage.clearDataForOrigin', {origin: origin.replace(/\/$/, ''), storageTypes: 'all'});
      await cdp.call('Page.navigate', {url: origin + 'sipi.html?timing=' + (index + 1)});
      await until(() => cdp.callFunction(function (n) { return location.search === '?timing=' + n && document.getElementById('project-bar')?.hidden === false; }, index + 1), 'workspace ready', 180000);
      report.environment.hardware_concurrency ??= await cdp.evaluate('navigator.hardwareConcurrency');
      await until(() => cdp.evaluate(`document.body.dataset.phase === 'idle'`), 'idle page', 600000);
      // 1. Load the engine on its own (null when something on the page had loaded it already).
      record.engine_loaded_before = Boolean((await details())['Engine commit']);
      const loadStart = Date.now();
      await click('#engine-load');
      await until(async () => (await cdp.evaluate(`document.body.dataset.phase === 'idle'`)) && (await details())['Engine commit'], 'engine loaded', 600000);
      if (!record.engine_loaded_before) record.engine_load_s = (Date.now() - loadStart) / 1000;
      const identity = await details();
      record.engine = {sipi: identity.SIPI ?? null, engine_commit: identity['Engine commit'] ?? null, pyodide: identity.Pyodide ?? null};
      record.heap_mb_after_load = number(identity['WebAssembly heap']);
      // 2. The catalog view, then the template with its catalog starting values.
      await click('#design-new-catalog');
      await until(() => cdp.evaluate(`document.getElementById('cat-form')?.hidden === false && document.getElementById('cat-calculate')?.disabled === false`), 'catalog view', 300000);
      await set('#cat-template', TEMPLATE, 'change');
      await until(() => q('#cat-search-run', el => !el.disabled), 'template ready', 120000);
      if ((await q('#cat-template', el => el.value)) !== TEMPLATE) throw new Error(`template ${TEMPLATE} not offered`);
      record.starting_values = await cdp.evaluate(`Object.fromEntries([...document.querySelectorAll('label[data-parameter]')].map(l => [l.dataset.parameter, l.querySelector('input,select')?.value ?? null]))`);
      await set('#cat-search-variable', 'width', 'change');
      await set('#cat-target', String(target)); await set('#cat-lower', String(LOWER_MM)); await set('#cat-upper', String(UPPER_MM)); await set('#cat-tolerance', String(TOLERANCE_OHM));
      // Every status line while the search runs, to see whether the engine reloaded inside it.
      await cdp.evaluate(`(() => { window.timingLog = []; const s = document.getElementById('job-status'); new MutationObserver(() => window.timingLog.push(s.textContent)).observe(s, {childList: true, characterData: true, subtree: true}); return true; })()`);
      // 3. The search, timed from the click to the page's final message.
      const start = Date.now();
      await click('#cat-search-run');
      const tone = await until(() => q('#cat-status', el => el.classList.contains('success') ? 'success' : el.classList.contains('error') ? 'error' : null), 'search result', caseTimeout);
      record.elapsed_s = (Date.now() - start) / 1000;
      const status = await q('#cat-status', el => el.textContent);
      record.message = status;
      await until(() => cdp.evaluate(`document.body.dataset.phase === 'idle'`), 'idle after search', 60000);
      const last = await q('#job-status', el => el.textContent);
      if (/^Last calculation (?:finished|failed) in /.test(last)) record.page_reported_s = number(last.replace(/^Last calculation \w+ in /, ''));
      record.engine_reloaded_during_search = await cdp.evaluate(`window.timingLog.some(t => t.startsWith('Loading the calculation engine'))`);
      if (tone === 'success') {
        record.outcome = 'finished';
        record.mesh_retry = status.includes(RETRY_TEXT);
        const summary = await q('#cat-search-summary', el => el.textContent);
        const m = /^Width ([\d.]+) mm: initial ([\d.]+) Ω, refined ([\d.]+) Ω/.exec(summary);
        if (m) [record.width_mm, record.initial_ohm, record.refined_ohm] = m.slice(1).map(Number);
        record.summary = summary;
        // The page rounds the width it shows; the history it lists has the refined row's width (m).
        const history = JSON.parse(await q('#cat-search-history', el => el.textContent) || '[]');
        const refined = [...history].reverse().find(row => row.stage === 'refinement');
        record.history_width_mm = Number.isFinite(refined?.parameter) ? refined.parameter * 1e3 : null;
        record.history_rows = history.length;
        record.heap_mb_after_search = number((await details())['WebAssembly heap']);
      } else {
        record.outcome = LIMIT_TEXT.test(status) ? 'limit' : 'error';
        const summary = await q('#cat-search-result', el => el.hidden ? null : document.getElementById('cat-search-summary').textContent);
        if (summary) record.summary = summary;
      }
    } catch (error) {
      failed = true;
      record.outcome = 'driver-error'; record.message = error.message;
    }
    console.log(JSON.stringify({target_ohm: target, outcome: record.outcome, engine_load_s: record.engine_load_s, elapsed_s: record.elapsed_s,
      mesh_retry: record.mesh_retry, width_mm: record.width_mm, refined_ohm: record.refined_ohm}));
    await save();
  }
} catch (error) {
  failed = true; report.error = error.message;
} finally {
  report.finished = new Date().toISOString();
  report.page_errors = errors; report.remote_requests = remote;
  await save();
  for (const stop of owned) { try { await stop(); } catch { /* already gone */ } }
  await pause(500);
  await rm(profile, {recursive: true, force: true, maxRetries: 5, retryDelay: 500});
}
console.log('wrote ' + out);
process.exit(failed ? 1 : 0);
