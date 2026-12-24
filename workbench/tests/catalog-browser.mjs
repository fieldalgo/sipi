import {timedWait} from './waits.mjs';
// Real-browser check of the "any cross-section" catalog view on a staged browser workspace.
//   node workbench/tests/catalog-browser.mjs STAGED_DIR
//   SIPI_PYTHON=/path/to/installed/python node workbench/tests/catalog-browser.mjs --installed
// Covers: the catalog lists every registered template; every template's starting values
// build a valid editable document; generated fields per template; calculate with the
// right impedance label; geometry check; out-of-date marking; save as version 2 and
// reopen; automatic boxes resolved on save; a project mixing a guided pair and a catalog
// design exported and reopened.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, pageEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const installed = process.argv[2] === '--installed';
const staged = installed ? null : resolve(process.argv[2] || '.validation/sipi-web');
const profile = await mkdtemp(join(tmpdir(), 'sipi-catalog-'));
const files = await mkdtemp(join(tmpdir(), 'sipi-catalog-files-'));
const owned = [], errors = [], remote = [];
const pause = ms => new Promise(r => setTimeout(r, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 180000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 180000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await pause(150); }
  throw new Error('Timed out: ' + label);
}
try {
  const args = installed ? ['-u', '-m', 'sipi', 'gui', '--no-browser'] : ['-u', staticServer, '0', '--bind', '127.0.0.1', '--directory', staged];
  const server = spawn(process.env.SIPI_PYTHON || 'python', args, {cwd: profile, stdio: ['ignore', 'pipe', 'pipe']});
  owned.push(server); let log = ''; server.stdout.on('data', d => log += d); server.stderr.on('data', d => log += d);
  const urlPattern = installed ? /http:\/\/127\.0\.0\.1:\d+\/#token=[\w-]+/ : /http:\/\/127\.0\.0\.1:\d+\//;
  const launch = new URL(await until(() => log.match(urlPattern)?.[0], 'server launch'));
  launch.pathname = '/sipi.html';
  const chrome = process.env.CHROME || spawnSync('which', ['chromium', 'google-chrome', 'chromium-browser'], {encoding: 'utf8'}).stdout?.trim().split('\n')[0];
  assert.ok(chrome, 'Chrome/Chromium is required (set CHROME)');
  owned.push(spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: 'ignore', env: chromiumEnv()}));
  const port = await until(async () => { try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; } catch { return null; } }, 'browser port');
  const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'), 'page target');
  const cdp = await connect(target.webSocketDebuggerUrl, {onEvent: pageEvents({errors, remote, acceptDialogs: true})});
  await cdp.call('Runtime.enable'); await cdp.call('Page.enable'); await cdp.call('Network.enable'); await cdp.call('DOM.enable');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  await cdp.call('Page.navigate', {url: launch.href});
  await until(() => cdp.evaluate(`document.getElementById('project-bar')?.hidden === false`), 'workspace ready');
  // Capture the exact Blob passed to the download anchor. The installed server's
  // connect-src policy deliberately excludes fetching a blob: URL.
  await cdp.evaluate(`(() => {
    const blobs = new Map(), create = URL.createObjectURL.bind(URL), click = HTMLAnchorElement.prototype.click;
    window.downloads = [];
    URL.createObjectURL = blob => { const url = create(blob); blobs.set(url, blob); return url; };
    HTMLAnchorElement.prototype.click = function () {
      if (!this.download) return click.call(this);
      window.downloads.push(blobs.get(this.href).text());
      blobs.delete(this.href);
    };
  })()`);
  const q = (selector, read) => cdp.query(selector, read);
  const click = selector => cdp.callFunction(function (selector) { return document.querySelector(selector).click() || true; }, selector);
  const status = () => q('#cat-status', el => el.textContent);
  const field = (name, value) => cdp.callFunction(function (name, value) { const i = document.querySelector(`label[data-parameter=${name}] input[type=number]`); i.value = value; i.dispatchEvent(new Event('input', {bubbles: true})); return true; }, name, value);
  const choose = async (family, arrangement, template) => {
    if (!await q('.section-library', el => el.open)) await click('.section-library summary');
    await click(`[data-family="${family}"]`);
    await click(`[data-arrangement="${arrangement}"]`);
    await click(`.xs-card[data-template="${template}"]`);
  };
  let readDownloads = 0;
  const nextDownload = async () => {
    const index = readDownloads++;
    await until(() => cdp.callFunction(function (i) { return window.downloads.length > i; }, index), 'saved JSON');
    return JSON.parse(await cdp.callFunction(function (i) { return window.downloads[i]; }, index));
  };
  const setFile = async (selector, name, text) => {
    const path = join(files, name); await writeFile(path, text);
    const {root} = await cdp.call('DOM.getDocument', {depth: 0});
    const {nodeId} = await cdp.call('DOM.querySelector', {nodeId: root.nodeId, selector});
    await cdp.call('DOM.setFileInputFiles', {nodeId, files: [path]});
    await cdp.callFunction(function (selector) { return document.querySelector(selector).dispatchEvent(new Event('change')) || true; }, selector);
  };

  // 1. Every registered template is offered and its starting values build a valid document.
  const engineCheck = await cdp.evaluate(`(async () => { const {BrowserTransport} = await import('./browser-transport.js'); const c = await import('./catalog.js');
    const browser = document.documentElement.dataset.runtime === 'browser';
    const t = browser ? new BrowserTransport() : new (await import('./transport.js')).LocalTransport(); try { const cat = await t.run({action: 'catalog'}); const bad = []; const {dimensionDrawing} = await import('./dimension-drawing.js'); const {describeSection} = await import('./section-library.js');
      for (const e of cat.templates) { try {
        const drawing = dimensionDrawing(describeSection(e.template), e.parameters);
        for (const p of e.parameters) if (!drawing.guides.has(p.name)) bad.push([e.template, p.name]);
        const r = await t.run(c.catalogRequest(c.newState(e), e, 'catalog-document')); if (r.schema !== 'sipi.template-section/2') bad.push([e.template, r.schema]); } catch (err) { bad.push([e.template, err.message]); } }
      return {count: cat.templates.length, forms: cat.templates.filter(e => e.form).length, bad}; } finally { if (browser) await t.close(); } })()`);
  assert.deepEqual(engineCheck.bad, [], 'starting values must build every registered template');
  assert.ok(engineCheck.count > engineCheck.forms, `catalog ${engineCheck.count} beyond the ${engineCheck.forms} guided forms`);

  // 2. Add a catalog design: the catalog view replaces the guided pair view.
  await click('#design-new-catalog');
  await until(() => q('#cat-form', el => !el.hidden), 'catalog form');
  assert.equal(await q('#catalog-view', el => el.hidden), false); assert.equal(await q('#pair-view', el => el.hidden), true);
  assert.equal(await cdp.evaluate(`document.querySelectorAll('main').length`), 1, 'one main landmark');
  assert.equal(await q('#cat-template', el => el.options.length), engineCheck.count);
  assert.deepEqual(await cdp.evaluate(`[...document.getElementById('design-select').options].map(o => o.textContent)`), ['Design 1', 'Design 2']);

  // Opening geometry, including after an invalid edit, never requires an impedance solve.
  const openGeometry = async () => {
    assert.ok(await q('#cat-view-toggle', el => !el.hidden && !el.disabled));
    await click('#cat-view-toggle');
    await until(() => q('#cat-resolved', el => !el.hidden), 'current geometry is visible');
    return q('#cat-drawing .cat-copper', el => el.getAttribute('points'));
  };
  const originalTrace = await openGeometry();
  await field('width', '-1');
  await click('#cat-view-toggle');
  await until(() => q('#cat-status', el => el.classList.contains('error')), 'invalid geometry rejected');
  assert.ok(await q('#cat-resolved', el => el.hidden), 'an invalid edit cannot show the earlier geometry');
  await field('width', '0.51');
  assert.notEqual(await openGeometry(), originalTrace, 'engine trace reflects the changed width');
  assert.ok(await q('#cat-result', el => el.hidden), 'preview leaves impedance unsolved');
  await field('width', '0.3');
  assert.equal(await openGeometry(), originalTrace);
  await click('#cat-view-toggle');

  // Explore the actual cards, including every family and signal arrangement.
  const illustrated = await cdp.evaluate(`(() => {
    const found = [];
    for (const family of document.querySelectorAll('.xs-families button')) {
      family.click();
      for (const arrangement of document.querySelectorAll('.xs-signals button')) {
        arrangement.click();
        for (const card of document.querySelectorAll('.xs-card')) {
          if (!card.querySelector('svg .xs-trace')) throw Error(card.dataset.template);
          found.push(card.dataset.template);
        }
      }
    }
    return found;
  })()`);
  assert.equal(illustrated.length, engineCheck.count);
  assert.equal(new Set(illustrated).size, engineCheck.count);
  assert.equal(await q('#cat-template', el => el.value), 'coupled_microstrip', 'browsing never changes the design');

  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: false});
  await click('#lang-toggle');
  await until(() => q('.xs-rail h3', el => el.textContent === '구조 계열'), 'translated family filters');
  assert.ok(await q('.section-library', el => el.scrollWidth <= el.clientWidth), 'library fits a narrow viewport');
  assert.ok(await q('.xs-cards', el => el.scrollWidth <= el.clientWidth), 'cards fit a narrow viewport');
  await click('#lang-toggle');
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});

  // 3. Calculate the default pair, then an unequal pair with regenerated fields.
  const width = 'label[data-parameter=width]';
  await click(width + ' [data-direction=Increase]');
  assert.equal(await q(width + ' input', el => el.value), '0.31');
  await click(width + ' [data-direction=Decrease]');
  assert.equal(await q(width + ' input', el => el.value), '0.3');
  assert.equal(await q('#cat-dimension-symbol', el => el.textContent), 'W');
  assert.equal(await q('#cat-dimension-value', el => el.textContent), '0.3 mm');
  await cdp.evaluate(`document.querySelector('#cat-topology [data-dimension="gap"] text').dispatchEvent(new MouseEvent('click', {bubbles:true})); true`);
  assert.equal(await cdp.evaluate('document.activeElement.id'), 'cat-param-gap');
  assert.equal(await q('#cat-dimension-symbol', el => el.textContent), 'S');
  await click('#cat-calculate');
  await until(async () => /Impedance calculated/.test(await status()), 'catalog calculation');
  assert.match(await q('#cat-metrics', el => el.textContent), /Differential impedance.*Common impedance/);
  const bounds = () => cdp.evaluate(`['.cat-sheet', '.cat-output', '.cat-inspector', '#cat-view-toggle'].map(selector => {
    const {left, top, width, height} = document.querySelector(selector).getBoundingClientRect();
    return [left + scrollX, top + scrollY, width, height];
  })`);
  for (const viewportWidth of [1280, 1024, 390, 320]) {
    await cdp.call('Emulation.setDeviceMetricsOverride', {width: viewportWidth, height: 900, deviceScaleFactor: 1, mobile: false});
    const before = await bounds();
    await click('#cat-view-toggle');
    assert.ok(await q('#cat-drawing', el => el.getBoundingClientRect().height > 0));
    assert.deepEqual(await bounds(), before, 'resolved geometry keeps the workspace in place at ' + viewportWidth);
    await click('#cat-view-toggle');
    assert.ok(await q('#cat-topology svg', el => el.getBoundingClientRect().width > 0));
    assert.deepEqual(await bounds(), before, 'schematic restores the same workspace');
  }
  await cdp.call('Emulation.setDeviceMetricsOverride', {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  await click('[data-family="microstrip"]'); await click('[data-arrangement="Equal-width pair"]');
  await cdp.evaluate(`document.querySelector('.xs-card[data-template="coupled_microstrip"]').focus()`);
  await cdp.call('Input.dispatchKeyEvent', {type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, text: '\r'});
  await cdp.call('Input.dispatchKeyEvent', {type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13});
  assert.equal(await q('.section-library', el => el.open), true, 'selecting a card leaves the library open');
  assert.equal(await q('#cat-result', el => el.hidden), false, 'choosing the same drawing preserves a result');
  await choose('stripline', 'Single trace', 'stripline');
  assert.equal(await q('.section-library', el => el.open), true);
  const nextStrip = '.xs-card[data-template="offset_stripline"]';
  await q(nextStrip, el => { el.focus(); return true; });
  await cdp.call('Input.dispatchKeyEvent', {type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, text: '\r'});
  await cdp.call('Input.dispatchKeyEvent', {type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13});
  assert.equal(await q('#cat-template', el => el.value), 'offset_stripline');
  assert.ok(await q(nextStrip, el => el === document.activeElement && el.getAttribute('aria-pressed') === 'true'));
  assert.equal(await q('.section-library', el => el.open), true);
  await click('.section-library summary');
  assert.equal(await q('.section-library', el => el.open), false, 'manual collapse still works');
  await choose('microstrip', 'Independent widths', 'asymmetric_coupled_layered_microstrip');
  const names = await cdp.evaluate(`[...document.querySelectorAll('label[data-parameter]')].map(l => l.dataset.parameter)`);
  assert.ok(['left_width', 'right_width', 'lower_height', 'upper_eps_r'].every(n => names.includes(n)), names.join());
  assert.equal(await q('#cat-result', el => el.hidden), true, 'a new template starts without a result');
  await click('#cat-calculate');
  await until(async () => /Impedance calculated/.test(await status()), 'unequal pair calculation');
  assert.match(await q('#cat-metrics', el => el.textContent), /Forward differential \(Ic = 0\)/);

  // 4. Editing marks the result out of date and blocks its export.
  await field('left_width', '0.32');
  assert.deepEqual(await cdp.evaluate(`({stale: document.getElementById('cat-result').classList.contains('stale'), note: !document.querySelector('#cat-result > .stale-note').hidden, exportDisabled: document.getElementById('cat-export').disabled})`),
    {stale: true, note: true, exportDisabled: true});

  // 5. Geometry check (no solve), then save with an automatic box: version 2 with the resolved box.
  await openGeometry();
  assert.equal(await q('label[data-parameter=box_width] input[type=checkbox]', el => el.checked), true, 'boxes start automatic');
  await click('#cat-save');
  const saved = await nextDownload();
  assert.equal(saved.schema, 'sipi.template-section/2'); assert.equal(saved.box_rule, 'v2');
  assert.equal(saved.template, 'asymmetric_coupled_layered_microstrip');
  assert.ok(saved.parameters.box_width > 0, 'automatic box resolved into the saved parameters');
  assert.equal(saved.parameters.left_width, 0.32 * 1e-3);

  // 6. Reopen it in the catalog view: exact values and version kept.
  await choose('microstrip', 'Single trace', 'microstrip');
  await setFile('#cat-file', 'unequal.json', JSON.stringify(saved));
  await until(async () => /Opened unequal\.json/.test(await status()), 'design reopened');
  assert.equal(await q('#cat-template', el => el.value), 'asymmetric_coupled_layered_microstrip');
  assert.equal(await q('label[data-parameter=left_width] input[type=number]', el => el.value), '0.32');
  await click('#cat-save');
  assert.deepEqual((await nextDownload()).parameters, saved.parameters, 'unedited values saved exactly');

  // 7. A project with a guided pair and a catalog design, exported and reopened.
  await click('#project-export');
  const project = await nextDownload();
  assert.deepEqual(project.designs.map(d => JSON.parse(d.source_text).template), ['coupled_microstrip', 'asymmetric_coupled_layered_microstrip']);
  await cdp.evaluate(`(() => { const s = document.getElementById('design-select'); s.value = s.options[0].value; s.dispatchEvent(new Event('change')); return true; })()`);
  await until(() => q('#catalog-view', el => el.hidden), 'guided view for a pair design');
  await click('#project-new');
  await setFile('#project-file', 'mixed.json', JSON.stringify(project));
  await until(() => cdp.evaluate(`document.getElementById('design-select').options.length === 2`), 'mixed project reopened');
  await cdp.evaluate(`(() => { const s = document.getElementById('design-select'); s.value = s.options[1].value; s.dispatchEvent(new Event('change')); return true; })()`);
  await until(() => q('#catalog-view', el => !el.hidden), 'catalog view for the catalog design');
  assert.equal(await q('label[data-parameter=left_width] input[type=number]', el => el.value), '0.32');

  assert.deepEqual(remote, [], 'no requests leave the local origin');
  // Replay the mesh diagnostic without a second expensive search. Keep the raw text
  // available in the history and never offer to apply a width that failed verification.
  const pointLimit = await cdp.evaluate(`(async () => {
    const {mountCatalog} = await import('./catalog.js');
    const {translateTree} = await import('./i18n.js');
    const root = document.createElement('div');
    const entry = {template: 'coupled_microstrip', quantity: 'z_diff', search_variables: ['width'], study_variables: ['width'],
      summary: '', parameters: [{name: 'width', kind: 'length', required: true}]};
    const raw = 'mesh point limit during refinement: more than 300000 points; check sizes / min_angle. SIPI: far_size 0.0004167 m';
    const transport = {async run(req) {
      if (req.action === 'catalog-document') return {parameters: req.parameters};
      throw Object.assign(new Error(raw), {history: [{parameter: 0.000459375, impedance: 99.817, stage: 'search'}]});
    }};
    await mountCatalog(root, {catalog: {templates: [entry]}, transport}).ensure();
    const result = root.querySelector('#cat-search-result');
    const settled = new Promise((resolve, reject) => {
      const observer = new MutationObserver(() => {
        if (result.hidden) return;
        observer.disconnect();
        clearTimeout(timer);
        resolve();
      });
      const timer = setTimeout(() => {
        observer.disconnect();
        reject(new Error('Mesh failure summary did not appear'));
      }, 5000);
      observer.observe(result, {attributes: true, attributeFilter: ['hidden']});
    });
    root.querySelector('#cat-search-form').dispatchEvent(new Event('submit', {cancelable: true}));
    await settled;
    translateTree(root);
    return {summary: root.querySelector('#cat-search-summary').textContent,
      hiddenWidth: root.querySelector('#cat-search-apply').hidden, collapsed: !result.querySelector('details').open,
      original: root.querySelector('#cat-search-history').textContent.startsWith(raw)};
  })()`);
  assert.deepEqual(pointLimit, {summary: '계산 격자가 300,000점 한도를 넘어 목표 임피던스에 맞는 선폭을 검증하지 못했습니다.',
    hiddenWidth: true, collapsed: true, original: true});
  assert.deepEqual(errors, [], 'no uncaught exceptions');
  console.log(JSON.stringify({runtime: installed ? 'installed' : 'browser', templates: engineCheck.count, illustrated: illustrated.length, guided: engineCheck.forms}));
} finally {
  for (const child of owned.reverse()) child.kill('SIGTERM');
  await pause(300); await rm(profile, {recursive: true, force: true, maxRetries: 5}); await rm(files, {recursive: true, force: true});
}
