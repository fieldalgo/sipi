// Real-browser check of the measured calculation cost on a staged browser workspace.
//   node workbench/tests/cost-browser.mjs STAGED_DIR
// Covers: the expected browser time shown while calculating; a heavy catalog template on
// a phone saved for a computer with its expected time; the refined-check advice under a
// failed width search in the guided form and the catalog, in English and Korean; 390 px.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';

// The refined-check advice expected for a failed width search, derived here from the
// engine's own history (as the page shows it) and not from the page's code: the refined
// row, the search row at the same width (or the nearest), shift = refined − search,
// residual = |search − target|. The page's requests name no search_tolerance, so the
// adapter stops the search at half the tolerance and twice the shift guarantees the check.
function expectedAdvice(history, target) {
  const refined = [...history].reverse().find(r => r.stage === 'refinement');
  assert.ok(refined, 'the history has a refinement row');
  const search = history.filter(r => r.stage === 'search')
    .reduce((best, r) => Math.abs(r.parameter - refined.parameter) < Math.abs(best.parameter - refined.parameter) ? r : best);
  const shift = refined.impedance - search.impedance, residual = Math.abs(search.impedance - target), needed = 2 * Math.abs(shift);
  return {shift, residual, needed, text: `Refinement shift ${shift.toFixed(3)} Ω at ${(refined.parameter * 1e3).toPrecision(4)} mm (refined minus search mesh); `
    + `search residual ${residual.toFixed(3)} Ω. The search stops at half the tolerance, so a tolerance of at least 2 × shift ≈ ${needed.toFixed(2)} Ω `
    + 'guarantees the refined check at this shift. The shift can differ at another width. The tolerance setting is not changed here.'};
}
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-cost-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-cost-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
async function until(fn, label, timeout = 600000) {
  if (process.env.SIPI_TEST_TRACE) console.error("waiting: " + label);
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
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--lang=en-US', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const cdp = await connect(target.webSocketDebuggerUrl);
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  const q = (selector, read = el => el) => cdp.callFunction(`function (selector) { return (${read})(document.querySelector(selector)); }`, selector);
  const set = (selector, value, event = 'input') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  let loads = 0;
  const open = async () => {
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads)});
    await until(() => cdp.callFunction(function (loads) { return location.search === '?load=' + loads && document.getElementById('project-bar')?.hidden === false && Boolean(document.getElementById('tolerance')); }, loads), 'workspace ready', 120000);
    await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
    // Every job-status text, to see the expected time while a calculation runs.
    await cdp.evaluate(`(() => { window.statusLog = []; const s = document.getElementById('job-status'); new MutationObserver(() => window.statusLog.push(s.textContent)).observe(s, {childList: true, characterData: true, subtree: true}); return true; })()`);
  };
  const catalog = async () => {
    await click('#design-new-catalog');
    await until(() => cdp.evaluate(`document.getElementById('cat-form')?.hidden === false && document.getElementById('cat-calculate')?.disabled === false`), 'catalog design', 180000);
  };
  const catStatus = () => q('#cat-status', el => el.textContent);
  const idle = () => until(() => cdp.evaluate(`document.body.dataset.phase === 'idle'`), 'idle');

  // 1. Desktop: the guided form's width search misses its refined check (tolerance 0.01 Ω).
  //    The engine message stays as written; the advice reads the shift from its history.
  await open();
  await set('#tolerance', '0.01');
  await click('#design');
  await until(() => q('#failure-advice', el => !el.hidden), 'guided advice', 600000);
  const guided = await q('#failure-advice', el => el.textContent);
  // The numbers come from the same reply: the history the page lists under the failure.
  const guidedExpected = expectedAdvice(JSON.parse(await q('#failure-data', el => el.textContent)), Number(await q('#target', el => el.value)));
  assert.equal(guided, guidedExpected.text);
  // The harness engine fakes one history (search 100.03 Ω, refined 100.24 Ω at 0.267 mm).
  const harness = /engine harness/.test(await q('#engine-chip', el => el.textContent));
  if (harness) { assert.ok(Math.abs(guidedExpected.shift - 0.21) < 1e-9 && Math.abs(guidedExpected.residual - 0.03) < 1e-9, 'harness history'); assert.match(guided, /≈ 0\.42 Ω/); }
  assert.match(await q('#design-status', el => el.textContent), /refined mesh misses target/);
  assert.equal(await q('#tolerance', el => el.value), '0.01', 'the tolerance setting is not changed');
  await idle();

  // 2. A catalog calculation shows its expected browser time while it runs.
  await catalog();
  assert.equal(await q('#cat-template', el => el.value), 'coupled_microstrip');
  await cdp.evaluate('window.statusLog.length = 0');
  await click('#cat-calculate');
  await until(async () => /Impedance calculated/.test(await catStatus()) || /error/.test(await q('#cat-status', el => el.className)), 'catalog calculation');
  const during = await cdp.evaluate('window.statusLog.filter(t => /^(Calculating|Loading)/.test(t))');
  assert.ok(during.some(t => /· expected about [\d.]+ s, up to [\d.]+ s$/.test(t)), during.join(' | '));

  // 3. The catalog search misses its refined check: the summary keeps the engine message.
  await set('#cat-target', '100'); await set('#cat-lower', '0.1'); await set('#cat-upper', '0.6'); await set('#cat-tolerance', '0.01');
  await click('#cat-search-run');
  await until(() => q('#cat-search-advice', el => !el.hidden), 'catalog advice', 600000);
  assert.match(await q('#cat-search-summary', el => el.textContent), /^Not found: refined mesh misses target/);
  const catalogExpected = expectedAdvice(JSON.parse(await q('#cat-search-history', el => el.textContent)), 100);
  assert.equal(await q('#cat-search-advice', el => el.textContent), catalogExpected.text);
  if (harness) assert.ok(Math.abs(catalogExpected.shift - 0.21) < 1e-9, 'harness history');

  // 4. Korean: the advice and the engine message (as written, with a note) read in Korean.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await cdp.evaluate('document.documentElement.lang'), 'ko');
  const korean = await q('#cat-search-advice', el => el.textContent);
  assert.match(korean, /세분/, korean);
  // The same numbers, in the Korean sentence of the same rule.
  assert.ok(korean.includes(`${catalogExpected.shift.toFixed(3)} Ω`) && korean.includes(`${catalogExpected.residual.toFixed(3)} Ω`) && korean.includes(`${catalogExpected.needed.toFixed(2)} Ω`), korean);
  assert.match(korean, /허용오차의 절반/, korean);
  assert.doesNotMatch(korean, /Refinement shift/, korean);
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  await idle();

  // 5. A phone at 390 px: a heavy catalog template is saved for a computer, with its
  //    expected browser time; nothing is calculated.
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await cdp.call('Emulation.setTouchEmulationEnabled', {enabled: true, maxTouchPoints: 5});
  await open();
  await catalog();
  await set('#cat-template', 'asymmetric_coupled_coated_grounded_coplanar', 'change');
  await until(() => q('#cat-calculate', el => !el.disabled), 'heavy template ready');
  await click('#cat-calculate');
  await until(() => q('#handoff', el => !el.hidden), 'hand-off shown', 120000);
  const expected = await q('#handoff-expected', el => el.hidden ? null : el.textContent);
  assert.match(expected ?? '', /^Expected in this browser: about \d+ s, up to \d+ s\.$/, expected);
  assert.equal(await cdp.evaluate('window.statusLog.some(t => /^Calculating/.test(t))'), false, 'nothing ran');
  await click('#handoff-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'hand-off saved', 120000);
  const saved = await cdp.evaluate(`(async () => { const d = window.downloads[0]; return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);
  assert.equal(saved.name, 'sipi-design.json');
  const doc = JSON.parse(saved.text);
  assert.match(doc.schema, /^sipi\.template-section\//);
  assert.equal(doc.template, 'asymmetric_coupled_coated_grounded_coplanar');
  assert.equal(await cdp.evaluate('document.documentElement.scrollWidth <= innerWidth'), true, 'no horizontal scroll at 390 px');
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  const expectedKo = await q('#handoff-expected', el => el.textContent);
  assert.match(expectedKo, /^이 브라우저에서 예상: 약 \d+초, 최대 \d+초\.$/, expectedKo);
  assert.equal(await cdp.evaluate('document.documentElement.scrollWidth <= innerWidth'), true, 'no horizontal scroll at 390 px in Korean');

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, guided_advice: guided, handoff_expected: expected, handoff: doc.schema, checks: 5}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
