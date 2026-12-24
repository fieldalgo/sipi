import {timedWait} from './waits.mjs';
// Real-browser check of the measured calculation cost on a staged browser workspace.
//   node workbench/tests/cost-browser.mjs STAGED_DIR
// Covers: the expected browser time shown while calculating; a heavy catalog template on
// a phone saved for a computer with its expected time; the refined-check advice under a
// failed width search on a fixed mesh in the guided form, in English and Korean; the
// summary of a search on the automatic mesh in the guided form and the catalog, which
// corrects a missed refined check on the refined mesh (English and Korean); the
// fifteen-minute limit note in the status line while a search runs (English and Korean, then
// stopped); 390 px.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';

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
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 600000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 600000) {
  if (process.env.SIPI_TEST_TRACE) console.error("waiting: " + label);
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(200); }
  throw new Error('Timed out: ' + label);
}
try {
  const server = spawn(process.env.SIPI_PYTHON || 'python', ['-u', staticServer, '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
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
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  let loads = 0;
  const open = async () => {
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads)});
    // A reload with a stored design shows it only after the engine has loaded, so on a timeout the
    // page state (address, loading stage, phase) says where it stopped (a record only).
    try { await until(() => cdp.callFunction(function (loads) { return location.search === '?load=' + loads && document.getElementById('project-bar')?.hidden === false && Boolean(document.getElementById('tolerance')); }, loads), 'workspace ready', 120000); }
    catch (error) { error.message += '; page: ' + JSON.stringify(await cdp.evaluate(`({address: location.href, document: document.readyState, projectBarHidden: document.getElementById('project-bar')?.hidden, tolerance: Boolean(document.getElementById('tolerance')), job: document.getElementById('job-status')?.textContent, phase: document.body?.dataset.phase, storage: document.getElementById('storage-note')?.textContent})`).catch(failure => String(failure))); throw error; }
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

  // 1. Desktop: the guided form's width search on the automatic mesh (tolerance 0.01 Ω, a
  //    new workspace): a missed refined check is corrected on the refined mesh, so the search
  //    ends with a width whose refined impedance meets 0.01 Ω (measured natively: one refined
  //    step). The summary names the basis the history shows (a 'root' row: corrected).
  await open();
  await set('#tolerance', '0.01');
  await click('#design');
  await until(async () => !(await q('#width-result', el => el.hidden)) || !(await q('#failure-advice', el => el.hidden)) || !(await q('#failure', el => el.hidden)), 'automatic-mesh search', 600000);
  assert.equal(await q('#failure', el => el.hidden), true, 'the automatic-mesh search completes: ' + await q('#design-status', el => el.textContent) + ' ' + await q('#failure-data', el => el.textContent));
  const guidedDesign = JSON.parse(await q('#details', el => el.textContent)).design;
  const corrected = guidedDesign.history.some(r => r.stage === 'root');
  const accepted = [...guidedDesign.history].reverse().find(r => r.stage === (corrected ? 'root' : 'refinement'));
  assert.ok(Math.abs(accepted.impedance - guidedDesign.target) <= 0.01, JSON.stringify(guidedDesign.history.slice(-3)));
  assert.equal(guidedDesign.basis, corrected ? 'refined' : 'search');
  const guidedSummary = await q('#refinement', el => el.textContent);
  assert.match(guidedSummary, corrected ? /^Selected width \S+ mm\. Refined \S+ Ω, corrected on the refined mesh; search mesh \S+ Ω for reference\. The refined result meets the requested target tolerance\.$/ : /Both meet the requested target tolerance\.$/, guidedSummary);
  await idle();

  // 1b. The same design saved and opened again carries its mesh, and a fixed mesh keeps the
  //     plain check (no refined-mesh correction): the search at 0.01 Ω misses its refined
  //     check. The engine message stays as written; the advice reads the shift from its
  //     history. (The workspace keeps the design across the reload.)
  await open();
  await click('#save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'design saved', 120000);
  const sectionPath = join(files, 'pair-design.json');
  await writeFile(sectionPath, await cdp.evaluate(`(async () => await (await fetch(window.downloads[0].href)).text())()`), 'utf8');
  const fileInput = await cdp.call('Runtime.evaluate', {expression: 'document.querySelector("#file")'});
  await cdp.call('DOM.setFileInputFiles', {objectId: fileInput.result.objectId, files: [sectionPath]});
  await until(async () => /Design opened/.test(await cdp.evaluate('document.body.textContent')), 'design opened', 120000);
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
  // In Korean: the same numbers, in the Korean sentence of the same rule.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  const guidedKo = await q('#failure-advice', el => el.textContent);
  assert.ok(guidedKo.includes(`${guidedExpected.shift.toFixed(3)} Ω`) && guidedKo.includes(`${guidedExpected.needed.toFixed(2)} Ω`), guidedKo);
  assert.match(guidedKo, /허용오차의 절반/, guidedKo);
  assert.doesNotMatch(guidedKo, /Refinement shift/, guidedKo);
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);

  // 2. A catalog calculation shows its expected browser time while it runs.
  await catalog();
  assert.equal(await q('#cat-template', el => el.value), 'coupled_microstrip');
  await cdp.evaluate('window.statusLog.length = 0');
  await click('#cat-calculate');
  await until(async () => /Impedance calculated/.test(await catStatus()) || /error/.test(await q('#cat-status', el => el.className)), 'catalog calculation');
  const during = await cdp.evaluate('window.statusLog.filter(t => /^(Calculating|Loading)/.test(t))');
  assert.ok(during.some(t => /· expected about [\d.]+ s, up to [\d.]+ s$/.test(t)), during.join(' | '));

  // 3. The catalog search at 0.01 Ω on the automatic mesh: a missed refined check is
  //    corrected on the refined mesh (measured natively: one refined step). A search has
  //    fifteen minutes and its row's upper time stays below, so the status line has no
  //    limit note while it runs.
  await set('#cat-target', '100'); await set('#cat-lower', '0.1'); await set('#cat-upper', '0.6'); await set('#cat-tolerance', '0.01');
  await cdp.evaluate('window.statusLog.length = 0');
  await click('#cat-search-run');
  await until(async () => !(await q('#cat-search-result', el => el.hidden)) && /Ω/.test(await q('#cat-search-summary', el => el.textContent)), 'catalog search', 600000);
  const searching = await cdp.evaluate('window.statusLog.filter(t => /^Calculating/.test(t))');
  assert.ok(searching.some(t => /· expected about [\d.]+ s, up to [\d.]+ s$/.test(t)) && !searching.some(t => /limit/.test(t)), searching.join(' | '));
  const catalogSummary = await q('#cat-search-summary', el => el.textContent);
  assert.doesNotMatch(catalogSummary, /^Not found/, catalogSummary);
  assert.equal(await q('#cat-search-advice', el => el.hidden), true, 'no advice after a search that completes');
  const catalogHistory = JSON.parse(await q('#cat-search-history', el => el.textContent));
  const catalogCorrected = catalogHistory.some(r => r.stage === 'root');
  const catalogAccepted = [...catalogHistory].reverse().find(r => r.stage === (catalogCorrected ? 'root' : 'refinement'));
  assert.ok(Math.abs(catalogAccepted.impedance - 100) <= 0.01, JSON.stringify(catalogHistory.slice(-3)));
  assert.match(catalogSummary, catalogCorrected
    ? /: refined \S+ Ω \(target 100 Ω\), corrected on the refined mesh; search mesh \S+ Ω for reference\. The refined result meets the requested tolerance\.$/
    : /Both meet the requested tolerance\.$/, catalogSummary);

  // 4. Korean: the catalog summary reads in Korean with the same numbers.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await cdp.evaluate('document.documentElement.lang'), 'ko');
  const korean = await q('#cat-search-summary', el => el.textContent);
  for (const number of catalogSummary.match(/\d+\.\d{4}/g)) assert.ok(korean.includes(number), korean);
  assert.match(korean, catalogCorrected ? /세밀한 메시에서 보정한 값 .* 참고값입니다/ : /둘 다 요청한 허용 오차를 만족합니다/, korean);
  assert.doesNotMatch(korean, /corrected on the refined mesh|Both meet/, korean);
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  await idle();

  // 5. The limit note while a calculation runs, in English and Korean: the catalog search of the
  //    template that may search twice (no explicit mesh) shows the fifteen-minute note and the
  //    retry note whatever its row's times, so the check does not depend on the search rows
  //    being re-measured. The browser keeps the 300,000-point limit for interactive jobs, so
  //    this search can run twice here (the desktop application searches once, without it). The search is then stopped by leaving the page (the shell closes
  //    its session on pagehide, which ends the Worker), so the check stays short.
  await set('#cat-template', 'coupled_coated_unbacked_coplanar', 'change');
  await until(() => q('#cat-search-run', el => !el.disabled), 'retry template ready');
  await cdp.evaluate('window.statusLog.length = 0');
  await click('#cat-search-run');
  const runningNote = /^Calculating… \d+ s · expected about \d+ s, up to \d+ s · may reach the fifteen-minute limit \(the search runs again if its first try stops at the mesh point limit\)$/;
  const runningEn = await until(async () => (await cdp.evaluate('window.statusLog')).find(t => runningNote.test(t)), 'limit note while searching', 120000);
  assert.equal(await cdp.evaluate(`document.body.dataset.phase`), 'calculating', 'the search is running');
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`);
  const runningKoNote = /^계산 중… \d+초 · 예상 약 \d+초, 최대 \d+초 · 15분 한도에 닿을 수 있음\(첫 찾기가 메시 점 한도에서 멈추면 한 번 더 찾음\)$/;
  // The status line re-renders every second; the Korean text must hold on a later tick too.
  const runningKo = await until(async () => { const t = await q('#job-status', el => el.textContent); return runningKoNote.test(t) && t; }, 'Korean limit note while searching', 30000);
  await pause(1500);
  assert.match(await q('#job-status', el => el.textContent), runningKoNote);
  assert.equal(await cdp.evaluate(`document.body.dataset.phase`), 'calculating', 'the search is still running');
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await cdp.evaluate('document.documentElement.lang'), 'en');

  // 6. A phone at 390 px: a heavy catalog template is saved for a computer, with its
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

  // 7. The search of the template that may search twice is saved for a computer with the
  //    fifteen-minute limit note and the retry note, in both languages.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  await set('#cat-template', 'coupled_coated_unbacked_coplanar', 'change');
  await until(() => q('#cat-search-run', el => !el.disabled), 'retry template ready');
  await cdp.evaluate('window.statusLog.length = 0');
  await click('#cat-search-run');
  const retryLimit = /^Expected in this browser: about \d+ s, up to \d+ s\. It may reach the fifteen-minute limit \(the search runs again if its first try stops at the mesh point limit\)\.$/;
  await until(async () => retryLimit.test(await q('#handoff-expected', el => el.hidden ? '' : el.textContent)), 'retry hand-off shown', 120000);
  // The page may make a light request before the search (0.0 s, no estimate); the search
  // itself, which would show its expected time, did not run.
  const stepLog = await cdp.evaluate('window.statusLog');
  assert.ok(!stepLog.some(t => /^Calculating.* · expected/.test(t)), 'the search did not run: ' + stepLog.join(' | '));
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  const retryKo = await q('#handoff-expected', el => el.textContent);
  assert.match(retryKo, /^이 브라우저에서 예상: 약 \d+초, 최대 \d+초\. 15분 계산 한도에 닿을 수 있습니다\(첫 찾기가 메시 점 한도에서 멈추면 한 번 더 찾음\)\.$/, retryKo);
  assert.equal(await cdp.evaluate('document.documentElement.scrollWidth <= innerWidth'), true, 'no horizontal scroll at 390 px with the limit note');

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, guided_advice: guided, guided_summary: guidedSummary, catalog_summary: catalogSummary, running_note: runningEn, running_note_ko: runningKo, handoff_expected: expected, retry_handoff: retryKo, handoff: doc.schema, checks: 8}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5}); await rm(files, {recursive: true, force: true});
}
