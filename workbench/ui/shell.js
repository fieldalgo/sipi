import {LocalTransport} from './transport.js';
import {BrowserTransport} from './browser-transport.js';
import {EngineSession, constrainedDevice, currentDevice} from './jobs.js';
import {mountPairPreview, requestFromState, editableState} from './pair-preview.js';
import {mountCatalog, stateFromReply} from './catalog.js';
import {mountChannel, serialTransport, plot} from './channel.js';
import {mountEye} from './eye.js';
import {mountPower} from './power.js';
import {mountIrDrop} from './irdrop.js';
import {mountDecap} from './decap.js';
import {mountCom} from './com.js';
import {mountTdr} from './tdr.js';
import {formatSeconds, expectation, handoffLimitNote} from './cost.js';
import {startLanguage, t} from './i18n.js';
import {openStore, emptyWorkspace, activeDesign, savedDesignIds, withDesign, withState, withLabel, withoutDesign, nextLabel, exportProject, importProject} from './workspace.js';

const $ = id => document.getElementById(id);
const runtime = document.documentElement.dataset.runtime === 'browser' ? 'browser' : 'local';
const ROUTES = ['impedance', 'channel', 'eye', 'power'];
const TITLES = {impedance: 'Impedance & stackup', channel: 'Loss & channel', eye: 'Eye & signal quality', power: 'Power delivery'};
startLanguage();
const session = new EngineSession(runtime === 'browser' ? new BrowserTransport() : new LocalTransport(),
  {runtime, constrained: constrainedDevice(currentDevice()), onState: render});
let ticker = null, module = null, catalogView = null, pairMain = null, catalogRoot = null, activeKind = 'pair', store = null, ws = null, dirty = false, saveTimer = null, opening = '';

function routeOf(hash) {
  const name = /^#\/([a-z]+)/.exec(hash)?.[1];
  return ROUTES.includes(name) ? name : 'impedance';
}
function show() {
  const route = routeOf(location.hash);
  for (const section of document.querySelectorAll('#routes > section')) section.hidden = section.dataset.route !== route;
  for (const link of document.querySelectorAll('.module-tabs a')) {
    if (link.dataset.route === route) link.setAttribute('aria-current', 'page'); else link.removeAttribute('aria-current');
  }
  document.title = t(`SIPI · ${TITLES[route]}`);
}
const mb = bytes => (bytes / 1e6).toFixed(1);
const short = commit => commit ? String(commit).slice(0, 7) : null;
const STAGES = {manifest: 'reading the asset list', verify: 'verifying files', runtime: 'starting Python', packages: 'loading numerical packages', engine: 'loading the SIPI engine'};
const meshActions = new Set(['analyze', 'catalog-analyze', 'design', 'study']);
function renderMesh(state) {
  const panel = $('mesh-progress');
  panel.hidden = state.phase === 'idle' || !meshActions.has(state.action);
  if (panel.hidden) return;
  const mesh = state.mesh;
  const search = mesh?.evaluation === 'search' || mesh?.evaluation === 'root-search';
  const verify = mesh?.evaluation === 'refinement' || mesh?.evaluation === 'root';
  const label = verify ? 'Verifying width' : search || state.action === 'design' ? 'Searching for width' : 'Calculating impedance';
  if (panel.dataset.label !== label) {
    $('mesh-phase').textContent = label;
    panel.dataset.label = label;
  }
  $('mesh-points').textContent = mesh ? mesh.points.toLocaleString('en-US') : '—';
  const width = $('mesh-width');
  width.hidden = !((search || verify) && Number.isFinite(mesh?.parameter));
  if (!width.hidden) width.textContent = `Trial width · ${Number((mesh.parameter * 1000).toPrecision(9))} mm`;
  $('mesh-step').textContent = !mesh ? 'Preparing calculation…' : mesh.stage === 'field-solve' ? 'Solving the electric field…' : `Refining mesh · round ${mesh.iteration}`;
  $('mesh-warning').hidden = !(state.peakPoints > 300000);
}
$('mesh-cancel').addEventListener('click', () => session.cancel());
function render(state) {
  renderMesh(state);
  clearInterval(ticker); ticker = null;
  const status = $('job-status');
  const elapsed = () => state.started ? Math.round((Date.now() - state.started) / 1000) : 0;
  if (state.phase === 'loading') {
    const detail = state.stage === 'verify' && state.total ? ` ${mb(state.loaded)} / ${mb(state.total)} MB` : '';
    const text = () => `Loading the calculation engine: ${STAGES[state.stage] ?? 'starting'}${detail}… ${elapsed()} s${expectation(state.expected)}`;
    status.textContent = text(); ticker = setInterval(() => { status.textContent = text(); }, 1000);
  } else if (state.phase === 'calculating') {
    const text = () => `Calculating… ${elapsed()} s${expectation(state.expected)}`;
    status.textContent = text(); ticker = setInterval(() => { status.textContent = text(); }, 1000);
  } else if (state.last) {
    status.textContent = state.last.cancelled ? 'Calculation cancelled.' : `${state.last.ok ? 'Last calculation finished' : 'Last calculation failed'} in ${(state.last.ms / 1000).toFixed(1)} s.`;
  } else status.textContent = 'Ready.';
  document.body.dataset.phase = state.phase;
  const id = state.identity;
  const where = runtime === 'browser' ? 'in this browser' : 'on this computer';
  const parts = id ? [id.sipi && `SIPI ${id.sipi}`, short(id.engine_commit) && `engine ${short(id.engine_commit)}`].filter(Boolean) : [];
  $('engine-chip').textContent = parts.length ? `${parts.join(' · ')} · ${where}` : (runtime === 'browser' ? 'Engine: loads with the first calculation' : 'Engine: on this computer');
  $('engine-summary').textContent = parts.length ? `Results from ${parts.join(', ')}, calculated ${where}.` : '';
  const rows = id ? [['SIPI', id.sipi], ['Engine commit', id.engine_commit], ['Shared commit', id.shared_commit], ['Pyodide', id.pyodide],
    ['Asset manifest SHA-256', id.manifest_sha256], ['WebAssembly heap', id.wasm_heap_bytes ? `${mb(id.wasm_heap_bytes)} MB` : null],
    ['Build', id.build ? JSON.stringify(id.build) : null]].filter(([, v]) => v) : [];
  $('engine-details').replaceChildren(...rows.flatMap(([k, v]) => { const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = k; dd.textContent = v; return [dt, dd]; }));
  $('engine-where').textContent = runtime === 'browser'
    ? 'Calculations run in this browser with the same engine as the installed package. Files stay on this device.'
    : 'Calculations run on this computer through the local SIPI engine. Files stay on this device.';
  $('engine-load').hidden = runtime !== 'browser' || Boolean(id?.engine_commit) || state.phase !== 'idle';
  $('handoff').hidden = !state.handoff;
  const e = state.handoff ? state.expected : null;
  $('handoff-expected').hidden = !e;
  $('handoff-expected').textContent = e ? `Expected in this browser: about ${formatSeconds(e.seconds)} s, up to ${formatSeconds(e.upper)} s${e.estimated ? ' (estimate from the mesh size)' : ''}.${handoffLimitNote(e)}` : '';
  projectControls();
}
function download(name, text) {
  const url = URL.createObjectURL(new Blob([text], {type: 'application/json'}));
  const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
// Module 2 uses the active design's cross-section as built by the engine (no field solve).
async function currentCrossSection() {
  const design = activeDesign(ws);
  const request = activeKind === 'catalog' ? (await catalogView.ensure(), catalogView.documentRequest(catalogView.state()))
    : {...module.request('document'), action: 'document'};
  const reply = await engineRun(request);
  return {document: reply.document, label: design?.label ?? 'design', template: request.template};
}
// Modules 2 and 3 share one queue of engine requests; module 3 uses module 2's networks.
function mountChannelModule() {
  const queue = serialTransport(session);
  const holder = document.createElement('div'), eyeHolder = document.createElement('div'), tdrHolder = Object.assign(document.createElement('div'), {className: 'channel catalog-main'});
  const section = document.querySelector('#routes > section[data-route="channel"]');
  section.classList.remove('placeholder'); section.setAttribute('aria-labelledby', 'ch-heading');
  const reflectometry = document.createElement('details');
  reflectometry.className = 'analysis-extra';
  reflectometry.append(Object.assign(document.createElement('summary'), {textContent: 'TDR and TDT'}));
  const timeDomain = document.createElement('div');
  reflectometry.append(timeDomain);
  tdrHolder.append(reflectometry);
  section.replaceChildren(holder, tdrHolder);
  const eyeSection = document.querySelector('#routes > section[data-route="eye"]');
  eyeSection.classList.remove('placeholder'); eyeSection.removeAttribute('aria-labelledby'); eyeSection.setAttribute('aria-label', 'Eye and signal quality'); eyeSection.replaceChildren(eyeHolder);
  // COM estimate (sipi.com-estimate/1) below the eye, on the same networks; #/eye/com opens it.
  const comHolder = Object.assign(document.createElement('div'), {className: 'channel catalog-main'});
  const comDetails = Object.assign(document.createElement('details'), {className: 'analysis-extra', id: 'com-section', open: location.hash === '#/eye/com'});
  comDetails.append(Object.assign(document.createElement('summary'), {textContent: 'COM estimate'}));
  const comBody = document.createElement('div');
  comDetails.append(comBody); comHolder.append(comDetails); eyeSection.append(comHolder);
  addEventListener('hashchange', () => { if (location.hash === '#/eye/com') comDetails.open = true; });
  let eye = null, tdr = null, com = null;
  const channel = mountChannel(holder, {transport: queue, crossSection: currentCrossSection, onNetworks: () => { eye?.refresh(); tdr?.refresh(); com?.refresh(); }});
  const download = (name, text) => {
    const url = URL.createObjectURL(new Blob([text], {type: 'application/json'}));
    const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  eye = mountEye(eyeHolder, {transport: queue, cancel: () => session.cancel(), sources: channel.sources, plot, download, ami: session.transport});
  com = mountCom(comBody, {transport: queue, cancel: () => session.cancel(), sources: channel.sources, download});
  tdr = mountTdr(timeDomain, {transport: queue, cancel: () => session.cancel(), sources: channel.sources, plot, download});
  // Module 4: power delivery on one plane pair (sipi.pdn/1), on the same queue.
  const powerHolder = Object.assign(document.createElement('div'), {className: 'channel catalog-main'});
  const powerSection = document.querySelector('#routes > section[data-route="power"]');
  // DC voltage drop of one copper plane (sipi.ir-drop/1) below it; #/power/irdrop opens it.
  const dropHolder = Object.assign(document.createElement('div'), {className: 'channel catalog-main'});
  const drop = Object.assign(document.createElement('details'), {className: 'analysis-extra', id: 'ir-section', open: location.hash === '#/power/irdrop'});
  drop.append(Object.assign(document.createElement('summary'), {textContent: 'DC voltage drop (IR drop)'}));
  const dropBody = document.createElement('div');
  drop.append(dropBody); dropHolder.append(drop);
  // Decoupling capacitor selection (sipi.decap-selection/1) below that; #/power/decap opens it.
  const decapHolder = Object.assign(document.createElement('div'), {className: 'channel catalog-main'});
  const decap = Object.assign(document.createElement('details'), {className: 'analysis-extra', id: 'decap-section', open: location.hash === '#/power/decap'});
  decap.append(Object.assign(document.createElement('summary'), {textContent: 'Decoupling capacitor selection'}));
  const decapBody = document.createElement('div');
  decap.append(decapBody); decapHolder.append(decap);
  powerSection.classList.remove('placeholder'); powerSection.removeAttribute('aria-labelledby'); powerSection.setAttribute('aria-label', 'Power delivery'); powerSection.replaceChildren(powerHolder, dropHolder, decapHolder);
  mountPower(powerHolder, {transport: queue, cancel: () => session.cancel(), download});
  mountIrDrop(dropBody, {transport: queue, cancel: () => session.cancel(), download});
  mountDecap(decapBody, {transport: queue, cancel: () => session.cancel(), download});
  addEventListener('hashchange', () => {
    if (location.hash === '#/power/irdrop') drop.open = true;
    if (location.hash === '#/power/decap') decap.open = true;
  });
}
async function mountImpedance() {
  const section = document.querySelector('#routes > section[data-route="impedance"]');
  const status = $('module-status');
  try {
    const response = await fetch('./pair-preview.html');
    if (!response.ok) throw new Error('The cross-section workspace could not be loaded.');
    const page = new DOMParser().parseFromString(await response.text(), 'text/html');
    const main = page.querySelector('main');
    for (const link of main.querySelectorAll('a[href="./"]')) link.remove();
    // One main landmark per page, #routes, around every module: the pair form comes in as a
    // plain container and the catalog view is a region inside the module, not a second <main>.
    pairMain = Object.assign(document.createElement('div'), {id: 'pair-view', className: 'pair-main'});
    pairMain.append(...[...main.childNodes].map(node => document.adoptNode(node)));
    catalogRoot = Object.assign(document.createElement('div'), {id: 'catalog-view', className: 'catalog-main', hidden: true});
    if (location.hash === '#/impedance/catalog') pairMain.hidden = true;
    section.replaceChildren(status, pairMain, catalogRoot);
    module = mountPairPreview({transport: session, staleResults: true, newDesignSchema: 'sipi.template-section/2', onEdit: edited});
    catalogView = mountCatalog(catalogRoot, {transport: session, onEdit: edited});
    mountChannelModule();
    await startWorkspace();
    status.remove();
  } catch (error) {
    status.textContent = error.message; status.classList.add('error');
  }
}
$('engine-chip').addEventListener('click', () => {
  const open = $('engine-panel').hidden; $('engine-panel').hidden = !open; $('engine-chip').setAttribute('aria-expanded', String(open));
});
$('engine-load').addEventListener('click', () => session.info().catch(error => { $('job-status').textContent = error.message; }));
$('handoff-close').addEventListener('click', () => session.update({handoff: null}));
$('handoff-save').addEventListener('click', async () => {
  const input = session.state.handoff; if (!input) return;
  $('handoff-status').textContent = 'Preparing the saved input…';
  try {
    const file = await session.handoffDocument(input);
    download(file.name, file.text);
    $('handoff-status').textContent = `Saved ${file.name}. It holds the inputs and search settings, not a result.`;
  } catch (error) { $('handoff-status').textContent = error.message; }
});

// ---- Project workspace (browser storage; exported as an engine sipi.project/1 file) ----
let firstState = null;
// Each design is either a guided pair (pair-preview form) or any catalog cross-section.
function currentState() { return activeKind === 'catalog' ? {...catalogView.state(), kind: 'catalog'} : module.state(); }
async function showDesign(state) {
  if (state.kind === 'catalog') {
    pairMain.hidden = true; catalogRoot.hidden = false; activeKind = 'catalog';
    await catalogView.ensure(); catalogView.load(state);
  } else {
    catalogRoot.hidden = true; pairMain.hidden = false; activeKind = 'pair'; module.load(state);
  }
}
// A form state for an editable design: the guided pair form when it can show it, else the catalog.
async function openDesign(text, label) {
  try { return editableState(await engineRun({action: 'template-open', text}), label); }
  catch {
    await catalogView.ensure();
    const reply = await engineRun({action: 'catalog-open', text});
    return stateFromReply(reply, catalogView.entry(reply.template), label);
  }
}
async function startWorkspace() {
  firstState = module.state();
  store = await openStore();
  try { ws = await store.load(); } catch { ws = null; }
  if (location.hash === '#/impedance/catalog') {
    // Keep saved designs and reuse their catalog editor on repeat visits.
    await catalogView.ensure();
    if (!ws) ws = emptyWorkspace(catalogView.newDesign());
    const current = activeDesign(ws);
    const target = current.state.kind === 'catalog' ? current : ws.designs.find(d => d.state.kind === 'catalog');
    if (target) ws.active = target.id;
    else ws = withDesign(ws, nextLabel(ws), catalogView.newDesign());
  }
  if (ws) { try { await showDesign(activeDesign(ws).state); } catch (error) { $('storage-note').textContent = error.message; } ws.active = activeDesign(ws).id; dirty = !ws.exported || ws.modified > ws.exported; }
  else { ws = emptyWorkspace(firstState); ws.active = ws.designs[0].id; }
  if (location.hash === '#/impedance/catalog') { catalogView.browse(); persist(); }
  $('project-bar').hidden = false; projectControls();
}
function persist() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => store.save(ws).catch(error => { $('storage-note').textContent = `Not stored: ${error.message}`; }), 250);
}
function edited() {
  if (!ws) return;
  ws = withState(ws, ws.active, currentState()); dirty = true; projectControls(); persist();
}
function projectControls() {
  if (!ws) return;
  const busy = session.state.phase !== 'idle';
  const current = activeDesign(ws), saved = savedDesignIds(ws);
  $('project-current').textContent = ws.title;
  // Engine status changes redraw this bar; a field being typed in keeps its text until it is left.
  if (document.activeElement !== $('project-title')) $('project-title').value = ws.title;
  $('project-title').readOnly = Boolean(ws.project_text);
  $('project-title').title = ws.project_text ? 'The title is fixed once the project file exists.' : '';
  const select = $('design-select');
  select.replaceChildren(...ws.designs.map(d => { const o = document.createElement('option'); o.value = d.id; o.textContent = d.label; return o; }));
  select.value = current.id;
  if (document.activeElement !== $('design-label')) $('design-label').value = current.label;
  for (const id of ['design-select', 'design-label', 'design-copy', 'design-new-catalog', 'project-open', 'project-export', 'project-new']) $(id).disabled = busy;
  $('design-delete').disabled = busy || ws.designs.length === 1 || saved.has(current.id);
  $('design-delete').title = saved.has(current.id) ? 'This design is in the project file with its history and cannot be removed.' : '';
  const note = !store?.persistent ? `${store?.reason ?? 'Browser storage is unavailable.'} Export the project to keep it.`
    : dirty ? 'Stored in this browser only. Export the project to keep a file you can open in the desktop application.'
    : ws.exported ? `Exported at ${new Date(ws.exported).toLocaleTimeString()}. Later edits stay in this browser until you export again.`
    : opening ? `Opened from ${opening}.` : 'Stored in this browser only.';
  $('storage-note').textContent = note;
}
async function switchTo(id) {
  ws = withState(ws, ws.active, currentState());
  const target = ws.designs.find(d => d.id === id); if (!target) return;
  ws = {...ws, active: id}; await showDesign(target.state); projectControls(); persist();
}
const engineRun = input => session.run(input);
const documentFor = async (state, label) => {
  if (state.kind !== 'catalog') return (await engineRun(requestFromState({...state, label}, 'template-document'))).document_text;
  await catalogView.ensure();
  return (await engineRun(catalogView.documentRequest(state))).document_text;
};
function unsavedWarning(action) {
  return !dirty || confirm(t(`The current project has changes that are stored only in this browser and not exported. ${action} anyway?`));
}
$('design-select').addEventListener('change', () => { switchTo($('design-select').value).catch(error => { $('storage-note').textContent = error.message; projectControls(); }); });
$('design-label').addEventListener('change', () => {
  try { ws = withLabel(ws, ws.active, $('design-label').value); dirty = true; persist(); } catch (error) { $('storage-note').textContent = error.message; return; }
  projectControls();
});
$('project-title').addEventListener('change', () => {
  if (ws.project_text || !$('project-title').value.trim()) { projectControls(); return; }
  ws = {...ws, title: $('project-title').value, modified: Date.now()}; dirty = true; persist(); projectControls();
});
$('design-copy').addEventListener('click', async () => {
  const state = currentState();
  ws = withState(ws, ws.active, state);
  ws = withDesign(ws, nextLabel(ws), state); dirty = true; await showDesign(state); persist(); projectControls();
});
$('design-new-catalog').addEventListener('click', async () => {
  try {
    ws = withState(ws, ws.active, currentState());
    await catalogView.ensure();
    const state = catalogView.newDesign();
    ws = withDesign(ws, nextLabel(ws), state); dirty = true; await showDesign(state); catalogView.browse(); persist();
  } catch (error) { $('storage-note').textContent = error.message; }
  projectControls();
});
$('design-delete').addEventListener('click', async () => {
  const current = activeDesign(ws);
  if (!confirm(t(`Delete “${current.label}” from this browser? It is not in an exported file.`))) return;
  try { ws = withoutDesign(ws, current.id); await showDesign(activeDesign(ws).state); dirty = true; persist(); } catch (error) { $('storage-note').textContent = error.message; return; }
  projectControls();
});
$('project-new').addEventListener('click', async () => {
  if (!unsavedWarning('Start a new project')) return;
  ws = emptyWorkspace(firstState); ws.active = ws.designs[0].id; opening = ''; dirty = false;
  await showDesign(firstState); persist(); projectControls();
});
$('project-export').addEventListener('click', async () => {
  ws = withState(ws, ws.active, currentState());
  $('storage-note').textContent = 'Preparing the project file…';
  try {
    const text = await exportProject(ws, engineRun, documentFor);
    ws = {...ws, project_text: text, exported: Date.now()}; dirty = false;
    download('sipi-project.json', text); await store.save(ws).catch(() => {});
  } catch (error) { $('storage-note').textContent = `Not exported: ${error.message}`; return; }
  projectControls();
});
$('project-open').addEventListener('click', () => $('project-file').click());
$('project-file').addEventListener('change', async () => {
  const file = $('project-file').files[0]; $('project-file').value = ''; if (!file) return;
  try {
    if (file.size > 200 * 1024) throw new Error('Files must be at most 200 KiB.');
    const text = await file.text(); let schema;
    try { schema = JSON.parse(text)?.schema; } catch { throw new Error('This file is not JSON.'); }
    if (schema === 'sipi.project/1') {
      if (!unsavedWarning('Open another project')) return;
      $('storage-note').textContent = 'Checking the project…';
      const next = await importProject(text, engineRun, openDesign);
      ws = next; opening = file.name; dirty = false; await showDesign(activeDesign(ws).state);
    } else if (schema === 'sipi.template-section/1' || schema === 'sipi.template-section/2') {
      const state = await openDesign(text, file.name);
      ws = withState(ws, ws.active, currentState());
      ws = withDesign(ws, file.name.replace(/\.json$/i, '').slice(0, 512) || nextLabel(ws), state); dirty = true; await showDesign(state);
    } else throw new Error('Open a sipi.project/1 project or a sipi.template-section/1 or /2 design. Other inputs open in the full workbench.');
    persist();
  } catch (error) { projectControls(); $('storage-note').textContent = `Not opened: ${error.message} The current project is unchanged.`; return; }
  projectControls();
});
addEventListener('hashchange', show);
document.addEventListener('sipi-language', show);
addEventListener('pagehide', () => { session.close().catch(() => {}); });
show(); render(session.state); mountImpedance();
