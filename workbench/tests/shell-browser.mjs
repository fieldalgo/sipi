// Real-browser check of the application shell (sipi.html) on a staged browser workspace.
//   node workbench/tests/shell-browser.mjs STAGED_DIR
// Covers routing and module tabs, placeholders, the impedance module mounted from
// pair-preview.html, loading/calculating status, the engine identity next to results,
// out-of-date marking after an edit, the constrained-device hand-off and phone layout.
import {spawn, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const manifest = JSON.parse(await readFile(join(staged, 'runtime-manifest.json'), 'utf8'));
const manifestHash = createHash('sha256').update(await readFile(join(staged, 'runtime-manifest.json'))).digest('hex');
const profile = await mkdtemp(join(tmpdir(), 'sipi-shell-'));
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
  ws.addEventListener('message', event => {
    const data = JSON.parse(event.data);
    if (data.id && pending.has(data.id)) { const p = pending.get(data.id); pending.delete(data.id); data.error ? p.reject(new Error(JSON.stringify(data.error))) : p.resolve(data.result); }
    else if (data.method === 'Runtime.exceptionThrown') errors.push(data.params.exceptionDetails);
    else if (data.method === 'Network.requestWillBeSent' && !data.params.request.url.startsWith('http://127.0.0.1:') && /^https?:/.test(data.params.request.url)) remote.push(data.params.request.url);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => { const n = ++id; pending.set(n, {resolve, reject}); ws.send(JSON.stringify({id: n, method, params})); });
  return {call, async evaluate(expression) {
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
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  let loads = 0;
  const open = async hash => {
    // A fresh query forces a new document; a hash-only change would keep the old page.
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads) + hash});
    await until(() => cdp.evaluate(`document.readyState === "complete" && location.search === '?load=${loads}' && !!document.getElementById("inputs")`), 'impedance module mounted');
    // Capture downloads and the status bar text over time.
    await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); };
      window.statusLog = []; new MutationObserver(() => window.statusLog.push(document.getElementById('job-status').textContent)).observe(document.getElementById('job-status'), {childList: true, characterData: true, subtree: true}); return true; })()`);
  };
  const visibleRoute = () => cdp.evaluate(`[...document.querySelectorAll('#routes > section')].filter(s => !s.hidden).map(s => s.dataset.route).join()`);
  const current = () => cdp.evaluate(`document.querySelector('.module-tabs a[aria-current=page]')?.dataset.route`);

  // 1. Routing: default route, tabs, history, unknown routes.
  await open('');
  assert.equal(await visibleRoute(), 'impedance'); assert.equal(await current(), 'impedance');
  assert.match(await cdp.evaluate(`document.getElementById('engine-chip').textContent`), /loads with the first calculation/);
  for (const route of ['channel', 'eye', 'power']) {
    await cdp.evaluate(`document.querySelector('.module-tabs a[data-route=${route}]').click()`);
    await until(async () => await visibleRoute() === route, 'route ' + route, 5000);
    assert.equal(await current(), route);
    // Modules 2 and 3 are working screens; module 4 is still a placeholder.
    assert.match(await cdp.evaluate(`document.querySelector('section[data-route=${route}]').textContent`), {channel: /Networks and S-parameters/, eye: /NRZ and PAM4 eye analysis/, power: /Not available yet/}[route]);
  }
  await cdp.evaluate('history.back()');
  await until(async () => await visibleRoute() === 'eye', 'history back', 5000);
  await cdp.evaluate(`location.hash = '#/unknown'`);
  await until(async () => await visibleRoute() === 'impedance', 'unknown route falls back', 5000);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('main').length`), 1, 'one main landmark');

  // 2. Calculate: loading stages in the status bar, then the engine identity.
  await cdp.evaluate(`document.getElementById('calculate').click()`);
  await until(() => cdp.evaluate(`!document.getElementById('result').hidden`), 'first result');
  const statusLog = await cdp.evaluate('window.statusLog');
  assert.ok(statusLog.some(s => /Loading the calculation engine: verifying files [\d.]+ \/ [\d.]+ MB/.test(s)), 'verify progress shown: ' + statusLog.slice(0, 5));
  assert.ok(statusLog.some(s => /loading the SIPI engine/.test(s)), 'engine stage shown');
  assert.match(statusLog.at(-1), /Last calculation finished in [\d.]+ s/);
  const chip = await cdp.evaluate(`document.getElementById('engine-chip').textContent`);
  assert.ok(chip.includes(`engine ${String(manifest.engine_commit).slice(0, 7)}`) && chip.includes('in this browser'), chip);
  await cdp.evaluate(`document.getElementById('engine-chip').click()`);
  const details = await cdp.evaluate(`document.getElementById('engine-details').textContent`);
  assert.ok(details.includes(manifestHash), 'manifest hash next to results');
  assert.match(await cdp.evaluate(`document.getElementById('engine-summary').textContent`), /^Results from SIPI /);

  // 3. Editing marks the result out of date; it cannot be exported or kept; recalculation clears it.
  const resultText = await cdp.evaluate(`document.getElementById('z-diff').textContent`);
  await cdp.evaluate(`(() => { const w = document.getElementById('width'); w.value = '0.25'; w.dispatchEvent(new Event('input', {bubbles: true})); return true; })()`);
  const stale = await cdp.evaluate(`({hidden: document.getElementById('result').hidden, stale: document.getElementById('result').classList.contains('stale'),
    note: !document.querySelector('#result > .stale-note').hidden, exportDisabled: document.getElementById('export').disabled,
    keepDisabled: document.getElementById('keep-a').disabled, value: document.getElementById('z-diff').textContent})`);
  assert.deepEqual(stale, {hidden: false, stale: true, note: true, exportDisabled: true, keepDisabled: true, value: resultText});
  await cdp.evaluate(`document.getElementById('export').click()`);
  assert.equal((await cdp.evaluate('window.downloads')).length, 0, 'an out-of-date result is not exported');
  await cdp.evaluate(`document.getElementById('calculate').click()`);
  await until(() => cdp.evaluate(`!document.getElementById('result').classList.contains('stale') && !document.getElementById('export').disabled`), 'fresh result');
  assert.equal(await cdp.evaluate(`document.querySelector('#result > .stale-note').hidden`), true);

  // 4. Desktop: a width search runs (no hand-off).
  await cdp.evaluate(`document.getElementById('design').click()`);
  // The real engine takes about 210 s for this search (207–215 s measured, 4 CPUs); allow 900 s.
  await until(() => cdp.evaluate(`/Width found/.test(document.getElementById('design-status').textContent)`), 'desktop width search', 900000);
  assert.equal(await cdp.evaluate(`document.getElementById('handoff').hidden`), true);

  // 5. Phone: the width search is refused before the engine and can be saved for a computer.
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await cdp.call('Emulation.setTouchEmulationEnabled', {enabled: true, maxTouchPoints: 5});
  await open('#/impedance');
  assert.equal(await cdp.evaluate('navigator.maxTouchPoints > 0 && innerWidth <= 820'), true);
  await cdp.evaluate(`document.getElementById('design').click()`);
  await until(() => cdp.evaluate(`!document.getElementById('handoff').hidden`), 'hand-off shown', 10000);
  assert.match(await cdp.evaluate(`document.getElementById('design-status').textContent`), /limited to a computer/);
  assert.ok(!(await cdp.evaluate('window.statusLog')).some(s => /Calculating|Loading/.test(s)), 'the search did not reach the engine');
  await cdp.evaluate(`document.getElementById('handoff-save').click()`);
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'hand-off download');
  const download = await cdp.evaluate(`(async () => { const d = window.downloads[0]; return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);
  assert.equal(download.name, 'sipi-width-search.json');
  const saved = JSON.parse(download.text);
  assert.ok(typeof saved.schema === 'string', 'a saved document');
  assert.match(await cdp.evaluate(`document.getElementById('handoff-status').textContent`), /Saved sipi-width-search\.json/);
  // A light calculation still runs on the phone.
  await cdp.evaluate(`document.getElementById('calculate').click()`);
  await until(() => cdp.evaluate(`!document.getElementById('result').hidden`), 'phone calculation');
  const overflow = await cdp.evaluate('document.scrollingElement.scrollWidth - innerWidth');
  assert.ok(overflow <= 0, 'no horizontal page overflow at 390 px: ' + overflow);

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, manifest_sha256: manifestHash, schema: saved.schema, checks: 5}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true});
}
