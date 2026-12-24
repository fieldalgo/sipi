import {timedWait} from './waits.mjs';
// Real-browser check of the bare plane network on the power delivery route (sipi.pdn/1).
//   node workbench/tests/plane-pair-browser.mjs STAGED_DIR
// Covers: every port open, no target and the plane network in the result; calculate in the
// browser engine (WebAssembly); the bare planes' |Z| and their Touchstone file; that file
// against the native adapter of the same saved document on this computer (every number
// within compare_receipts.py's 1e-9 relative or 1e-12 absolute, the ROUNDTRIP.md criterion),
// and the exported receipt against `sipi run`; reopen the receipt (checked, not run): the
// same Touchstone file; out-of-date marking; Korean. Set SIPI_CLI to the command that runs
// the CLI (default: SIPI_PYTHON -m sipi).
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const python = process.env.SIPI_PYTHON || 'python';
const cliCommand = (process.env.SIPI_CLI || `${python} -m sipi`).split(' ').filter(Boolean);
const profile = await mkdtemp(join(tmpdir(), 'sipi-plane-pair-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-plane-pair-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 600000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 600000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(200); }
  throw new Error('Timed out: ' + label);
}
function run(command, args) {
  const r = spawnSync(command[0], [...command.slice(1), ...args], {encoding: 'utf8', cwd: root});
  assert.equal(r.status, 0, `${command.join(' ')} ${args.join(' ')}\n${r.stdout}\n${r.stderr}`);
  return r.stdout;
}
// The native adapter's Touchstone text of a saved document, compared number by number
// with the browser's file (the same tolerance as compare_receipts.py). When the frequency
// grids differ, it first writes a diagnosis (not part of the comparison): both grids, the
// first index that differs, where each point came from (the document's list, a band end,
// or added by the engine: with no load port every added point is a resonance seed) and both
// runs' refinement summaries, mesh and mode counts.
const NATIVE = String.raw`
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(sys.argv[1]) / 'workbench' / 'desktop'))
from engine import execute
from sipi.touchstone import loads_touchstone
text = Path(sys.argv[2]).read_text(encoding='utf-8')
browser = Path(sys.argv[3]).read_text(encoding='utf-8')
browser_result = json.loads(Path(sys.argv[4]).read_text(encoding='utf-8'))['execution']['result']
browser_planes = json.loads(Path(sys.argv[5]).read_text(encoding='utf-8'))
reply = execute(dict(action='pdn-run', text=text))
plane, native_result = reply['plane'], reply['receipt']['execution']['result']
names = plane['port_names']
a = loads_touchstone(plane['touchstone'], ports=len(names), port_names=names)
b = loads_touchstone(browser, ports=len(names), port_names=names)

def diagnose():
    doc = json.loads(text)
    base = np.asarray(doc['frequency_hz'], dtype=float)
    band = [] if not doc.get('target') or not doc['target'].get('frequency_hz') else doc['target']['frequency_hz']
    loads = any(p['role'] == 'load' for p in doc['ports'])
    def origin(f):
        if np.any(base == f): return 'base'
        if f in band: return 'band end'
        return 'added' if loads else 'resonance seed'
    first = next((k for k in range(min(len(a.frequency), len(b.frequency)))
                  if abs(a.frequency[k] - b.frequency[k]) > 1e-9 * a.frequency[k]), None)
    summary = lambda r: dict(refinement=r.get('refinement'), modes=(r.get('modes') or {}).get('count'),
                             mesh_nodes=(r.get('mesh') or {}).get('nodes'))
    print('GRID DIAGNOSIS ' + json.dumps(dict(
        first_differing_index=first, native_count=len(a.frequency), browser_count=len(b.frequency),
        # Every point that is not in the document's list, or that differs (the base list is the same file).
        points=[dict(index=k, native_hz=float(f), native_origin=origin(f),
                     browser_hz=float(b.frequency[k]) if k < len(b.frequency) else None,
                     browser_origin=origin(b.frequency[k]) if k < len(b.frequency) else None,
                     relative=float(abs(f - b.frequency[k]) / f) if k < len(b.frequency) else None)
                for k, f in enumerate(a.frequency)
                if origin(f) != 'base' or k >= len(b.frequency) or origin(b.frequency[k]) != 'base'
                or abs(f - b.frequency[k]) > 1e-9 * f],
        native=summary(native_result), browser=summary(browser_result))), flush=True)

# Platform diagnosis (always written, not part of the check): the mesh and modes each side's
# run used (adapter action pdn-plane-diagnostics) and S at the document's own frequencies.
native_planes = execute(dict(action='pdn-plane-diagnostics', text=text))
base_f = np.asarray(json.loads(text)['frequency_hz'], dtype=float)
ia = np.flatnonzero(np.isin(a.frequency, base_f)); ib = np.flatnonzero(np.isin(b.frequency, base_f))
base_ds = float(np.max(np.abs(a.s[ia] - b.s[ib]))) if len(ia) == len(ib) == len(base_f) else None
base_rel = float(np.max(np.abs(a.s[ia] - b.s[ib]) / np.maximum(np.abs(a.s[ia]), 1e-300))) if base_ds is not None else None
la, lb = (np.asarray((p['modes'] or {}).get('eigenvalues', [])) for p in (native_planes, browser_planes))
mesh_a, mesh_b = native_planes['mesh'], browser_planes['mesh']
print('PLATFORM DIAGNOSIS ' + json.dumps(dict(
    same_mesh=None if not (mesh_a and mesh_b) else (mesh_a['nodes_sha256'] == mesh_b['nodes_sha256'] and mesh_a['triangles_sha256'] == mesh_b['triangles_sha256']),
    native_mesh=mesh_a, browser_mesh=mesh_b,
    eigenvalue_max_relative=float(np.max(np.abs(la - lb) / la)) if len(la) and len(la) == len(lb) else None,
    native_eigenvalues=la.tolist(), browser_eigenvalues=lb.tolist(),
    base_points=len(base_f), base_max_abs_dS=base_ds, base_max_relative_dS=base_rel)), flush=True)

same_grid = len(a.frequency) == len(b.frequency) and np.all(np.abs(a.frequency - b.frequency) <= 1e-9 * a.frequency)
if not same_grid:
    diagnose()
assert len(a.frequency) == len(b.frequency) and np.array_equal(a.z_ref, b.z_ref), f'frequency count or references differ: {len(a.frequency)} vs {len(b.frequency)}'
assert np.all(np.abs(a.frequency - b.frequency) <= 1e-9 * a.frequency), f'frequencies differ by {np.max(np.abs(a.frequency - b.frequency) / a.frequency):.3g} relative'
d = np.abs(a.s - b.s)
assert np.all(d <= np.maximum(1e-12, 1e-9 * np.abs(a.s))), 'S differs beyond 1e-9 relative or 1e-12 absolute'
print(f"{len(names)} ports, {len(a.frequency)} frequencies, largest |dS| {d.max():.3g}, identical text: {plane['touchstone'] == browser}")
`;
try {
  const server = spawn(python, ['-u', staticServer, '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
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
  const check = (selector, value) => cdp.callFunction(function (selector, value) { const e = document.querySelector(selector); e.checked = value; e.dispatchEvent(new Event('change', {bubbles: true})); return true; }, selector, value);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => q('#pi-status', el => el.textContent);
  const settled = () => until(async () => !/…$/.test(await status()) && await q('#pi-run', el => !el.disabled), 'power calculation settled');
  await cdp.call('Page.navigate', {url: origin + 'sipi.html#/power'});
  await until(() => cdp.callFunction(function () { return Boolean(document.getElementById('pi-run')) && document.querySelector('section[data-route="power"]')?.hidden === false; }), 'power module ready', 120000);
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  const download = k => cdp.callFunction(async function (k) { const d = window.downloads.at(k); return {name: d.name, text: await (await fetch(d.href)).text()}; }, k);
  const setFile = async (name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root: doc} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: doc.nodeId, selector: '#pi-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.getElementById('pi-file').dispatchEvent(new Event('change')) || true`);
  };

  // 1. The bare planes of the example: every port open, no target, the plane network in the
  //    result, a short logarithmic grid (the default modal method).
  assert.equal(await q('#pi-plane', el => el.hidden), true);
  const roles = await cdp.evaluate(`document.querySelectorAll('#pi-port-rows .pi-role').length`);
  assert.equal(roles, 3);
  for (let k = 1; k <= roles; k++) await set(`#pi-port-rows tr:nth-child(${k}) .pi-role`, 'open', 'change');
  await set('#pi-target', 'none', 'change');
  await check('#pi-plane-network', true);
  await set('#pi-points', '25');
  await click('#pi-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'document saved');
  const saved = await download(-1);
  const doc = JSON.parse(saved.text);
  assert.deepEqual(doc.ports.map(p => [p.name, p.role, p.model]), [['ic', 'open', null], ['c1', 'open', null], ['vrm', 'open', null]]);
  assert.equal(doc.target, null);
  assert.equal(doc.refinement.minima, false);
  assert.deepEqual(doc.output, {plane_network: true, violation_details: true});
  const savedPath = join(files, 'sipi-pdn.json'); await writeFile(savedPath, saved.text);

  // 2. Calculate in the browser engine: the bare planes' |Z| and their Touchstone file.
  await click('#pi-run');
  await settled();
  assert.equal(await status(), 'Calculated.');
  assert.equal(await q('#pi-plane', el => el.hidden), false);
  assert.match(await q('#pi-plane-summary', el => el.textContent), /^3 ports · \d+ frequencies · reference 50 Ω · sipi-plane-pair\.s3p$/);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#pi-plane-plot polyline').length`), 3);
  assert.equal(await q('#pi-touchstone', el => el.disabled), false);
  await click('#pi-touchstone');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'Touchstone saved');
  const touchstone = await download(-1);
  assert.equal(touchstone.name, 'sipi-plane-pair.s3p');
  assert.match(touchstone.text, /^\[Version\] 2\.0\n# Hz S RI R 50\n\[Number of Ports\] 3\n/);
  assert.equal(await status(), 'Saved sipi-plane-pair.s3p.');

  // 3. The browser's file against the native adapter of the same document, and the exported
  //    receipt against `sipi run` of the saved file on this computer.
  // The exported receipt first: the diagnosis of differing grids reads its refinement summary.
  await click('#pi-export');
  await until(() => cdp.evaluate('window.downloads.length === 3'), 'result exported');
  const receipt = await download(-1);
  const browserPath = join(files, 'browser.json'), cliPath = join(files, 'cli.json');
  await writeFile(browserPath, receipt.text);
  const browserTouchstone = join(files, 'browser.s3p'); await writeFile(browserTouchstone, touchstone.text);
  // The browser engine's mesh and modes of the same document (diagnostic, not part of the check).
  const planes = await cdp.callFunction(async function (text) {
    const {BrowserTransport} = await import('./browser-transport.js');
    const t = new BrowserTransport();
    try { return await t.run({action: 'pdn-plane-diagnostics', text}); } finally { await t.close(); }
  }, saved.text);
  const browserPlanes = join(files, 'browser-planes.json'); await writeFile(browserPlanes, JSON.stringify(planes));
  const compared = spawnSync(python, ['-c', NATIVE, root, savedPath, browserTouchstone, browserPath, browserPlanes], {encoding: 'utf8', cwd: root});
  if (compared.status !== 0) {
    // The diagnosis and the failed check last, inside the report's output tail.
    console.error(compared.stdout.trim()); console.error(compared.stderr.trim().split('\n').slice(-3).join('\n'));
    throw new Error('browser (WebAssembly) vs native Touchstone: not within 1e-9 relative or 1e-12 absolute (diagnosis above)');
  }
  console.log('browser (WebAssembly) vs native Touchstone:', compared.stdout.trim().split('\n').join('\n  '));
  run(cliCommand, ['run', savedPath, '--output', cliPath]);
  console.log('browser (WebAssembly) vs native sipi run:', run([python], [join(root, 'workbench/packaging/compare_receipts.py'), browserPath, cliPath]).trim());

  // 4. Reopen the receipt (checked, not run): the same Touchstone file; an edit marks it out of date.
  await setFile('sipi-pdn-result.json', receipt.text);
  await until(async () => /^Opened sipi-pdn-result\.json: a result checked against its own input, not run again\.$/.test(await status()), 'receipt reopened');
  assert.equal(await q('#pi-plane', el => el.hidden), false);
  await click('#pi-touchstone');
  await until(() => cdp.evaluate('window.downloads.length === 4'), 'Touchstone saved again');
  assert.equal((await download(-1)).text, touchstone.text, 'a reopened receipt gives the same Touchstone file');
  await set('#pi-separation', '200');
  assert.equal(await q('#pi-touchstone', el => el.disabled), true, 'an out-of-date result cannot be saved as Touchstone');
  // A reopened document has no result, so no plane network.
  await setFile('sipi-pdn.json', saved.text);
  await until(async () => /^Opened sipi-pdn\.json\. Calculate to run it\.$/.test(await status()), 'document reopened');
  assert.equal(await q('#pi-plane', el => el.hidden), true);

  // 5. Korean.
  await setFile('sipi-pdn-result.json', receipt.text);
  await until(async () => /^Opened sipi-pdn-result\.json: a result checked/.test(await status()), 'receipt reopened again');
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await q('#pi-plane-heading', el => el.textContent), '맨 평면 네트워크');
  assert.equal(await q('#pi-touchstone', el => el.textContent), 'Touchstone 내려받기');
  assert.match(await q('#pi-plane-summary', el => el.textContent), /^포트 3개 · 주파수 \d+개 · 기준 50 Ω · sipi-plane-pair\.s3p$/);

  assert.deepEqual(errors, [], 'no page errors');
  assert.deepEqual(remote, [], 'no remote requests');
  console.log('plane-pair-browser: ok');
} finally {
  for (const p of owned.reverse()) { try { p.kill(); } catch { /* gone */ } }
  await pause(300);
  await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
