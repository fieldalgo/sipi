import {timedWait} from './waits.mjs';
// Real-browser check of "Transmitter from IBIS" in module 3 (eye) on a staged browser workspace.
//   node workbench/tests/ibis-browser.mjs STAGED_DIR
// IBIS files and their native sipi.ibis values come from ibis_table_cases.py (the synthetic files
// of tests/sipi/test_ibis.py and the example of ibis.md), run with SIPI_PYTHON. A synthetic 4-port
// (no field solve) is opened in module 2 as the eye channel. Through the page's controls, for each
// file: the summary names its version, components and models and the keywords not read; each
// model's typ edge from [Ramp] and from its waveform (where there is one) sets the rise time, and
// the saved sipi.eye/1 keeps the engine's exact seconds (I1, I3); an edge that does not exist is
// refused; the package draft saved for a pin equals native package_draft on the channel's grid and
// the `sipi validate` output (I2). Korean labels; no remote request, no uncaught exception. ~1 min.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const here = dirname(fileURLToPath(import.meta.url));
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const python = process.env.SIPI_PYTHON || 'python';
const profile = await mkdtemp(join(tmpdir(), 'sipi-ibis-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-ibis-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 180000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 180000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
// A 2-port through, 0-10 GHz in 1 GHz steps: the eye channel and the package draft's grid.
function through() {
  const lines = ['# Hz S RI R 50'];
  for (let k = 0; k <= 10; k++) lines.push([k * 1e9, 0.02, 0, 0.9, -0.1 * k, 0.9, -0.1 * k, 0.02, 0].join(' '));
  return lines.join('\n') + '\n';
}
const g = v => String(Number(Number(v).toPrecision(12)));
try {
  const casePath = join(files, 'cases.json');
  const made = spawnSync(python, [join(here, 'ibis_table_cases.py'), casePath], {encoding: 'utf8'});
  assert.equal(made.status, 0, made.stderr);
  const {ibis} = JSON.parse(await readFile(casePath, 'utf8'));
  const server = spawn(python, ['-u', staticServer, '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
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
  const read = (selector, how = 'value') => cdp.callFunction(function (selector, how) { const e = document.querySelector(selector); return how === 'text' ? e.textContent : e.value; }, selector, how);
  const set = (selector, v, event = 'change') => cdp.callFunction(function (selector, v, event) { const e = document.querySelector(selector); e.value = v; e.dispatchEvent(new Event(event, {bubbles: true})); return true; }, selector, v, event);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  let n = 0;
  const setFile = async (input, name, body) => {
    const path = join(files, `${++n}-${name}`); await writeFile(path, body);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector: input});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.callFunction(function (selector) { return document.querySelector(selector).dispatchEvent(new Event('change')) || true; }, input);
  };
  const status = () => read('#eye-ibis .ibis-status', 'text');
  const done = async (label) => {
    await until(async () => (await status()) !== '' && !(await cdp.evaluate(`document.querySelector('#eye-ibis .ibis-open').disabled`)), label);
    return {text: await status(), error: await cdp.evaluate(`document.querySelector('#eye-ibis .ibis-status').classList.contains('error')`)};
  };
  const clear = () => cdp.evaluate(`document.querySelector('#eye-ibis .ibis-status').textContent = ''`);
  const lastDownload = async before => {
    await until(async () => await cdp.evaluate('window.downloads.length') > before, 'download', 60000);
    return cdp.evaluate(`(async () => { const d = window.downloads.at(-1); return {name: d.name, text: await (await fetch(d.href)).text()}; })()`);
  };

  await cdp.call('Page.navigate', {url: origin + 'sipi.html#/channel'});
  await until(() => cdp.evaluate(`document.getElementById('project-bar')?.hidden === false && !!document.getElementById('eye-run')`), 'modules mounted', 60000);
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  await setFile('#ch-ts-file', 'through.s2p', through());
  await until(() => cdp.evaluate(`document.querySelectorAll('#ch-list label').length === 1`), 'channel opened');
  await cdp.evaluate(`location.hash = '#/eye'`);
  await until(() => cdp.evaluate(`!document.querySelector('#routes > section[data-route=eye]').hidden`), 'eye route', 5000);
  await cdp.evaluate(`document.getElementById('eye-ibis-box').open = true`);
  const grid = Array.from({length: 11}, (_, k) => k * 1e9);

  for (const c of ibis) {
    // Summary of the opened file.
    await clear(); await setFile('#eye-ibis .ibis-file', c.name.replace(/\W+/g, '_') + '.ibs', c.text);
    const opened = await done('open ' + c.name);
    assert.equal(opened.error, false, opened.text);
    const summary = await read('#eye-ibis .ibis-file-summary', 'text');
    assert.match(summary, new RegExp(`IBIS 7\\.1, ${1} components, ${Object.keys(c.models).length} models\\.$`), summary);
    for (const [model, want] of Object.entries(c.models)) {
      await set('#eye-ibis .ibis-model', model); await set('#eye-ibis .ibis-corner', 'typ');
      const line = await read('#eye-ibis .ibis-model-summary', 'text');
      assert.ok(line.startsWith(`${model} (`), line);
      if (want.corners.typ.pulldown_ohm !== undefined) assert.ok(line.includes(`pulldown ${Number(want.corners.typ.pulldown_ohm).toPrecision(4)} Ω`), line);
      for (const [source, seconds] of Object.entries(want.tx_typ_rise)) {
        await set('#eye-ibis .ibis-source', source); await set('#eye-ibis .ibis-edge', 'rise');
        await clear(); await click('#eye-ibis .ibis-use');
        const used = await done(`use ${c.name} ${model} ${source}`);
        if (seconds === null) { assert.equal(used.error, true, `a missing ${source} edge is refused: ${used.text}`); continue; }
        assert.equal(used.error, false, used.text);
        assert.equal(await read('#eye-rise'), g(seconds * 1e12), 'I1: the rise field shows the engine edge');
        // I3: the saved eye document keeps the exact seconds.
        const before = await cdp.evaluate('window.downloads.length');
        await click('#eye-save');
        const eye = JSON.parse((await lastDownload(before)).text);
        assert.equal(eye.tx.rise.t20_80_s, seconds, `I3 ${c.name} ${model} ${source}`);
      }
    }
    // I2: the package draft on the channel's grid, against native package_draft and `sipi validate`.
    await set('#eye-ibis .ibis-component', c.component); await set('#eye-ibis .ibis-pin', c.pin);
    const before = await cdp.evaluate('window.downloads.length');
    await clear(); await click('#eye-ibis .ibis-package');
    const draft = await lastDownload(before); await done('package ' + c.name);
    assert.equal(draft.name, 'sipi-ibis-package.json');
    const ibsPath = join(files, `${++n}.ibs`), draftPath = join(files, `${n}-draft.json`), checkedPath = join(files, `${n}-checked.json`);
    await writeFile(ibsPath, c.text); await writeFile(draftPath, draft.text);
    const native = spawnSync(python, ['-c', [
      'import sys, json', 'from sipi.ibis import loads_ibis, package_draft', 'from sipi.assembly_document import NetworkAssemblyDocument',
      'd = package_draft(loads_ibis(open(sys.argv[1], encoding="utf-8").read()), sys.argv[2], json.loads(sys.argv[3]), pin=sys.argv[4])',
      // Bytes, not print(): text-mode stdout writes \r\n on Windows, and the comparison is exact.
      'sys.stdout.buffer.write((NetworkAssemblyDocument.from_dict(d["document"]).dumps() + "\\n").encode("utf-8"))'].join('\n'), ibsPath, c.component, JSON.stringify(grid), c.pin], {encoding: 'utf8'});
    assert.equal(native.status, 0, native.stderr);
    assert.equal(draft.text, native.stdout, `I2 native package_draft ${c.name}`);
    const validated = spawnSync(python, ['-m', 'sipi', 'validate', draftPath, '--output', checkedPath], {encoding: 'utf8'});
    assert.equal(validated.status, 0, validated.stderr);
    assert.equal(draft.text, await readFile(checkedPath, 'utf8'), `I2 sipi validate ${c.name}`);
    assert.ok((await read('#eye-ibis .ibis-review', 'text')).includes(`IBIS component '${c.component}'`));
  }
  // Korean labels of the panel.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await read('#eye-ibis-box summary', 'text'), 'IBIS 송신기');
  assert.equal(await read('#eye-ibis .ibis-use', 'text'), '이 에지를 상승 시간으로 쓰기');
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`);
  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, files: ibis.length, models: ibis.reduce((k, c) => k + Object.keys(c.models).length, 0)}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5}); await rm(files, {recursive: true, force: true});
}
