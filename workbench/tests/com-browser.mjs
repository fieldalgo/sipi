import {timedWait} from './waits.mjs';
// Real-browser check of the COM estimate panel (sipi.com-estimate/1) on a staged browser
// workspace.
//   node workbench/tests/com-browser.mjs STAGED_DIR [--largest] [--count=N | --channels=DIR]
// Covers: four Touchstone networks loaded in Loss & channel; #/eye/com opens the panel; the
// thru alone, with FEXT A, FEXT C and NEXT A, and with the packages too: each saved document
// is the CLI's canonical text (sipi validate), and each browser (WebAssembly) receipt is
// compared with `sipi run` of the saved file on this computer (request byte for byte, every
// number within compare_receipts.py's 1e-9 relative or 1e-12 absolute, the ROUNDTRIP.md
// criterion, and the same CTLE gain, transmitter FFE and settings count exactly); the
// estimate notice next to every result, with no verdict; reopen the saved document (the
// same receipt) and the receipt (checked, not run); a 1 s time budget; Cancel during a run;
// refused inputs (a two-port thru, nine aggressors, a document above 8 MiB); out-of-date
// marking; Korean. --largest also runs the largest allowed document (com_channels.py
// largest) and prints its time and WebAssembly heap. Set SIPI_CLI to the command that runs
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
const largestRun = process.argv.includes('--largest');
// --count N: frequencies of the channels (default 1001, exactly 39.95 MHz apart; ICN needs even steps).
const count = process.argv.find(a => a.startsWith('--count='))?.slice(8) ?? '1001';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const python = process.env.SIPI_PYTHON || 'python';
const cliCommand = (process.env.SIPI_CLI || `${python} -m sipi`).split(' ').filter(Boolean);
const profile = await mkdtemp(join(tmpdir(), 'sipi-com-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-com-files-'));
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
  const r = spawnSync(command[0], [...command.slice(1), ...args], {encoding: 'utf8', cwd: root, maxBuffer: 64 * 1024 * 1024});
  assert.equal(r.status, 0, `${command.join(' ')} ${args.join(' ')}\n${r.stdout}\n${r.stderr}`);
  return r.stdout;
}
const helper = join(root, 'workbench/tests/com_channels.py');
const VERDICT = /\bpass(ed|es)?\b|\bfail(ed|s)?\b|\bcompliant\b|합격|불합격|준수/i;
try {
  // --channels=DIR: use DIR/{thru,fext_a,fext_c,next_a}.s4p instead of generating them.
  const given = process.argv.find(a => a.startsWith('--channels='))?.slice(11);
  if (given) for (const name of ['thru', 'fext_a', 'fext_c', 'next_a']) await writeFile(join(files, name + '.s4p'), await readFile(join(given, name + '.s4p')));
  else run([python], [helper, 'channels', files, '0.3', count]);
  const made = JSON.parse(run([python], [helper, 'largest', files]).trim());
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
  const set = (selector, value, event = 'input') => cdp.callFunction(function (selector, value, event) { const e = document.querySelector(selector); if (e.type === 'checkbox') e.checked = value; else e.value = value; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, value, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => q('#com-status', el => el.textContent);
  const settled = () => until(async () => !/…$/.test(await status()) && await q('#com-run', el => !el.disabled), 'COM estimate settled', 600000);
  const setFile = async (input, path) => {
    const {root: doc} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: doc.nodeId, selector: input});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.callFunction(function (selector) { return document.querySelector(selector).dispatchEvent(new Event('change')) || true; }, input);
  };
  const download = k => cdp.callFunction(async function (k) { const d = window.downloads.at(k); return {name: d.name, text: await (await fetch(d.href)).text()}; }, k);
  const downloads = () => cdp.evaluate('window.downloads.length');
  const sourceOf = label => cdp.callFunction(function (label) { return [...document.querySelector('#com-thru').options].find(o => o.textContent === label)?.value ?? null; }, label);

  // 1. Four networks in Loss & channel, then the COM panel.
  await cdp.call('Page.navigate', {url: origin + 'sipi.html#/channel'});
  await until(() => cdp.callFunction(function () { return document.getElementById('project-bar')?.hidden === false && !!document.getElementById('com-run'); }), 'modules mounted', 120000);
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  const names = ['thru', 'fext_a', 'fext_c', 'next_a'];
  for (const [k, name] of names.entries()) {
    await set('#ch-names', 'p1, p2, p3, p4');
    await setFile('#ch-ts-file', join(files, name + '.s4p'));
    await until(() => cdp.callFunction(function (n) { return document.querySelectorAll('#ch-list label').length === n; }, k + 1), 'channel ' + name);
  }
  await cdp.evaluate(`location.hash = '#/eye/com'`);
  await until(() => cdp.evaluate(`!document.querySelector('#routes > section[data-route=eye]').hidden && document.getElementById('com-section').open`), 'COM panel open', 10000);
  const sources = Object.fromEntries(await Promise.all(names.map(async n => [n, await sourceOf(n + '.s4p')])));
  assert.ok(Object.values(sources).every(Boolean), 'every network is a choice: ' + JSON.stringify(sources));

  // A case: save (the CLI's canonical text), estimate, export, compare with `sipi run`.
  const compared = [];
  async function estimate(label) {
    const before = await downloads();
    await click('#com-save');
    await until(async () => await downloads() === before + 1, label + ' saved');
    const saved = await download(-1);
    assert.equal(saved.name, 'sipi-com-estimate.json');
    assert.equal(JSON.parse(saved.text).schema, 'sipi.com-estimate/1');
    const large = Buffer.byteLength(saved.text) > 262144;
    assert.equal(await status(), large ? 'Saved sipi-com-estimate.json. It is larger than 256 KiB: run it with “sipi run FILE --max-input-bytes 8388608 --output result.json”.'
      : 'Saved sipi-com-estimate.json. Run it with “sipi run FILE --output result.json”.');
    const savedPath = join(files, `${label}.json`), canonicalPath = join(files, `${label}.canonical.json`);
    await writeFile(savedPath, saved.text);
    const limit = large ? ['--max-input-bytes', '8388608'] : [];
    run(cliCommand, ['validate', savedPath, ...limit, '--output', canonicalPath]);
    assert.equal(await readFile(canonicalPath, 'utf8'), saved.text, label + ': the saved file is the canonical text');
    const started = Date.now();
    await click('#com-run');
    await settled();
    const seconds = (Date.now() - started) / 1000;
    assert.equal(await status(), 'Calculated.', label + ': ' + await status());
    const resultText = await q('#com-result', el => el.textContent);
    assert.ok(resultText.includes('Estimate, not a compliance result.') && resultText.includes('8 of 12 comparisons') && resultText.includes('0.5 m channels'), 'the notice is next to the result');
    assert.doesNotMatch(resultText, VERDICT, 'no verdict next to the result');
    assert.ok(await q('#com-plot', el => el.querySelector('.com-pulse')?.getAttribute('points').split(' ').length > 100), 'pulse drawn');
    await click('#com-export');
    await until(async () => await downloads() === before + 2, label + ' exported');
    const receipt = await download(-1);
    assert.equal(receipt.name, 'sipi-com-estimate-result.json');
    const browserPath = join(files, `${label}.browser.json`), cliPath = join(files, `${label}.cli.json`);
    await writeFile(browserPath, receipt.text);
    run(cliCommand, ['run', savedPath, ...limit, '--output', cliPath]);
    const line = run([python], [join(root, 'workbench/packaging/compare_receipts.py'), browserPath, cliPath]).trim();
    const [web, native] = [JSON.parse(receipt.text), JSON.parse(await readFile(cliPath, 'utf8'))].map(r => r.execution.result);
    assert.equal(web.ctle_dc_gain_db, native.ctle_dc_gain_db); assert.deepEqual(web.tx_ffe, native.tx_ffe); assert.equal(web.evaluated, native.evaluated);
    compared.push({label, seconds, com_db: [web.com_db, native.com_db], fom_db: [web.fom_db, native.fom_db], ctle: web.ctle_dc_gain_db, ffe: web.tx_ffe, evaluated: web.evaluated, compare: line});
    console.log(`browser (WebAssembly) vs native sipi run, ${label}: ${line} · ${seconds.toFixed(1)} s in the browser`);
    return {saved, receipt, savedPath};
  }

  // 2. Case a: the thru alone, Clause 93 defaults.
  await set('#com-thru', sources.thru, 'change');
  assert.equal(await q('#com-thru-ports', el => el.value), 'p1, p2, p3, p4');
  await estimate('a');

  // 3. Case c: FEXT A, FEXT C and NEXT A; then case d with the packages too.
  for (const [k, [kind, name, source]] of [['fext', 'FEXT A', 'fext_a'], ['fext', 'FEXT C', 'fext_c'], ['next', 'NEXT A', 'next_a']].entries()) {
    await click('#com-add');
    await set(`#com-rows tr:nth-child(${k + 1}) .com-kind`, kind, 'change');
    await set(`#com-rows tr:nth-child(${k + 1}) .com-name`, name);
    await set(`#com-rows tr:nth-child(${k + 1}) .com-source`, sources[source], 'change');
    assert.equal(await q(`#com-rows tr:nth-child(${k + 1}) .com-ports`, el => el.value), 'p1, p2, p3, p4');
  }
  await estimate('c');
  await set('#com-package', true, 'change');
  assert.equal(await q('#com-stale', el => el.hidden), false, 'an edit marks the result out of date');
  assert.equal(await q('#com-export', el => el.disabled), true);
  const d = await estimate('d');

  // 4. Reopen the saved document and estimate again: the same receipt; reopen the receipt (checked, not run).
  await setFile('#com-file', d.savedPath);
  await until(async () => /^Opened d\.json\. Calculate to run it\.$/.test(await status()), 'document reopened');
  assert.equal(await q('#com-result', el => el.hidden), true);
  const before = await downloads();
  await click('#com-run'); await settled();
  assert.equal(await status(), 'Calculated.');
  await click('#com-export'); await until(async () => await downloads() === before + 1, 'second export');
  assert.equal((await download(-1)).text, d.receipt.text, 'save, reopen and run again gives the same receipt');
  const receiptPath = join(files, 'd.result.json'); await writeFile(receiptPath, d.receipt.text);
  await setFile('#com-file', receiptPath);
  await until(async () => /^Opened d\.result\.json: a result checked against its own input, not run again\.$/.test(await status()), 'receipt reopened');
  assert.doesNotMatch(await q('#com-result', el => el.textContent), VERDICT);

  // 5. The time budget: case a with 1 s stops in the engine, with no result.
  await setFile('#com-file', join(files, 'a.json'));
  await until(async () => /^Opened a\.json\./.test(await status()), 'case a reopened');
  await set('#com-seconds', '1');
  let started = Date.now();
  await click('#com-run'); await settled();
  const budgetSeconds = (Date.now() - started) / 1000;
  assert.match(await status(), /^Stopped by the 1 s time budget: /);
  assert.ok(budgetSeconds <= 30, `stopped within 30 s (${budgetSeconds} s)`);
  assert.equal(await q('#com-result', el => el.hidden), true, 'no result kept');

  // 6. Cancel during a run, then a run that completes.
  await set('#com-seconds', '120');
  await click('#com-run');
  await pause(2000);
  started = Date.now();
  await click('#com-cancel');
  await until(async () => await status() === 'Calculation cancelled. No result retained.', 'cancelled', 10000);
  const cancelSeconds = (Date.now() - started) / 1000;
  await until(() => q('#com-run', el => !el.disabled), 'ready after cancel', 10000);
  await click('#com-run'); await settled();
  assert.equal(await status(), 'Calculated.', 'a run after Cancel completes');

  // 7. Refused inputs: a two-port thru, nine aggressors, a document above 8 MiB.
  const s2p = ['! two-port', '# Hz S RI R 50', '1e9 0.1 0 0.9 0 0.9 0 0.1 0', '2e9 0.1 0 0.8 0 0.8 0 0.1 0', ''].join('\n');
  await writeFile(join(files, 'two.s2p'), s2p);
  await set('#ch-names', 'a, b');
  await setFile('#ch-ts-file', join(files, 'two.s2p'));
  await until(() => cdp.evaluate(`document.querySelectorAll('#ch-list label').length === 5`), 'two-port channel');
  await cdp.evaluate(`location.hash = '#/eye/com'`);
  await set('#com-thru', await sourceOf('two.s2p'), 'change');
  await set('#com-thru-ports', 'a, b, a, b');
  await click('#com-run'); await settled();
  assert.match(await status(), /channel thru network must have four single-ended ports/);
  assert.equal(await q('#com-status', el => el.classList.contains('error')), true);
  assert.equal(await q('#com-result', el => el.hidden), true);
  await set('#com-thru', sources.thru, 'change');
  for (let k = await cdp.evaluate(`document.querySelectorAll('#com-rows tr').length`); k < 9; k++) {
    await click('#com-add');
    await set(`#com-rows tr:nth-child(${k + 1}) .com-source`, sources.fext_a, 'change');
  }
  await click('#com-run'); await settled();
  assert.match(await status(), /at most 8 aggressors/);
  // over.json: the largest allowed document with one more frequency (just above 8 MiB).
  await setFile('#com-file', join(files, 'over.json'));
  await until(async () => /^Opened over\.json\./.test(await status()), 'document above 8 MiB opened', 120000);
  await click('#com-run'); await settled();
  assert.equal(await status(), 'COM estimate inputs must be UTF-8 text up to 8 MiB.');

  // 8. Korean.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await q('#com-section > summary', el => el.textContent), 'COM 추정');
  assert.equal(await q('#com-run', el => el.textContent), 'COM 추정하기');
  assert.match(await q('#com-notice', el => el.textContent), /^추정치이며 규격 적합 판정이 아닙니다\./);
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);

  // 9. --largest: the largest allowed document in the browser (time and WebAssembly heap).
  let largest = null;
  if (largestRun) {
    await setFile('#com-file', join(files, 'largest.json'));
    await until(async () => /^Opened largest\.json\./.test(await status()), 'largest opened', 120000);
    const before = await downloads();
    started = Date.now();
    await click('#com-run'); await settled();
    const seconds = (Date.now() - started) / 1000;
    assert.equal(await status(), 'Calculated.', await status());
    const heap = await cdp.evaluate(`(() => { const dt = [...document.querySelectorAll('#engine-details dt')].find(e => e.textContent === 'WebAssembly heap'); return dt ? dt.nextElementSibling.textContent : null; })()`);
    await click('#com-export'); await until(async () => await downloads() === before + 1, 'largest exported');
    const receipt = await download(-1);
    const browserPath = join(files, 'largest.browser.json'), cliPath = join(files, 'largest.cli.json');
    await writeFile(browserPath, receipt.text);
    const nativeStart = Date.now();
    run(cliCommand, ['run', join(files, 'largest.json'), '--max-input-bytes', '8388608', '--output', cliPath]);
    const nativeSeconds = (Date.now() - nativeStart) / 1000;
    const line = run([python], [join(root, 'workbench/packaging/compare_receipts.py'), browserPath, cliPath]).trim();
    const [web, native] = [JSON.parse(receipt.text), JSON.parse(await readFile(cliPath, 'utf8'))].map(r => r.execution.result);
    assert.equal(web.ctle_dc_gain_db, native.ctle_dc_gain_db); assert.deepEqual(web.tx_ffe, native.tx_ffe); assert.equal(web.evaluated, native.evaluated);
    largest = {...made, browser_seconds: seconds, native_seconds: nativeSeconds, heap, compare: line, com_db: [web.com_db, native.com_db], evaluated: web.evaluated};
  }

  assert.deepEqual(errors, [], 'no page errors');
  assert.deepEqual(remote, [], 'no remote requests');
  console.log(JSON.stringify({compared, budget_seconds: budgetSeconds, cancel_seconds: cancelSeconds, largest}));
  console.log('com-browser: ok');
} finally {
  for (const p of owned.reverse()) { try { p.kill(); } catch { /* gone */ } }
  await pause(300);
  await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
