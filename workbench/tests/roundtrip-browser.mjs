// Files saved by the browser engine open unchanged in the `sipi` command line.
//   node workbench/tests/roundtrip-browser.mjs STAGED_DIR [--run]
// The Worker saves a guided pair (v1, v2), a catalog design, a width search, a
// transmission-line/8 model line and a project; `sipi validate` must return the same
// canonical bytes. With --run (real engine), `sipi run` results are compared with the
// browser's own calculations using the native/Worker parity criteria (1e-6 relative,
// 1e-7 absolute for S). Set SIPI_CLI to the command that runs the CLI (default:
// "$SIPI_PYTHON -m sipi"). Time budget: about 1 min; --run adds about 1 min.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const withRun = process.argv.includes('--run');
const python = process.env.SIPI_PYTHON || 'python';
const cliCommand = (process.env.SIPI_CLI || `${python} -m sipi`).split(' ').filter(Boolean);
const profile = await mkdtemp(join(tmpdir(), 'sipi-roundtrip-'));
const work = await mkdtemp(join(tmpdir(), 'sipi-roundtrip-files-'));
const owned = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout = 120000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
function cli(args) {
  const r = spawnSync(cliCommand[0], [...cliCommand.slice(1), ...args], {encoding: 'utf8'});
  if (r.status !== 0) throw new Error(`sipi ${args[0]} failed (${r.status}): ${r.stderr}`);
}
try {
  const server = spawn(python, ['-u', '-m', 'http.server', '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
  owned.push(server); let log = ''; server.stdout.on('data', d => log += d); server.stderr.on('data', d => log += d);
  const origin = await until(() => log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0], 'server launch', 30000);
  const chrome = process.env.CHROME || spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'}).stdout?.trim().split('\n')[0];
  assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const ws = new WebSocket(target.webSocketDebuggerUrl); let id = 0; const pending = new Map();
  await new Promise((ok, fail) => { ws.addEventListener('open', ok, {once: true}); ws.addEventListener('error', fail, {once: true}); });
  ws.addEventListener('message', event => { const d = JSON.parse(event.data); if (d.id && pending.has(d.id)) { const p = pending.get(d.id); pending.delete(d.id); d.error ? p.reject(new Error(JSON.stringify(d.error))) : p.resolve(d.result); } });
  const call = (method, params = {}) => new Promise((resolve, reject) => { const n = ++id; pending.set(n, {resolve, reject}); ws.send(JSON.stringify({id: n, method, params})); });
  const evaluate = async expression => { const r = await call('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true}); if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails)); return r.result.value; };
  await call('Page.enable'); await call('Runtime.enable');
  await call('Page.navigate', {url: origin + 'pair-preview.html'});
  await until(() => evaluate('document.readyState === "complete"'), 'page');

  // The browser engine saves every kind of file the web app writes.
  const saved = await evaluate(`(async () => {
    const {BrowserTransport} = await import('./browser-transport.js'); const c = await import('./catalog.js'); const ch = await import('./channel.js');
    const t = new BrowserTransport(); const run = r => t.run(r);
    const pair = {width: 3e-4, gap: 2e-4, substrate_height: 2e-4, thickness: 3.5e-5, eps_r: 4, box_width: 8e-3, air_height: 2e-3};
    try {
      const v1 = await run({action: 'template-document', template: 'coupled_microstrip', parameters: pair});
      const v2 = await run({action: 'template-document', template: 'coupled_microstrip', parameters: pair, schema: 'sipi.template-section/2'});
      const cat = await run({action: 'catalog'}); const e = cat.templates.find(x => x.template === 'asymmetric_coupled_microstrip');
      const catalog = await run(c.catalogRequest(c.newState(e), e, 'catalog-document'));
      const search = await run({...c.searchRequest(e, catalog.parameters, null, {variable: 'left_width', target: 100, lower: 0.1, upper: 0.6, tolerance: 0.1}), action: 'design-document'});
      const section = await run({action: 'catalog-document', template: 'coupled_microstrip', parameters: pair});
      const line = JSON.stringify(ch.lineDocument(section.document, {frequency_hz: [1e9, 5e9], length_m: 0.1, reference_ohms: 50, conductivity: 5.8e7, roughness: {kind: 'smooth'}, ground_thickness: 3.5e-5}));
      const project = (await run({action: 'project-create', text: v2.document_text, project_id: 'p', design_id: 'a', title: 'Board', label: 'A'})).project_text;
      const results = ${withRun} ? {section: (await run({action: 'catalog-analyze', template: 'coupled_microstrip', parameters: pair})).line,
        line: (await run({action: 'saved-analyze', text: line})).execution.result} : null;
      // The engine's canonical form adds resolved defaults (for example panel controls).
      const lineCanonical = (await run({action: 'saved-normalize', text: line})).document_text;
      return {files: {v1: v1.document_text, v2: v2.document_text, catalog: catalog.document_text, search: search.document_text, line, section: section.document_text}, lineCanonical,
        project, results};
    } finally { await t.close(); } })()`);

  const canonical = {};
  for (const [name, text] of Object.entries(saved.files)) {
    const input = join(work, name + '.json'), output = join(work, name + '.canonical.json');
    await writeFile(input, text); cli(['validate', input, '--output', output]);
    canonical[name] = await readFile(output, 'utf8');
    if (name !== 'line') assert.equal(canonical[name], text + '\n', `${name}: the browser saved canonical bytes`);
    else assert.equal(canonical[name], saved.lineCanonical + '\n', 'line: the CLI and the browser engine canonicalise to the same bytes');
  }
  const project = JSON.parse(saved.project);
  for (const design of project.designs) assert.equal(design.source_text, saved.files.v2, 'project design keeps the saved input');

  if (withRun) {
    const rel = (a, b) => Math.abs(a - b) / Math.max(Math.abs(a), Math.abs(b), 1e-300);
    const flat = v => Array.isArray(v) ? v.flat(Infinity) : [v];
    const receipt = async name => { const output = join(work, name + '.receipt.json'); cli(['run', join(work, name + '.json'), '--output', output]); return JSON.parse(await readFile(output, 'utf8')).execution.result; };
    const section = await receipt('section');
    for (const [key, name] of [['C', 'C_f_per_m'], ['L', 'L_h_per_m']])
      flat(section[name]).forEach((v, i) => assert.ok(rel(v, flat(saved.results.section[key])[i]) <= 1e-6, `${key} parity`));
    const line = await receipt('line');
    for (const key of ['R_ohm_per_m', 'L_h_per_m', 'G_s_per_m', 'C_f_per_m'])
      flat(line[key]).forEach((v, i) => assert.ok(rel(v, flat(saved.results.line[key])[i]) <= 1e-6, `${key} parity`));
    for (const part of ['real', 'imag'])
      flat(line.network.s[part]).forEach((v, i) => assert.ok(Math.abs(v - flat(saved.results.line.network.s[part])[i]) <= 1e-7, `S ${part} parity`));
  }
  console.log(JSON.stringify({staged, files: Object.keys(saved.files), validated: Object.keys(canonical).length, run: withRun}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true}); await rm(work, {recursive: true, force: true});
}
