import {timedWait} from './waits.mjs';
// Real-browser check of the DC voltage drop panel with several layers and vias (sipi.ir-drop/2)
// on a staged browser workspace.
//   node workbench/tests/irdrop-stack-browser.mjs STAGED_DIR
// Covers: Add layer and Add via turn the saved document into sipi.ir-drop/2; open the stack of
// the multilayer guide (docs/packages/sipi/plane_stack.md: three layers, four vias, a ground
// return) from a file, calculate it in the browser engine (WebAssembly), the load, layer and via
// tables and the per-layer map; the exported receipt against `sipi run` of the same file on this
// computer (request byte for byte, every number within compare_receipts.py's 1e-9 relative or
// 1e-12 absolute, the ROUNDTRIP.md criterion, and the same via segments); a document whose
// return contact differs from its supply contact opens, saves unchanged, and its exported
// receipt agrees with `sipi run` by the same comparison; Korean, against that native drop.
// Set SIPI_CLI to the command that runs the CLI (default: SIPI_PYTHON -m sipi).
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
const profile = await mkdtemp(join(tmpdir(), 'sipi-irstack-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-irstack-files-'));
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
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => q('#ir-status', el => el.textContent);
  const settled = () => until(async () => !/…$/.test(await status()) && await q('#ir-run', el => !el.disabled), 'voltage drop calculation settled');
  await cdp.call('Page.navigate', {url: origin + 'sipi.html#/power/irdrop'});
  await until(() => cdp.callFunction(function () { return Boolean(document.getElementById('ir-run')) && document.querySelector('section[data-route="power"]')?.hidden === false && document.getElementById('ir-section')?.open === true; }), 'voltage drop panel ready', 120000);
  await cdp.evaluate(`(() => { window.downloads = []; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloads.push({name: this.download, href: this.href}); else click.call(this); }; return true; })()`);
  const download = k => cdp.callFunction(async function (k) { const d = window.downloads.at(k); return {name: d.name, text: await (await fetch(d.href)).text()}; }, k);
  const setFile = async (name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root: doc} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: doc.nodeId, selector: '#ir-file'});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.evaluate(`document.getElementById('ir-file').dispatchEvent(new Event('change')) || true`);
  };

  // 1. Add layer and Add via make the saved document a sipi.ir-drop/2 one.
  await cdp.evaluate(`document.getElementById('ir-stack').open = true`);
  await click('#ir-add-layer');
  await click('#ir-add-via');
  await click('#ir-save');
  await until(() => cdp.evaluate('window.downloads.length === 1'), 'stack document saved');
  const built = JSON.parse((await download(-1)).text);
  assert.equal(built.schema, 'sipi.ir-drop/2');
  assert.deepEqual(built.layers.map(l => l.name), ['top', 'layer2']);
  assert.deepEqual(built.vias.map(v => v.layers), [['top', 'layer2']]);

  // 2. The multilayer guide's stack, opened from a file and calculated in the browser engine.
  const stackPath = join(files, 'stack.json');
  run([python], [join(root, 'workbench/tests/irdrop_stack_case.py'), stackPath]);
  const text = await readFile(stackPath, 'utf8');
  await setFile('stack.json', text);
  await until(async () => /^Opened stack\.json\. Calculate to run it\.$/.test(await status()), 'stack opened');
  assert.equal(await q('#ir-stack', el => el.open), true);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#ir-via-rows tr').length`), 4);
  await click('#ir-run');
  await settled();
  assert.equal(await status(), 'Calculated.');
  assert.match(await q('#ir-summary', el => el.textContent), /^Largest drop 21\.\d\d mV at cpu · copper and barrel loss 0\.25\d\d W · 3 layers, 4 via segments$/);
  const loads = await cdp.evaluate(`[...document.querySelectorAll('#ir-load-rows tr')].map(tr => [...tr.children].map(td => td.textContent))`);
  assert.deepEqual(loads.map(r => r[0]), ['cpu', 'mem']);
  assert.equal(loads[1][3], '—', 'mem has no return');
  const vias = await cdp.evaluate(`[...document.querySelectorAll('#ir-via-result-rows tr')].map(tr => [...tr.children].map(td => td.textContent))`);
  assert.deepEqual(vias.map(r => r.slice(0, 3)), [0, 1, 2, 3].map(k => [`v${k}`, 'top', 'inner']));
  assert.equal(await cdp.evaluate(`document.querySelectorAll('#ir-map-layer option').length`), 3);
  const first = await q('#ir-map', el => el.querySelectorAll('polygon').length);
  await set('#ir-map-layer', '2', 'change');
  const ground = await q('#ir-map', el => el.querySelectorAll('polygon').length);
  assert.ok(first > 1000 && ground > 1000 && ground !== first, 'each layer has its own map');

  // 3. The exported receipt against `sipi run` of the same file on this computer.
  await click('#ir-export');
  await until(() => cdp.evaluate('window.downloads.length === 2'), 'result exported');
  const receipt = await download(-1);
  const browserPath = join(files, 'browser.json'), cliPath = join(files, 'cli.json');
  await writeFile(browserPath, receipt.text);
  run(cliCommand, ['run', stackPath, '--output', cliPath]);
  const compared = run([python], [join(root, 'workbench/packaging/compare_receipts.py'), browserPath, cliPath]);
  console.log('browser (WebAssembly) vs native sipi run:', compared.trim());
  const [web, native] = [JSON.parse(receipt.text), JSON.parse(await readFile(cliPath, 'utf8'))].map(r => r.execution.result);
  assert.deepEqual(web.vias.map(v => [v.via, v.upper, v.lower]), native.vias.map(v => [v.via, v.upper, v.lower]));

  // 4. A return contact of its own: opened, saved unchanged and run (the form keeps it).
  const ownPath = join(files, 'own-return.json');
  run([python], [join(root, 'workbench/tests/irdrop_stack_case.py'), ownPath, '--own-return']);
  const ownText = await readFile(ownPath, 'utf8');
  await setFile('own-return.json', ownText);
  await until(async () => /^Opened own-return\.json\. Calculate to run it\.$/.test(await status()), 'own-return document opened');
  assert.equal(await cdp.evaluate(`[...document.querySelectorAll('#ir-rows .ir-ret_contact')].map(el => el.value).join('|')`), '||circle 20 4 2 32|');
  const before = await cdp.evaluate('window.downloads.length');
  await click('#ir-save');
  await until(async () => (await cdp.evaluate('window.downloads.length')) === before + 1, 'own-return document saved');
  assert.equal((await download(-1)).text, ownText + '\n', 'the saved file is the opened one');
  await click('#ir-run');
  await settled();
  assert.equal(await status(), 'Calculated.');
  const exported = await cdp.evaluate('window.downloads.length');
  await click('#ir-export');
  await until(async () => (await cdp.evaluate('window.downloads.length')) === exported + 1, 'own-return result exported');
  const ownBrowser = join(files, 'own-browser.json'), ownCli = join(files, 'own-cli.json');
  await writeFile(ownBrowser, (await download(-1)).text);
  run(cliCommand, ['run', ownPath, '--output', ownCli]);
  console.log('own return contact, browser vs native sipi run:',
    run([python], [join(root, 'workbench/packaging/compare_receipts.py'), ownBrowser, ownCli]).trim());
  const ownDrop = JSON.parse(await readFile(ownCli, 'utf8')).execution.result.loads.find(l => l.name === 'cpu').drop_v;

  // 5. Korean: the summary of the own-return case, whose drop is the native one.
  await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(300);
  assert.equal(await q('#ir-stack > summary', el => el.textContent), '여러 층과 비아');
  const korean = await q('#ir-summary', el => el.textContent);
  assert.match(korean, /^최대 전압 강하 \d+\.\d\d mV\(cpu\) · 구리·배럴 손실 \S+ W · 층 3개, 비아 토막 4개$/);
  assert.ok(korean.startsWith(`최대 전압 강하 ${(ownDrop * 1e3).toFixed(2)} mV(cpu)`), `${korean} vs native ${ownDrop}`);

  assert.deepEqual(errors, [], 'no page errors');
  assert.deepEqual(remote, [], 'no remote requests');
  console.log('irdrop-stack-browser: ok');
} finally {
  for (const p of owned.reverse()) { try { p.kill(); } catch { /* gone */ } }
  await pause(300);
  await rm(profile, {recursive: true, force: true}); await rm(files, {recursive: true, force: true});
}
