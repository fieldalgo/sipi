// Real-browser check of the interface language (English / Korean) on a staged workspace.
//   node workbench/tests/i18n-browser.mjs STAGED_DIR
// Covers: English by default for an English browser; the toggle switches to Korean and the
// choice is stored and kept after a reload; a Korean browser starts in Korean; numbers and
// units of a result are unchanged; switching back restores the exact English page; no
// visible English interface text is left in Korean mode on modules 1 and 2; no horizontal
// page overflow at 390 px in Korean. Time budget: about 1 min.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-i18n-'));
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
    else if (data.method === 'Network.requestWillBeSent' && /^https?:/.test(data.params.request.url) && !data.params.request.url.startsWith('http://127.0.0.1:')) remote.push(data.params.request.url);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => { const n = ++id; pending.set(n, {resolve, reject}); ws.send(JSON.stringify({id: n, method, params})); });
  return {call, async evaluate(expression) {
    const r = await call('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true});
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
    return r.result.value;
  }};
}
// Visible text that still reads as English interface text. Identifiers, units, file and
// schema names, port names, engine template summaries and numbers are not interface text.
const LEFTOVERS = `(() => {
  const keep = /^(?:SIPI|FieldAlgo|by FieldAlgo|Pyodide|WebAssembly|GHz|MHz|dB|Dk|RMS|Hammerstad|Touchstone|NEXT|FEXT|English|mm|µm|Ω|Ω\\/m|dB\\/m|MS\\/m|S\\/m|H\\/m|F\\/m|Np\\/m|SHA|Ic|tan|δ|εr|ln|by|m|s|f|near|far|positive|negative|p\\d|sipi|json|run|FILE|output|result|engine|R|L|G|C|S|W|H|T|A|B|CCL|PDN|IR|RLGC|PCB|TEM|XY|Hz|KiB|MiB|MB|abs|re|im|d|c|deg|x|y|ESR|ESL|nH)$/i;
  const out = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const el = n.parentElement;
    if (!el || el.closest('code, pre, [data-i18n-skip], script, style, #cat-summary, #cat-template option, .ch-net-name, #engine-details dd') || !el.getClientRects().length) continue;
    if (getComputedStyle(el).visibility === 'hidden') continue;
    const words = n.data.replace(/[-+]?\\d[\\d.]*e[-+]?\\d+/gi, ' ').match(/[A-Za-z][A-Za-z'’-]*/g) ?? [];
    const english = words.filter(w => !keep.test(w) && !/^[a-z]+_[a-z_]+$/.test(w));
    if (english.length && !/[\\uac00-\\ud7a3]/.test(n.data)) out.add(n.data.trim());
  }
  return [...out];
})()`;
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
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  const language = async acceptLanguage => {
    const {userAgent} = await cdp.call('Browser.getVersion');
    await cdp.call('Emulation.setUserAgentOverride', {userAgent, acceptLanguage});
  };
  let loads = 0;
  const open = async hash => {
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads) + hash});
    await until(() => cdp.evaluate(`document.readyState === "complete" && location.search === '?load=${loads}' && !!document.getElementById("inputs") && !!document.getElementById('ch-line-run') && document.getElementById('project-bar').hidden === false`), 'shell mounted');
    await pause(300);
  };
  const text = id => cdp.evaluate(`document.getElementById(${JSON.stringify(id)}).textContent`);
  const tab = route => cdp.evaluate(`document.querySelector('.module-tabs a[data-route=${route}]').textContent`);
  const toggle = async () => { await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(200); };
  const route = async name => { await cdp.evaluate(`location.hash = '#/${name}'`); await until(() => cdp.evaluate(`!document.querySelector('#routes > section[data-route=${name}]').hidden`), 'route ' + name, 5000); await pause(100); };
  const page = () => cdp.evaluate(`({text: document.body.innerText, title: document.title,
    attrs: [...document.querySelectorAll('[placeholder],[aria-label],[title]')].map(e => [e.getAttribute('placeholder'), e.getAttribute('aria-label'), e.getAttribute('title')].join('|')).join('\\n')})`);

  // 1. An English browser starts in English.
  await language('en-US,en');
  await open('#/impedance');
  assert.equal(await cdp.evaluate('document.documentElement.lang'), 'en');
  assert.equal(await text('lang-toggle'), '한국어');
  assert.match(await tab('impedance'), /Impedance & stackup/);

  // 2. A calculation in English, then Korean: values and units are unchanged.
  await cdp.evaluate(`document.getElementById('calculate').click()`);
  await until(() => cdp.evaluate(`!document.getElementById('result').hidden && /finished/.test(document.getElementById('job-status').textContent)`), 'first result');
  const english = await page();
  const zDiff = await text('z-diff');
  await toggle();
  assert.equal(await cdp.evaluate('document.documentElement.lang'), 'ko');
  assert.equal(await text('lang-toggle'), 'English');
  assert.match(await tab('impedance'), /임피던스 & 적층/);
  assert.match(await text('job-status'), /^마지막 계산이 [\d.]+초 만에 끝났습니다\.$/);
  assert.equal(await text('z-diff'), zDiff, 'result values are not changed');
  assert.match(await cdp.evaluate('document.title'), /^SIPI · 임피던스/);
  assert.equal(await cdp.evaluate(`localStorage.getItem('sipi-lang')`), 'ko');

  // 3. Switching back restores the exact English page, attributes included.
  await toggle();
  assert.deepEqual(await page(), english, 'English restored exactly');
  await toggle();

  // 4. Module 1 (guided form and catalog view) and module 2 in Korean: no English interface text left.
  const leftovers = {};
  leftovers.impedance = await cdp.evaluate(LEFTOVERS);
  await cdp.evaluate(`document.getElementById('width').value = '0.25'; document.getElementById('width').dispatchEvent(new Event('input', {bubbles: true}))`);
  await until(() => cdp.evaluate(`document.getElementById('result').classList.contains('stale')`), 'stale');
  leftovers.stale = await cdp.evaluate(LEFTOVERS);
  await route('channel');
  await cdp.evaluate(`document.getElementById('ch-points').value = '5'; document.getElementById('ch-points').dispatchEvent(new Event('input', {bubbles: true})); document.getElementById('ch-line-run').click()`);
  await until(() => cdp.evaluate(`/선로를 계산했습니다|error/.test(document.getElementById('ch-status').textContent + document.getElementById('ch-status').className)`), 'line');
  assert.match(await text('ch-status'), /^주파수 5개에서 선로를 계산했습니다\.$/);
  assert.match(await text('ch-summary'), /^포트 4개: near:positive, near:negative, far:positive, far:negative\. 기준 임피던스 50, 50, 50, 50 Ω/);
  leftovers.channel = await cdp.evaluate(LEFTOVERS);
  // An engine refusal keeps its original words with a Korean note.
  await cdp.evaluate(`(() => { const s = document.getElementById('ch-status'); s.textContent = 'Joined ports must have equal references.'; s.classList.add('error'); return true; })()`);
  await pause(100);
  const refusal = await text('ch-status');
  assert.ok(refusal.startsWith('Joined ports must have equal references.') && /엔진 원문/.test(refusal), refusal);
  await route('impedance');
  await cdp.evaluate(`document.getElementById('design-new-catalog').click()`);
  await until(() => cdp.evaluate(`!document.getElementById('catalog-view').hidden && !!document.querySelector('#cat-fields label')`), 'catalog view');
  await pause(300);
  leftovers.catalog = await cdp.evaluate(LEFTOVERS);
  for (const name of ['eye', 'power']) { await route(name); leftovers[name] = await cdp.evaluate(LEFTOVERS); }
  const left = Object.entries(leftovers).filter(([, v]) => v.length);
  assert.deepEqual(left, [], 'English interface text left in Korean mode');

  // 5. The choice is kept after a reload.
  await open('#/channel');
  assert.equal(await cdp.evaluate('document.documentElement.lang'), 'ko');
  assert.match(await tab('channel'), /손실 & 채널/);

  // 6. Phone width in Korean: no horizontal page overflow on any module.
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await cdp.call('Emulation.setTouchEmulationEnabled', {enabled: true, maxTouchPoints: 5});
  await open('#/impedance');
  const overflow = {};
  // The hand-off panel of a width search on a phone, in Korean.
  await cdp.evaluate(`document.getElementById('design').click()`);
  await until(() => cdp.evaluate(`!document.getElementById('handoff').hidden`), 'hand-off shown', 10000);
  assert.match(await text('handoff'), /컴퓨터에서 실행하세요\.[\s\S]*sipi run FILE --output result\.json/);
  overflow.handoff = await cdp.evaluate('document.scrollingElement.scrollWidth - innerWidth');
  assert.deepEqual(await cdp.evaluate(LEFTOVERS), [], 'hand-off in Korean');
  for (const name of ['impedance', 'channel', 'eye', 'power']) {
    await route(name);
    overflow[name] = await cdp.evaluate('document.scrollingElement.scrollWidth - innerWidth');
  }
  assert.ok(Object.values(overflow).every(v => v <= 0), 'no horizontal overflow at 390 px: ' + JSON.stringify(overflow));
  assert.ok(await cdp.evaluate(`(() => { const r = document.getElementById('lang-toggle').getBoundingClientRect(); return r.width > 0 && r.right <= innerWidth; })()`), 'toggle visible at 390 px');

  // 7. A Korean browser without a stored choice starts in Korean.
  await cdp.call('Emulation.setTouchEmulationEnabled', {enabled: false});
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  await cdp.evaluate(`localStorage.removeItem('sipi-lang') || true`);
  await language('ko-KR,ko');
  await open('#/impedance');
  assert.equal(await cdp.evaluate('navigator.language'), 'ko-KR');
  assert.equal(await cdp.evaluate('document.documentElement.lang'), 'ko');
  assert.equal(await cdp.evaluate(`localStorage.getItem('sipi-lang')`), null, 'the browser language is not stored as a choice');

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, checks: 7, overflow}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true});
}
