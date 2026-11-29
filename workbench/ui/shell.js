import {LocalTransport} from './transport.js';
import {BrowserTransport} from './browser-transport.js';
import {EngineSession, constrainedDevice, currentDevice} from './jobs.js';
import {mountPairPreview} from './pair-preview.js';

const $ = id => document.getElementById(id);
const runtime = document.documentElement.dataset.runtime === 'browser' ? 'browser' : 'local';
const ROUTES = ['impedance', 'channel', 'eye', 'power'];
const session = new EngineSession(runtime === 'browser' ? new BrowserTransport() : new LocalTransport(),
  {runtime, constrained: constrainedDevice(currentDevice()), onState: render});
let ticker = null;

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
  document.title = `SIPI · ${document.querySelector(`.module-tabs a[data-route="${route}"]`).textContent.replace(/^\d\s*/, '').trim()}`;
}
const mb = bytes => (bytes / 1e6).toFixed(1);
const short = commit => commit ? String(commit).slice(0, 7) : null;
const STAGES = {manifest: 'reading the asset list', verify: 'verifying files', runtime: 'starting Python', packages: 'loading numerical packages', engine: 'loading the SIPI engine'};
function render(state) {
  clearInterval(ticker); ticker = null;
  const status = $('job-status');
  const elapsed = () => state.started ? Math.round((Date.now() - state.started) / 1000) : 0;
  if (state.phase === 'loading') {
    const detail = state.stage === 'verify' && state.total ? ` ${mb(state.loaded)} / ${mb(state.total)} MB` : '';
    const text = () => `Loading the calculation engine: ${STAGES[state.stage] ?? 'starting'}${detail}… ${elapsed()} s`;
    status.textContent = text(); ticker = setInterval(() => { status.textContent = text(); }, 1000);
  } else if (state.phase === 'calculating') {
    const text = () => `Calculating… ${elapsed()} s`;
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
}
function download(name, text) {
  const url = URL.createObjectURL(new Blob([text], {type: 'application/json'}));
  const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function mountImpedance() {
  const section = document.querySelector('#routes > section[data-route="impedance"]');
  try {
    const response = await fetch('./pair-preview.html');
    if (!response.ok) throw new Error('The cross-section workspace could not be loaded.');
    const page = new DOMParser().parseFromString(await response.text(), 'text/html');
    const main = page.querySelector('main');
    for (const link of main.querySelectorAll('a[href="./"]')) link.remove();
    section.replaceChildren(document.adoptNode(main));
    mountPairPreview({transport: session, staleResults: true});
  } catch (error) {
    $('module-status').textContent = error.message; $('module-status').classList.add('error');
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
addEventListener('hashchange', show);
addEventListener('pagehide', () => { session.close().catch(() => {}); });
show(); render(session.state); mountImpedance();
