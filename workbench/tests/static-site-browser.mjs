import {timedWait} from './waits.mjs';
// Real-browser check of a site built by workbench/packaging/static_site.py.
//   node workbench/tests/static-site-browser.mjs SITE_DIR
// Covers: the entry forwards to the versioned app with its route; no Content-Security-
// Policy violations in the page or Worker; a calculation from the versioned engine path
// with the pinned manifest; each engine file fetched once per engine load and nothing
// else; tampered copies refused (a script failing its integrity, an edited manifest,
// an edited runtime file); no request leaves the origin.
import {spawn, spawnSync} from 'node:child_process';
import {cp, mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const site = resolve(process.argv[2] || '.validation/site');
const report = JSON.parse(await readFile(join(site, 'build-report.json'), 'utf8'));
const work = await mkdtemp(join(tmpdir(), 'sipi-site-'));
const owned = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 180000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 180000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
// A poll right after Page.navigate can reach the old document as it is torn down; that counts as "not yet".
const afterNavigation = poll => poll().catch(e => {
  if (/Inspected target navigated or closed/.test(e.message)) return false;
  throw e;
});
const chrome = process.env.CHROME || spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'}).stdout?.trim().split('\n')[0];
assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');

// One browser and static server per site directory; records requests, CSP reports and errors.
async function session(root) {
  const server = spawn(process.env.SIPI_PYTHON || 'python', ['-u', staticServer, '0', '--bind', '127.0.0.1', '--directory', root], {stdio: ['ignore', 'pipe', 'pipe']});
  owned.push(server); let log = ''; server.stdout.on('data', d => log += d); server.stderr.on('data', d => log += d);
  const origin = await until(() => log.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0], 'server launch', 30000);
  const profile = await mkdtemp(join(work, 'profile-'));
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port', 30000);
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target', 30000);
  const seen = {requests: [], csp: [], errors: [], console: []};
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: ({method, params}, cdp) => {
    if (method === 'Target.attachedToTarget') {
      (async () => { for (const m of ['Network.enable', 'Runtime.enable', 'Log.enable']) await cdp.call(m, {}, params.sessionId); await cdp.call('Runtime.runIfWaitingForDebugger', {}, params.sessionId); })().catch(() => {});
    } else if (method === 'Network.requestWillBeSent') seen.requests.push(params.request.url);
    else if (method === 'Log.entryAdded') { const text = params.entry.text; seen.console.push(text); if (/Content Security Policy|Content-Security-Policy/i.test(text)) seen.csp.push(text); }
    else if (method === 'Runtime.consoleAPICalled') { const text = params.args.map(a => a.value ?? a.description).join(' '); seen.console.push(text); if (/Content Security Policy/i.test(text)) seen.csp.push(text); }
    else if (method === 'Runtime.exceptionThrown') seen.errors.push(params.exceptionDetails.exception?.description ?? params.exceptionDetails.text);
  }});
  const {call, evaluate, callFunction} = cdp;
  for (const m of ['Runtime.enable', 'Page.enable', 'Network.enable', 'Log.enable']) await call(m);
  await call('Target.setAutoAttach', {autoAttach: true, waitForDebuggerOnStart: true, flatten: true});
  return {origin, seen, call, evaluate, callFunction};
}
const app = `app/${report.app_id}/`, engine = `engine/${report.engine_id}/`;
async function tampered(name, change) {
  const root = await mkdtemp(join(work, name + '-'));
  await cp(site, root, {recursive: true});
  await change(root);
  return root;
}
async function calculate(s) {
  await until(() => s.evaluate(`!!document.getElementById('calculate') && !document.getElementById('project-bar').hidden`), 'shell ready', 60000);
  await s.evaluate(`document.getElementById('calculate').click() || true`);
  return until(() => s.evaluate(`(() => { const r = document.getElementById('result'), st = document.getElementById('status'); return !r.hidden ? 'ok' : st.classList.contains('error') ? 'error: ' + st.textContent : ''; })()`), 'calculation');
}
try {
  // 1–4. The built site.
  const s = await session(site);
  await s.call('Page.navigate', {url: s.origin + '#/channel'});
  await until(() => s.callFunction(function (app) { return location.pathname.endsWith('/' + app + 'sipi.html') && location.hash === '#/channel'; }, app), 'entry forwards with the route', 30000);
  await until(() => s.evaluate(`!document.querySelector('section[data-route=channel]').hidden`), 'route shown', 30000);
  await s.evaluate(`location.hash = '#/impedance'`);
  assert.equal(await calculate(s), 'ok');
  await s.evaluate(`document.getElementById('engine-chip').click() || true`);
  assert.ok((await s.evaluate(`document.getElementById('engine-details').textContent`)).includes(report.manifest_sha256), 'pinned manifest beside results');
  const local = s.seen.requests.filter(u => u.startsWith(s.origin)).map(u => u.slice(s.origin.length).replace(/[?#].*$/, ''));
  const enginePaths = local.filter(p => p.startsWith(engine));
  const listed = JSON.parse(await readFile(join(site, engine, 'runtime-manifest.json'), 'utf8')).files;
  const counts = Object.fromEntries(Object.keys(listed).map(n => [n, enginePaths.filter(p => p === engine + n).length]));
  assert.deepEqual(Object.entries(counts).filter(([, c]) => c !== 1), [], 'each listed engine file fetched exactly once');
  assert.equal(enginePaths.filter(p => p === engine + 'runtime-manifest.json').length, 1);
  // favicon.ico is requested by the browser itself during navigation; pages declare an empty icon.
  assert.deepEqual(local.filter(p => !(p === '' || p === 'favicon.ico' || p.startsWith(app) || p.startsWith(engine))), [], 'only the entry, the app and the engine paths');
  assert.deepEqual(enginePaths.filter(p => !(p.slice(engine.length) in listed) && p !== engine + 'runtime-manifest.json'), [], 'no unlisted engine request');
  assert.deepEqual(s.seen.csp, [], 'no CSP violation in the page or Worker');
  assert.deepEqual(s.seen.errors, []);
  assert.deepEqual(s.seen.requests.filter(u => /^https?:/.test(u) && !u.startsWith(s.origin)), [], 'no request leaves the origin');

  // The default web entry opens the illustrated library. Keep the existing pair and
  // reuse the catalog design (including its edits) when entering from another language.
  await s.evaluate(`const label = document.getElementById('design-label'); label.value = 'Saved pair'; label.dispatchEvent(new Event('change'))`);
  await until(() => s.evaluate(`(async () => (await (await (await import('./workspace.js')).openStore()).load())?.designs[0].label === 'Saved pair')()`), 'pair persisted');
  await s.call('Page.navigate', {url: s.origin + '?lang=ko'});
  await until(() => afterNavigation(() => s.evaluate(`document.documentElement?.lang === 'ko' && document.querySelector('.section-library')?.open && document.querySelector('#cat-template')?.options.length === 76 && document.querySelector('#project-bar')?.hidden === false`)), 'Korean catalog entry');
  assert.deepEqual(await s.evaluate(`Array.from(document.querySelector('#design-select').options, o => o.textContent)`), ['Saved pair', 'Design 2']);
  await s.evaluate(`document.querySelector('#design-label').value = 'Catalog board'; document.querySelector('#design-label').dispatchEvent(new Event('change'))`);
  await until(() => s.evaluate(`(async () => (await (await (await import('./workspace.js')).openStore()).load())?.designs[1]?.label === 'Catalog board')()`), 'catalog persisted');
  await s.call('Page.navigate', {url: s.origin + '?lang=en'});
  await until(() => afterNavigation(() => s.evaluate(`document.documentElement?.lang === 'en' && document.querySelector('#design-label')?.value === 'Catalog board' && document.querySelector('.section-library')?.open`)), 'English catalog revisit');
  assert.equal(await s.evaluate(`document.querySelector('#design-select').options.length`), 2);

  // 5a. A script that fails its integrity does not run: the shell never mounts.
  const scriptSite = await tampered('script', async root => {
    const file = join(root, app, 'jobs.js'); await writeFile(file, (await readFile(file, 'utf8')) + '\n// changed\n');
  });
  const t1 = await session(scriptSite);
  await t1.call('Page.navigate', {url: t1.origin + app + 'sipi.html'});
  await pause(4000);
  assert.equal(await t1.evaluate(`document.getElementById('project-bar').hidden`), true, 'a changed module is blocked');
  assert.ok(t1.seen.console.some(t => /integrity/i.test(t)), 'the browser reports the integrity failure');

  // 5b. An edited engine manifest is refused before any listed file is fetched.
  const manifestSite = await tampered('manifest', async root => {
    const file = join(root, engine, 'runtime-manifest.json'); await writeFile(file, (await readFile(file, 'utf8')) + ' ');
  });
  const t2 = await session(manifestSite);
  await t2.call('Page.navigate', {url: t2.origin + app + 'sipi.html'});
  assert.match(await calculate(t2), /^error: .*manifest does not match the expected SHA-256/);
  assert.deepEqual(t2.seen.requests.filter(u => u.includes('/' + engine + 'runtime/')), [], 'nothing listed was fetched');

  // 5c. An edited runtime file fails its hash and is never loaded.
  const runtimeSite = await tampered('runtime', async root => {
    const file = join(root, engine, 'runtime/pyodide.asm.js'); await writeFile(file, (await readFile(file, 'utf8')) + '\n;');
  });
  const t3 = await session(runtimeSite);
  await t3.call('Page.navigate', {url: t3.origin + app + 'sipi.html'});
  assert.match(await calculate(t3), /^error: .*integrity mismatch: runtime\/pyodide\.asm\.js/);
  console.log(JSON.stringify({site, app_id: report.app_id, engine_id: report.engine_id, engine_files: Object.keys(listed).length, catalogEntry: true, checks: 6}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(500); await rm(work, {recursive: true, force: true, maxRetries: 5});
}
