import {timedWait} from './waits.mjs';
// Real-browser check of the interface language (English / Korean) on a staged workspace.
//   node workbench/tests/i18n-browser.mjs STAGED_DIR
// Covers: English by default for an English browser; the toggle switches to Korean and the
// choice is stored and kept after a reload; a Korean browser starts in Korean; numbers and
// units of a result are unchanged; switching back restores the exact English page; no
// visible English interface text is left in Korean mode on modules 1 and 2; no horizontal
// page overflow at 390 px in Korean; the accessible names of the language toggle and the
// preset buttons contain their visible text (WCAG 2.5.3), and the workbench page's header
// link has 4.5:1 contrast. Time budget: about 1 min.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-i18n-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 120000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 120000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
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
  const server = spawn(process.env.SIPI_PYTHON || 'python', ['-u', staticServer, '0', '--bind', '127.0.0.1', '--directory', staged], {stdio: ['ignore', 'pipe', 'pipe']});
  owned.push(server); let log = ''; server.stdout.on('data', d => log += d); server.stderr.on('data', d => log += d);
  const origin = await until(() => log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0], 'server launch', 30000);
  const chrome = process.env.CHROME || spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'}).stdout?.trim().split('\n')[0];
  assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--lang=en-US', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: pageEvents({errors, remote})});
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  const language = async acceptLanguage => {
    const {userAgent} = await cdp.call('Browser.getVersion');
    await cdp.call('Emulation.setUserAgentOverride', {userAgent, acceptLanguage});
  };
  let loads = 0;
  const open = async hash => {
    await cdp.call('Page.navigate', {url: origin + 'sipi.html?load=' + (++loads) + hash});
    await until(() => cdp.callFunction(function (loads) { return document.readyState === "complete" && location.search === '?load=' + loads && !!document.getElementById("inputs") && !!document.getElementById('ch-line-run') && document.getElementById('project-bar').hidden === false; }, loads), 'shell mounted');
    await pause(300);
  };
  const text = id => cdp.callFunction(function (id) { return document.getElementById(id).textContent; }, id);
  const tab = route => cdp.callFunction(function (route) { return document.querySelector('.module-tabs a[data-route=' + route + ']').textContent; }, route);
  const toggle = async () => { await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(200); };
  const route = async name => { await cdp.callFunction(function (name) { return location.hash = '#/' + name; }, name); await until(() => cdp.callFunction(function (name) { return !document.querySelector('#routes > section[data-route=' + name + ']').hidden; }, name), 'route ' + name, 5000); await pause(100); };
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

  // 8. Label in name (WCAG 2.5.3): the accessible name the browser computes for the language
  // toggle and the preset buttons contains their visible text, in both languages; and the
  // header link of the full workbench page (index.html) is readable on its dark bar.
  // Step 5 added a catalog design; the preset buttons belong to the guided pair form.
  await cdp.call('DOM.enable'); await cdp.call('Accessibility.enable');
  await cdp.evaluate(`(() => { const s = document.getElementById('design-select'); s.value = s.options[0].value; s.dispatchEvent(new Event('change')); return true; })()`);
  await until(() => cdp.evaluate(`!document.querySelector('[data-preset]').closest('[hidden]')`), 'guided pair form shown');
  const words = value => value.toLocaleLowerCase().replace(/[^\p{L}\p{N}.]+/gu, ' ').trim().split(/\s+/).filter(Boolean);
  const labelInName = async (selector, label) => {
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeIds} = await cdp.call('DOM.querySelectorAll', {nodeId: root.nodeId, selector});
    assert.ok(nodeIds.length > 0, 'found ' + selector);
    for (const [index, nodeId] of nodeIds.entries()) {
      const {nodes} = await cdp.call('Accessibility.getPartialAXTree', {nodeId, fetchRelatives: false});
      assert.equal(nodes[0]?.ignored, false, `${label}: ${selector} is exposed to assistive technology`);
      const name = nodes[0]?.name?.value ?? '';
      const visible = await cdp.callFunction(function (selector, index) { return document.querySelectorAll(selector)[index].innerText; }, selector, index);
      const nameWords = words(name);
      for (const word of words(visible)) assert.ok(nameWords.includes(word), `${label}: "${word}" of the visible text is in the accessible name "${name}"`);
    }
  };
  for (const language of ['ko', 'en']) {
    if (await cdp.evaluate('document.documentElement.lang') !== language) await toggle();
    assert.equal(await cdp.evaluate('document.documentElement.lang'), language);
    await labelInName('#lang-toggle', 'language toggle (' + language + ')');
    await labelInName('[data-preset]', 'preset buttons (' + language + ')');
  }
  await cdp.call('Page.navigate', {url: origin + 'index.html'});
  await until(() => cdp.evaluate(`document.readyState === 'complete' && !!document.querySelector('.top-actions a')`), 'full workbench page', 30000);
  const ratio = await cdp.evaluate(`(() => {
    const rgb = c => c.match(/[\\d.]+/g).slice(0, 3).map(Number);
    const lum = c => { const [r, g, b] = rgb(c).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
    const a = lum(getComputedStyle(document.querySelector('.top-actions a')).color), b = lum(getComputedStyle(document.querySelector('.topbar')).backgroundColor);
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  })()`);
  assert.ok(ratio >= 4.5, 'header link contrast on the workbench page: ' + ratio.toFixed(2));

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({staged, checks: 8, overflow}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5});
}
