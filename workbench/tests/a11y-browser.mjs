import {timedWait} from './waits.mjs';
// Real-browser accessibility check of a staged workspace, from computed styles; no
// accessibility package is required.
//   node workbench/tests/a11y-browser.mjs STAGED_DIR
// Covers, on sipi.html (#/impedance, #/channel, #/eye, #/power in English and Korean),
// index.html and saved.html at 1280 x 900: every visible text has WCAG 1.4.3 AA contrast
// with the background behind it (4.5:1, 3:1 for large text; disabled controls and text
// hidden from assistive technology are exempt, as in WCAG); exactly one visible main
// landmark that is not inside another landmark; exactly one visible level-1 heading.
// Time budget: about 1 min.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const staged = resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-a11y-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 120000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 120000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
// The audit of the current page view. Contrast: each visible text node against the first
// ancestor with an opaque background colour (a translucent one is blended over it); a
// background image under the text is reported, not guessed. Landmarks follow the HTML-ARIA
// mapping: header and footer are landmarks only outside article, aside, main, nav and
// section; a section or form only with an accessible name.
const AUDIT = `(() => {
  const rgba = c => { const v = (c.match(/[\\d.]+/g) || []).map(Number); return v.length >= 3 ? [v[0], v[1], v[2], v.length > 3 ? v[3] : 1] : null; };
  const over = (top, under) => [0, 1, 2].map(i => top[i] * top[3] + under[i] * (1 - top[3])).concat(1);
  const lum = c => { const [r, g, b] = c.slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const shown = el => { for (let e = el; e; e = e.parentElement) { const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) === 0) return false; } return el.getClientRects().length > 0; };
  const background = el => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage && s.backgroundImage !== 'none') return {image: true};
      const c = rgba(s.backgroundColor);
      if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; }
    }
    let base = [255, 255, 255, 1];
    for (const c of layers.reverse()) base = over(c, base);
    return {color: base};
  };
  const contrast = [], images = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const el = n.parentElement, text = n.data.trim();
    if (!el || !text || !/[\\p{L}\\p{N}]/u.test(text)) continue;
    if (el.closest('[aria-hidden="true"], script, style, noscript, template, :disabled, [aria-disabled="true"], option') || !shown(el)) continue;
    const s = getComputedStyle(el), fg = rgba(s.color), bg = background(el);
    if (bg.image) { images.add(text.slice(0, 40)); continue; }
    const size = parseFloat(s.fontSize), bold = Number(s.fontWeight) >= 700;
    const large = size >= 24 || (bold && size >= 18.66);
    const r = ratio(fg[3] < 1 ? over(fg, bg.color) : fg, bg.color);
    if (r < (large ? 3 : 4.5)) contrast.push({text: text.slice(0, 40), ratio: Math.round(r * 100) / 100, color: s.color, background: 'rgb(' + bg.color.slice(0, 3).map(Math.round).join(', ') + ')', tag: el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\\s+/).join('.') : '')});
  }
  const named = e => e.hasAttribute('aria-label') || e.hasAttribute('aria-labelledby');
  const landmark = e => {
    const tag = e.tagName.toLowerCase(), role = e.getAttribute('role');
    if (role) return ['banner', 'navigation', 'complementary', 'contentinfo', 'main', 'search'].includes(role) || ((role === 'region' || role === 'form') && named(e));
    if (tag === 'header' || tag === 'footer') return !e.parentElement.closest('article, aside, main, nav, section');
    if (tag === 'section' || tag === 'form') return named(e);
    return ['nav', 'aside', 'main', 'search'].includes(tag);
  };
  const mains = [...document.querySelectorAll('main, [role="main"]')].filter(shown);
  const nested = mains.filter(m => { for (let e = m.parentElement; e && e !== document.body; e = e.parentElement) if (landmark(e)) return true; return false; }).length;
  const h1 = [...document.querySelectorAll('h1, [role="heading"][aria-level="1"]')].filter(shown).map(e => e.textContent.trim());
  return {contrast, images: [...images], mains: mains.length, nested, h1};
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

  const results = {};
  const record = async label => { results[label] = await cdp.evaluate(AUDIT); };
  // 1. The shell: four modules, English then Korean.
  await cdp.call('Page.navigate', {url: origin + 'sipi.html#/impedance'});
  await until(() => cdp.evaluate(`document.readyState === 'complete' && !!document.getElementById('inputs') && document.getElementById('project-bar').hidden === false`), 'shell mounted');
  await pause(300);
  const route = async name => {
    await cdp.callFunction(function (name) { return location.hash = '#/' + name; }, name);
    await until(() => cdp.callFunction(function (name) { return !document.querySelector('#routes > section[data-route=' + name + ']').hidden; }, name), 'route ' + name, 5000);
    await pause(150);
  };
  for (const language of ['en', 'ko']) {
    if (await cdp.evaluate('document.documentElement.lang') !== language) { await cdp.evaluate(`document.getElementById('lang-toggle').click()`); await pause(200); }
    assert.equal(await cdp.evaluate('document.documentElement.lang'), language);
    for (const name of ['impedance', 'channel', 'eye', 'power']) { await route(name); await record(`sipi.html#/${name} (${language})`); }
  }
  // 2. The full workbench page and the saved-analysis page.
  for (const [page, ready] of [['index.html', '.top-actions a'], ['saved.html', '.top-actions a']]) {
    await cdp.call('Page.navigate', {url: origin + page});
    await until(() => cdp.callFunction(function (ready) { return document.readyState === 'complete' && !!document.querySelector(ready); }, ready), page, 30000);
    await pause(300);
    await record(page);
  }

  const failures = [];
  for (const [label, r] of Object.entries(results)) {
    for (const c of r.contrast) failures.push(`${label}: contrast ${c.ratio} for "${c.text}" (${c.tag}, ${c.color} on ${c.background})`);
    if (r.mains !== 1) failures.push(`${label}: ${r.mains} visible main landmarks`);
    if (r.nested) failures.push(`${label}: main inside another landmark`);
    if (r.h1.length !== 1) failures.push(`${label}: ${r.h1.length} visible level-1 headings ${JSON.stringify(r.h1)}`);
  }
  assert.deepEqual(failures, [], 'accessibility findings:\n' + failures.join('\n'));
  assert.deepEqual(remote, [], 'no requests leave the local origin');
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  const images = [...new Set(Object.values(results).flatMap(r => r.images))];
  console.log(JSON.stringify({staged, checks: 3, views: Object.keys(results).length, text_on_images: images}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5});
}
