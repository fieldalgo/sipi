import {timedWait} from './waits.mjs';
// Real-browser check of group delay and measured-versus-model comparison in module 2.
//   node workbench/tests/network-comparison-browser.mjs STAGED_DIR
// Uses two synthetic Touchstone files (a delay line and a longer "coupon"); no field solve.
// Covers: engine group delay drawn for the chosen entries and undefined samples below a
// floor; a comparison built from the opened files with a limit, a group-delay quantity
// and a band; port-delay removal; out-of-date marking; export of the receipt; saving and
// reopening the comparison and its receipt; an engine refusal shown in its own words;
// the result panel in Korean; a result arriving after an input was typed during the run
// stays out of date; no remote request. Time budget: about 1 min.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-cmp-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-cmp-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 120000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 120000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
// A matched 2-port delay line: S21 = S12 = 0.9·exp(−jωτ), S11 = S22 = 0.05.
function delayLine(tau) {
  const lines = ['! synthetic delay line', '# GHz S RI R 50'];
  for (let k = 0; k < 21; k++) {
    const f = 0.1 + k * 0.095, w = 2 * Math.PI * f * 1e9, re = 0.9 * Math.cos(w * tau), im = -0.9 * Math.sin(w * tau);
    lines.push([f.toFixed(4), 0.05, 0, re, im, re, im, 0.05, 0].join(' '));
  }
  return lines.join('\n') + '\n';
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
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: pageEvents({errors, remote})});
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  await cdp.call('Page.navigate', {url: origin + 'sipi.html#/channel'});
  await until(() => cdp.evaluate(`document.getElementById('project-bar')?.hidden === false && !!document.getElementById('cmp-run')`), 'channel module', 60000);
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  const q = (selector, read) => cdp.query(selector, read);
  const set = (selector, value, event = 'change') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); if (e.type === 'checkbox') e.checked = value; else e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = id => q('#' + id, el => el.textContent);
  const settled = async (id, pattern, label) => {
    await until(async () => pattern.test(await status(id)) || await q('#' + id, el => el.classList.contains('error')), label);
    return status(id);
  };
  const setFile = async (input, name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: input});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.callFunction(function (selector) { return document.querySelector(selector).dispatchEvent(new Event('change')) || true; }, input);
  };
  const lastDownload = () => cdp.evaluate(`(async () => { const d = window.downloads.at(-1); return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);
  const selectByLabel = (selector, text) => cdp.callFunction(function (selector, text) { const s = document.querySelector(selector); const o = [...s.options].find(o => o.textContent.includes(text)); s.value = o.value; s.dispatchEvent(new Event('change', {bubbles: true})); return o.value; }, selector, text);

  // 1. Two Touchstone files: a 500 ps model line and a 520 ps coupon.
  await set('#ch-names', 'a, b', 'input');
  await setFile('#ch-ts-file', 'model.s2p', delayLine(500e-12));
  assert.match(await settled('ch-status', /Opened model\.s2p/, 'model'), /2 ports, 21 frequencies/);
  await set('#ch-names', 'P1, P2', 'input');
  await setFile('#ch-ts-file', 'coupon.s2p', delayLine(520e-12));
  await settled('ch-status', /Opened coupon\.s2p/, 'coupon');

  // 2. Group delay of the chosen entries, from the engine.
  await until(() => cdp.evaluate(`document.querySelectorAll('#ch-delay polyline').length === 2`), 'group delay plot');
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#ch-delay .plot-legend')].map(t => t.textContent).sort()`), ['τg S(P1, P1)', 'τg S(P2, P1)']);
  assert.match(await cdp.evaluate(`[...document.querySelectorAll('#ch-delay .plot-tick')].map(t => t.textContent).join(' ')`), /520/, 'S21 delay of 520 ps on the axis');
  await set('#ch-gd-floor', '0.5');
  await until(() => q('#ch-gd-status', el => !el.hidden), 'undefined samples reported');
  assert.match(await status('ch-gd-status'), /^Group delay is undefined at 21 samples/);
  await set('#ch-gd-floor', '0');
  await until(() => q('#ch-gd-status', el => el.hidden), 'floor reset');

  // 3. A comparison: coupon (measured) against the model, with a limit, a group delay and a band.
  await selectByLabel('#cmp-measured', 'coupon.s2p');
  await selectByLabel('#cmp-model', 'model.s2p');
  assert.equal(await q('#cmp-label', el => el.value), 'coupon.s2p', 'the file name is the default label');
  assert.deepEqual(await cdp.evaluate(`[...document.querySelectorAll('#cmp-pairs tr')].map(r => [r.querySelector('th').textContent, r.querySelector('select').value])`), [['a', 'P1'], ['b', 'P2']]);
  await set('#cmp-quantities .cmp-row:nth-child(1) input[inputmode=decimal]', '0.01', 'input');
  await click('#cmp-add-q');
  await set('#cmp-quantities .cmp-row:nth-child(3) select', 'group_delay_s');
  await cdp.evaluate(`(() => { const row = document.querySelectorAll('#cmp-quantities .cmp-row')[2]; const [, out, inp] = row.querySelectorAll('select'); out.value = 'b'; out.dispatchEvent(new Event('change')); inp.value = 'a'; inp.dispatchEvent(new Event('change')); const limit = row.querySelectorAll('input[inputmode=decimal]')[0]; limit.value = '1'; limit.dispatchEvent(new Event('input')); return true; })()`);
  await click('#cmp-add-band');
  await click('#cmp-run');
  assert.match(await settled('cmp-status', /Compared/, 'comparison'), /^Compared 3 quantities at 21 frequencies\.$/);
  assert.match(await status('cmp-summary'), /^Limits not met · 21 aligned samples, 0\.1000–2\.000 GHz · single-ended · reference 50 Ω/);
  const rows = await cdp.evaluate(`[...document.querySelectorAll('#cmp-rows tr')].map(r => [...r.children].map(c => c.textContent))`);
  assert.equal(rows.length, 3);
  assert.match(rows[1][0], /S\(b, a\) phase/); assert.equal(rows[1][6], 'No limit');
  assert.match(rows[2][1], /^20\.0\d* ps$/, 'group delay difference of the 20 ps length difference: ' + rows[2][1]);
  assert.equal(rows[2][6], 'Exceeds limit');
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#cmp-band-rows tr').length`), 3, 'one band row per quantity');
  assert.ok(await cdp.evaluate(`document.querySelectorAll('#cmp-values polyline').length === 2 && document.querySelectorAll('#cmp-diff polyline').length === 1`));

  // 4. Removing the 20 ps from the coupon's ports (10 ps each) removes the delay difference.
  await cdp.evaluate(`(() => { for (const r of document.querySelectorAll('#cmp-pairs tr')) { const i = r.querySelectorAll('input')[0]; i.value = '10'; i.dispatchEvent(new Event('input')); } return true; })()`);
  assert.equal(await q('#cmp-result', el => el.classList.contains('stale')), true, 'an edited comparison is out of date');
  assert.equal(await q('#cmp-export', el => el.disabled), true);
  await click('#cmp-run');
  await until(async () => !(await q('#cmp-result', el => el.classList.contains('stale'))), 'fresh comparison');
  assert.match(await status('cmp-summary'), /^All 2 limits met/);
  const delayRow = await cdp.evaluate(`[...document.querySelectorAll('#cmp-rows tr')][2].children[1].textContent`);
  assert.ok(Math.abs(parseFloat(delayRow)) < 1e-3, 'group delay difference after delay removal: ' + delayRow);

  // 5. Export the receipt, save the comparison, and reopen both.
  await click('#cmp-export');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'export', 10000);
  const receipt = await lastDownload();
  assert.equal(receipt.name, 'sipi-comparison-result.json');
  const parsed = JSON.parse(receipt.text);
  assert.equal(parsed.schema, 'sipi.execution-receipt/1');
  assert.equal(parsed.request.input.schema, 'sipi.network-comparison/1');
  assert.deepEqual(parsed.request.input.port_delay_s, {measured_s: [1e-11, 1e-11], model_s: [0, 0]});
  assert.match(parsed.request.input.measured.provenance.sha256, /^[0-9a-f]{64}$/, 'browser SHA-256 of the Touchstone text');
  assert.equal(parsed.execution.result.provenance.text_sha256, parsed.request.input.measured.provenance.sha256);
  await click('#cmp-save');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'save', 10000);
  const saved = await lastDownload();
  assert.equal(saved.name, 'sipi-comparison.json');
  assert.deepEqual(JSON.parse(saved.text), parsed.request.input, 'the saved document is the receipt input');
  assert.match(await status('cmp-status'), /sipi run FILE --output result\.json/);
  await set('#cmp-label', 'changed', 'input');
  await setFile('#cmp-file', 'saved-comparison.json', saved.text);
  assert.match(await settled('cmp-status', /Opened saved-comparison\.json\./, 'open document'), /Compare to run it/);
  assert.equal(await q('#cmp-label', el => el.value), 'coupon.s2p', 'the form shows the saved document');
  assert.equal(await q('#cmp-result', el => el.hidden), true);
  await click('#cmp-run');
  await settled('cmp-status', /Compared/, 'rerun opened');
  assert.match(await status('cmp-summary'), /^All 2 limits met/);
  await setFile('#cmp-file', 'result.json', receipt.text);
  assert.match(await settled('cmp-status', /Opened result\.json: /, 'open receipt'), /checked against its own input/);
  assert.match(await status('cmp-summary'), /result from result\.json$/);
  const edited = JSON.parse(receipt.text); edited.request.input.quantities[0].limit = 5;
  await setFile('#cmp-file', 'edited.json', JSON.stringify(edited));
  await until(() => q('#cmp-status', el => el.classList.contains('error')), 'edited receipt');
  assert.match(await status('cmp-status'), /does not match its own input/);

  // 6. An engine refusal is shown in its own words.
  await set('#cmp-ref', 'renormalize'); await set('#cmp-ref-value', '-5', 'input');
  await click('#cmp-run');
  await until(() => q('#cmp-status', el => el.classList.contains('error')), 'refusal');
  assert.match(await status('cmp-status'), /^z_ref must be positive/, 'the engine message, unchanged');
  await set('#cmp-ref', 'require-equal');
  await click('#cmp-run'); await settled('cmp-status', /Compared/, 'after refusal');

  // 7. The result panel in Korean: interface text translated, numbers and units kept.
  const englishRow = await cdp.evaluate(`[...document.querySelectorAll('#cmp-rows tr')][0].children[1].textContent`);
  await click('#lang-toggle'); await pause(200);
  assert.match(await status('cmp-heading'), /측정 대 모델/);
  assert.match(await status('cmp-summary'), /^한계 2개 모두 충족 · 맞춘 샘플 21개, 0\.1000–2\.000 GHz · 단일 종단 · 기준 임피던스 50 Ω/);
  assert.equal(await cdp.evaluate(`[...document.querySelectorAll('#cmp-rows tr')][0].children[1].textContent`), englishRow);
  assert.match(await cdp.evaluate(`[...document.querySelectorAll('#cmp-rows tr')][0].children[6].textContent`), /한계 안/);
  assert.match(await cdp.evaluate(`document.getElementById('cmp-notes-out').textContent`), /^엔진 진단/);
  await click('#lang-toggle'); await pause(200);
  assert.match(await status('cmp-heading'), /^Measured vs model$/);

  // 8. An input typed while a comparison runs leaves the arriving result out of date.
  // A model line from the current design holds the shared engine queue, so the comparison
  // waits behind it and the typing lands while the comparison is still running.
  // Every change of the two status lines from here on, with the time and whether the comparison
  // could be started, so a missed "running" state shows what happened instead (a record only).
  await cdp.evaluate(`(() => { const t0 = performance.now(), log = window.statusChanges = [];
    const note = what => log.push([Math.round(performance.now() - t0), what, document.getElementById('ch-status').className, document.getElementById('cmp-status').className, document.getElementById('cmp-status').textContent.slice(0, 80), document.getElementById('cmp-run').disabled]);
    for (const id of ['ch-status', 'cmp-status']) new MutationObserver(() => note(id)).observe(document.getElementById(id), {attributes: true, childList: true, characterData: true, subtree: true});
    window.noteStatus = note; note('start'); return true; })()`);
  const statusChanges = async () => JSON.stringify(await cdp.evaluate('window.statusChanges'));
  await set('#ch-points', '11', 'input');
  await click('#ch-line-run');
  await until(() => q('#ch-status', el => el.classList.contains('busy')), 'line running', 20000);
  await cdp.evaluate(`(window.noteStatus('before comparison click'), true)`);
  assert.equal(await q('#cmp-run', el => el.disabled), false, 'the comparison can be started while the line runs; status changes [ms, what, line class, comparison class, text, run disabled]: ' + await statusChanges());
  await click('#cmp-run');
  try { await until(() => q('#cmp-status', el => el.classList.contains('busy')), 'comparison running', 20000); }
  catch (error) { error.message += '; status changes [ms, what, line class, comparison class, text, run disabled]: ' + await statusChanges(); throw error; }
  // The comparison sits in a disclosure of the channel workspace: open it as a user does.
  await cdp.evaluate(`(() => { const box = document.getElementById('cmp-notes').closest('details'); if (box && !box.open) box.querySelector('summary').click(); return true; })()`);
  await cdp.evaluate(`(() => { const e = document.getElementById('cmp-notes'); e.focus(); e.setSelectionRange(e.value.length, e.value.length); return true; })()`);
  assert.equal(await cdp.evaluate(`document.activeElement.id`), 'cmp-notes', 'notes editable while the comparison runs');
  await cdp.call('Input.insertText', {text: ' typed during the run'});
  assert.equal(await q('#cmp-status', el => el.classList.contains('busy')), true, 'the text was typed before the comparison finished');
  await settled('cmp-status', /Compared/, 'comparison after typing');
  assert.match(await q('#cmp-notes', el => el.value), /typed during the run$/);
  assert.equal(await q('#cmp-result', el => el.classList.contains('stale')), true, 'a result of the earlier inputs is marked out of date');
  assert.equal(await q('#cmp-stale', el => el.hidden), false);
  assert.equal(await q('#cmp-export', el => el.disabled), true, 'an out-of-date result cannot be exported');
  await settled('ch-status', /Line calculated/, 'line after the comparison');

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, checks: 8}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5}); await rm(files, {recursive: true, force: true});
}
