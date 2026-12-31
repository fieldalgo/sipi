// Module 3, COM estimate: a saved sipi.com-estimate/1 document (a differential thru and its
// FEXT and NEXT aggressors from Loss & channel, the COM parameters and the optional Annex 93A
// packages) run by the engine with the same request as `sipi run`. The page shows the
// engine's estimate, the equalizer it chose and the pulse response, always next to the
// notice that this is an estimate with known limits, never a compliance verdict. Every
// number comes from the engine.

import {reconcile} from './power.js';

export const COM_SCHEMA = 'sipi.com-estimate/1';

const g = v => String(Number(Number(v).toPrecision(12)));
const empty = text => String(text ?? '').trim() === '';
// value × 10^exponent as the nearest double to that decimal (as decap.js scaled).
export function scaled(value, exponent) {
  const [mantissa, power = '0'] = String(value).split('e');
  return Number(`${mantissa}e${Number(power) + exponent}`);
}
const num = (text, what) => {
  const value = Number(String(text).trim());
  if (empty(text) || !Number.isFinite(value)) throw new Error(`Enter a number for the COM ${what}.`);
  return value;
};
const whole = (text, what) => {
  const value = num(text, what);
  if (!Number.isInteger(value)) throw new Error(`Enter a whole number for the COM ${what}.`);
  return value;
};
const list = (text, what) => String(text).split(/[\s,;]+/).filter(Boolean).map(word => {
  const value = Number(word);
  if (!Number.isFinite(value)) throw new Error(`Enter numbers separated by commas for the COM ${what}.`);
  return value;
});

// [id, label, where in the document, kind, display exponent (display = SI × 10^exponent)].
// The defaults are the Clause 93 (100GBASE-KR4) table of sipi.com_estimate.ComParameters.
export const MAIN_FIELDS = [
  ['com-ref', 'Reference impedance R₀ · Ω', ['channel', 'reference_ohms'], 'num', 0, '50'],
  ['com-rate', 'Bit rate · Gb/s', ['parameters', 'bit_rate_bps'], 'num', -9, '25.78125'],
  ['com-amp', 'Transmitter amplitude A_v · V', ['parameters', 'amplitude_v'], 'num', 0, '0.4'],
  ['com-seconds', 'Time limit · s', ['budgets', 'max_seconds'], 'num', 0, '120'],
];
// a/scale, (a + step)/scale, …, b/scale from whole numbers, so every value is the nearest double to its decimal.
const range = (a, b, step, scale) => Array.from({length: (b - a) / step + 1}, (_, k) => String((a + k * step) / scale)).join(', ');
export const PARAMETER_FIELDS = [
  ['com-der0', 'Detector error ratio DER₀', 'der0', 'num', 0, '1e-5'],
  ['com-snr', 'Transmitter SNR · dB', 'snr_tx_db', 'num', 0, '27'],
  ['com-eta0', 'Noise density η₀ · V²/GHz', 'eta0_v2_per_hz', 'num', 9, '5.2e-8'],
  ['com-rj', 'Random jitter σ_RJ · UI', 'sigma_rj_ui', 'num', 0, '0.01'],
  ['com-add', 'Dual-Dirac jitter A_DD · UI', 'a_dd_ui', 'num', 0, '0.05'],
  ['com-fr', 'Receiver filter f_r / f_b', 'rx_filter_ratio', 'num', 0, '0.75'],
  ['com-gains', 'CTLE DC gains · dB', 'ctle_dc_gains_db', 'list', 0, range(-12, 0, 1, 1)],
  ['com-fz', 'CTLE zero · GHz (empty: f_b/4)', 'ctle_fz_hz', 'opt', -9, ''],
  ['com-fp1', 'CTLE first pole · GHz (empty: f_b/4)', 'ctle_fp1_hz', 'opt', -9, ''],
  ['com-fp2', 'CTLE second pole · GHz (empty: f_b)', 'ctle_fp2_hz', 'opt', -9, ''],
  ['com-pre', 'Transmitter pre-cursor values c(−1)', 'tx_pre_values', 'list', 0, range(-18, 0, 2, 100)],
  ['com-post', 'Transmitter post-cursor values c(1)', 'tx_post_values', 'list', 0, range(-38, 0, 2, 100)],
  ['com-main', 'Smallest main tap c(0)', 'tx_main_min', 'num', 0, '0.62'],
  ['com-dfe', 'DFE tap limits b_max (one per tap)', 'dfe_bmax', 'list', 0, Array(14).fill('1').join(', ')],
  ['com-spui', 'Samples per UI', 'samples_per_ui', 'int', 0, '32'],
  ['com-window', 'Window · UI', 'window_ui', 'int', 0, '4096'],
  ['com-preui', 'Time before the pulse · UI', 'pre_ui', 'int', 0, '64'],
  ['com-vstep', 'Voltage step · V', 'voltage_step_v', 'num', 0, '1e-5'],
  ['com-taper', 'Band taper', 'band_taper', 'num', 0, '0'],
  ['com-afe', 'FEXT amplitude A_fe · V', 'fext_amplitude_v', 'num', 0, '0.4'],
  ['com-ane', 'NEXT amplitude A_ne · V', 'next_amplitude_v', 'num', 0, '0.6'],
  ['com-icn', 'ICN filter order', 'icn_order', 'int', 0, '4'],
].map(([id, label, key, kind, exp, value]) => [id, label, ['parameters', key], kind, exp, value]);
// The package table: [TX, RX] pairs are two fields each.
export const PACKAGE_FIELDS = [
  ['com-pkg-len-tx', 'TX package length · mm', ['package', 'length_mm', 0], 'num', 0, '12'],
  ['com-pkg-len-rx', 'RX package length · mm', ['package', 'length_mm', 1], 'num', 0, '12'],
  ['com-pkg-cd-tx', 'TX die capacitance C_d · pF', ['package', 'c_d_f', 0], 'num', 12, '0.25'],
  ['com-pkg-cd-rx', 'RX die capacitance C_d · pF', ['package', 'c_d_f', 1], 'num', 12, '0.25'],
  ['com-pkg-cp-tx', 'TX ball capacitance C_p · pF', ['package', 'c_p_f', 0], 'num', 12, '0.18'],
  ['com-pkg-cp-rx', 'RX ball capacitance C_p · pF', ['package', 'c_p_f', 1], 'num', 12, '0.18'],
  ['com-pkg-rd-tx', 'TX termination R_d · Ω', ['package', 'r_d_ohms', 0], 'num', 0, '55'],
  ['com-pkg-rd-rx', 'RX termination R_d · Ω', ['package', 'r_d_ohms', 1], 'num', 0, '55'],
  ['com-pkg-zc', 'Package impedance Z_c · Ω', ['package', 'z_c_ohms'], 'num', 0, '78.2'],
  ['com-pkg-g0', 'Package loss γ₀ · 1/mm', ['package', 'gamma0_per_mm'], 'num', 0, '0'],
  ['com-pkg-a1', 'Package loss a₁ · 1/(mm √GHz)', ['package', 'a1_per_mm_sqrt_ghz'], 'num', 0, '0.001734'],
  ['com-pkg-a2', 'Package loss a₂ · 1/(mm GHz)', ['package', 'a2_per_mm_ghz'], 'num', 0, '0.0001455'],
  ['com-pkg-tau', 'Package delay τ · ns/mm', ['package', 'tau_ns_per_mm'], 'num', 0, '0.006141'],
];
const FIELDS = [...MAIN_FIELDS, ...PARAMETER_FIELDS, ...PACKAGE_FIELDS];
const what = label => label.split(' · ')[0].replace(/ \(.*\)$/, '').replace(/^[A-Z](?=[a-z])/, c => c.toLowerCase());

export function defaultComState() {
  return {fields: Object.fromEntries(FIELDS.map(([id, , , , , value]) => [id, value])), package: false,
    thru: {source: '', ports: ''}, aggressors: [], source: null};
}
const get = (doc, path) => path.reduce((v, k) => v?.[k], doc);
function put(doc, path, value) {
  let at = doc;
  for (let i = 0; i < path.length - 1; i++) at = at[path[i]] ??= typeof path[i + 1] === 'number' ? [] : {};
  at[path.at(-1)] = value;
}
// Port text "TX+, TX−, RX+, RX−" ↔ the pairs of the document.
export function pairsOf(text, what) {
  const names = String(text).split(',').map(s => s.trim()).filter(Boolean);
  if (names.length !== 4) throw new Error(`Name four ports for the ${what}: TX+, TX−, RX+, RX−.`);
  return {tx: names.slice(0, 2), rx: names.slice(2)};
}
export const portsText = pairs => [...pairs.tx, ...pairs.rx].join(', ');

// Numbers of the form → the document blocks (SI). Where the form still shows a saved value,
// the saved number itself is kept (reconcile of the power documents).
export function comNumbers(s) {
  const out = {channel: {}, parameters: {}, package: s.package ? {} : null, budgets: {}};
  for (const [id, label, path, kind, exp] of FIELDS) {
    if (path[0] === 'package' && !s.package) continue;
    const text = s.fields[id], name = what(label);
    const value = kind === 'list' ? list(text, name).map(v => scaled(v, -exp))
      : kind === 'opt' ? (empty(text) ? null : scaled(num(text, name), -exp))
      : kind === 'int' ? whole(text, name) : scaled(num(text, name), -exp);
    put(out, path, value);
  }
  return s.source ? reconcile(out, {channel: {reference_ohms: s.source.channel.reference_ohms}, parameters: s.source.parameters,
    package: s.source.package ?? {}, budgets: s.source.budgets}) : out;
}
// The whole document: the numbers and the networks (network(id) gives a saved network object).
export async function comDocument(s, network) {
  const numbers = comNumbers(s);
  if (!s.thru.source) throw new Error('Choose the thru network in Loss & channel.');
  const thru = {network: await network(s.thru.source), pairs: pairsOf(s.thru.ports, 'thru')};
  const side = kind => Promise.all(s.aggressors.filter(a => a.kind === kind).map(async a => {
    if (!a.source) throw new Error(`Choose the network of aggressor ${a.name}.`);
    return {name: String(a.name).trim(), network: await network(a.source), pairs: pairsOf(a.ports, `aggressor ${a.name}`)};
  }));
  return {schema: COM_SCHEMA, channel: {reference_ohms: numbers.channel.reference_ohms, thru, fext: await side('fext'), next: await side('next')},
    parameters: numbers.parameters, package: numbers.package, budgets: numbers.budgets};
}
export function stateFromComDocument(doc, sources) {
  const s = defaultComState();
  for (const [id, , path, kind, exp] of FIELDS) {
    if (path[0] === 'package' && doc.package === null) continue;
    const v = get(doc, path);
    s.fields[id] = kind === 'list' ? v.map(x => g(scaled(x, exp))).join(', ') : v === null ? '' : g(scaled(v, exp));
  }
  s.package = doc.package !== null;
  s.thru = {source: sources.thru, ports: portsText(doc.channel.thru.pairs)};
  s.aggressors = ['fext', 'next'].flatMap(kind => doc.channel[kind].map((a, k) => ({kind, name: a.name, source: sources[kind][k], ports: portsText(a.pairs)})));
  s.source = structuredClone({channel: {reference_ohms: doc.channel.reference_ohms}, parameters: doc.parameters, package: doc.package, budgets: doc.budgets});
  return s;
}

// Result lines: [label, text] from the engine's record (V shown in mV).
const mv = v => `${(v * 1e3).toFixed(3)} mV`;
const db = v => v === null ? '∞' : `${v.toFixed(3)} dB`;
export function resultRows(r) {
  return [['COM estimate', db(r.com_db)], ['Figure of merit (FOM)', db(r.fom_db)], ['Signal A_s', mv(r.signal_v)], ['Noise and interference A_ni', mv(r.interference_v)],
    ['CTLE DC gain', `${g(r.ctle_dc_gain_db)} dB`], ['Transmitter FFE c(−1), c(0), c(1)', [r.tx_ffe.pre, r.tx_ffe.main, r.tx_ffe.post].map(v => v.toFixed(3)).join(', ')],
    ['Sampling point from the pulse peak', `${r.sample_offset_ui.toFixed(4)} UI`], ['DFE weights', r.dfe_weights.map(v => v.toFixed(4)).join(', ') || '—'],
    ['σ_TX', mv(r.sigma_tx_v)], ['σ_ISI', mv(r.sigma_isi_v)], ['σ_N', mv(r.sigma_n_v)], ['σ_RJ jitter', mv(r.sigma_jitter_rj_v)], ['σ_DD jitter', mv(r.sigma_jitter_dd_v)],
    ['σ_XT crosstalk', mv(r.sigma_xt_v)], ['ICN', mv(r.icn_v)], ['Equalizer settings searched', String(r.evaluated)]];
}

const SVG = 'http://www.w3.org/2000/svg';
const node = (name, attrs, text) => {
  const e = document.createElementNS(SVG, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
};
// The equalized pulse (mV) against time from the sampling point (UI), cursors marked.
export function drawPulse(svg, pulse) {
  const W = 760, H = 300, L = 64, R = 12, T = 12, B = 40, n = pulse.values_v.length;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.replaceChildren();
  if (!n) return;
  const t = k => (pulse.first_sample + k) / pulse.samples_per_ui, mvs = pulse.values_v.map(v => v * 1e3);
  const x0 = t(0), x1 = t(n - 1), lo = Math.min(0, ...mvs), hi = Math.max(...mvs, lo + 1e-9);
  const X = x => L + (x - x0) / (x1 - x0 || 1) * (W - L - R), Y = v => T + (hi - v) / (hi - lo) * (H - T - B);
  svg.append(node('rect', {x: L, y: T, width: W - L - R, height: H - T - B, class: 'plot-frame'}));
  for (let u = Math.ceil(x0 / 4) * 4; u <= x1; u += 4) {
    svg.append(node('line', {x1: X(u), x2: X(u), y1: T, y2: H - B, class: 'plot-grid'}));
    svg.append(node('text', {x: X(u), y: H - B + 16, class: 'plot-tick', 'text-anchor': 'middle'}, String(u)));
  }
  svg.append(node('line', {x1: L, x2: W - R, y1: Y(0), y2: Y(0), class: 'plot-grid'}));
  svg.append(node('text', {x: L - 6, y: Y(hi) + 4, class: 'plot-tick', 'text-anchor': 'end'}, hi.toFixed(1)));
  svg.append(node('text', {x: L - 6, y: Y(0) + 4, class: 'plot-tick', 'text-anchor': 'end'}, '0'));
  svg.append(node('text', {x: (L + W - R) / 2, y: H - 6, class: 'plot-label', 'text-anchor': 'middle'}, 'Time from the sampling point · UI'));
  svg.append(node('text', {x: 14, y: T + (H - T - B) / 2, class: 'plot-label', transform: `rotate(-90 14 ${T + (H - T - B) / 2})`, 'text-anchor': 'middle'}, 'Pulse · mV'));
  svg.append(node('polyline', {points: mvs.map((v, k) => `${X(t(k)).toFixed(2)},${Y(v).toFixed(2)}`).join(' '), fill: 'none', stroke: '#1f6feb', 'stroke-width': 2, class: 'com-pulse'}));
  for (let k = 0; k < n; k++) if ((pulse.first_sample + k) % pulse.samples_per_ui === 0)
    svg.append(node('circle', {cx: X(t(k)).toFixed(2), cy: Y(mvs[k]).toFixed(2), r: 3, fill: '#b45309', class: 'com-cursor'}));
}

// Shown next to every result: what the number is, how far it was checked, what it leaves out.
export const NOTICE = 'Estimate, not a compliance result. It follows the COM method of IEEE 802.3 Clause 93 and Annex 93A for NRZ with the 100GBASE-KR4 defaults, and was checked against one reference implementation (SiCoPR 1.3.2) on synthetic channels only: COM agreed within 0.1 dB in 8 of 12 comparisons, and all 4 misses were 0.5 m channels, where the reference tool discarded equalizer settings. On 5 higher-loss cases (0.8 m without packages, and 0.5 m and 0.8 m with 12 mm and 30 mm packages) the reference gave no result, so those are unchecked. Even where COM agrees, the chosen equalizer can differ from the one the reference chose. Not modelled: 802.3ck and later features (PAM4, long FFE, floating DFE), ERL and a board model. Read the limits in the COM estimate guide before relying on it.';

export function mountCom(root, {transport, cancel, sources, download}) {
  const field = ([id, label]) => `<label>${label}<input id="${id}" type="text" inputmode="decimal" autocomplete="off"></label>`;
  const group = ids => ids.map(field).join('');
  root.innerHTML = `<section class="power" id="com-panel" aria-labelledby="com-heading">
    <h2 id="com-heading" class="analysis-title">COM estimate</h2>
    <p class="hint">The engine estimates the channel operating margin of one differential thru with its crosstalk aggressors in the style of IEEE 802.3 Clause 93 and Annex 93A (NRZ, 100GBASE-KR4 defaults; sipi.com-estimate/1, experimental). It searches every CTLE gain and transmitter FFE setting for the best figure of merit. Every number comes from the engine.</p>
    <h3>Channel</h3>
    <p class="hint">Networks come from Loss & channel: four single-ended ports with a pair at each end. Ports are named in the order TX+, TX−, RX+, RX− (for an aggressor: its transmitter pair, then the victim's receiver pair).</p>
    <div class="fields"><label>Thru<select id="com-thru"></select></label>
      <label>Thru ports · TX+, TX−, RX+, RX−<input id="com-thru-ports" type="text" autocomplete="off"></label></div>
    <div class="table-scroll"><table class="com-aggressors"><thead><tr><th scope="col">Kind</th><th scope="col">Name</th><th scope="col">Network</th><th scope="col">Ports · aggressor TX+, TX−, victim RX+, RX−</th><th scope="col"><span class="visually-hidden">Remove</span></th></tr></thead><tbody id="com-rows"></tbody></table></div>
    <div class="files"><button id="com-add" type="button">Add aggressor</button></div>
    <h3>Signal</h3>
    <div class="fields">${group(MAIN_FIELDS)}</div>
    <label class="check"><input id="com-package" type="checkbox"> Annex 93A packages and die terminations</label>
    <div class="fields" id="com-package-lengths">${group(PACKAGE_FIELDS.slice(0, 2))}</div>
    <details class="analysis-advanced"><summary>COM parameters</summary><div class="fields">${group(PARAMETER_FIELDS)}</div></details>
    <details class="analysis-advanced" id="com-package-more"><summary>Package parameters</summary><div class="fields">${group(PACKAGE_FIELDS.slice(2))}</div></details>
    <p class="hint">At most 8 aggressors, 4096 equalizer settings, 10,000 frequencies per network and a window × samples per UI of 262,144; the engine refuses a larger input before calculating. Here a run stops at the time limit above or at five minutes, whichever comes first. With aggressors the frequencies must be evenly spaced (largest minus smallest step within 1e-9 of the mean step), as files written with whole-hertz or rounded frequencies often are not; a thru alone runs on any grid.</p>
    <div class="files"><button id="com-run" class="primary" type="button">Estimate COM</button><button id="com-cancel" type="button" disabled>Cancel calculation</button></div>
    <p id="com-status" class="status" role="status" aria-live="polite">Choose the thru network in Loss & channel, then estimate.</p>
    <details class="analysis-advanced"><summary>COM estimate files</summary><div class="files"><button id="com-save" type="button">Save COM estimate</button><button id="com-open" type="button">Open COM estimate or result…</button><button id="com-export" type="button" disabled>Export result</button>
      <input id="com-file" type="file" accept=".json,application/json" hidden></div></details>
    <div id="com-result" class="panel" hidden>
      <p class="stale-note" id="com-stale" hidden>Out of date: the inputs changed after this calculation. Calculate again; it cannot be exported.</p>
      <p class="hint com-notice" id="com-notice">${NOTICE}</p>
      <div class="table-scroll"><table class="com-results"><tbody id="com-result-rows"></tbody></table></div>
      <svg id="com-plot" class="ch-plot" role="img" aria-label="Equalized pulse response around the sampling point"></svg>
      <ul id="com-notes" class="hint" data-i18n-skip></ul>
    </div></section>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('com-status'); s.textContent = text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success'); };
  let state = defaultComState(), receiptText = '', busy = false, shown = false;
  const saved = [];
  const all = () => [...sources(), ...saved];
  const find = id => all().find(s => s.id === id);
  const options = selected => [Object.assign(document.createElement('option'), {value: '', textContent: 'Choose a network'}),
    ...all().map(s => Object.assign(document.createElement('option'), {value: s.id, textContent: s.label, selected: s.id === selected}))];
  const defaultPorts = id => (find(id)?.ports ?? []).slice(0, 4).join(', ');

  function renderRows() {
    $('com-rows').replaceChildren(...state.aggressors.map((a, k) => {
      const tr = document.createElement('tr'); tr.dataset.index = String(k);
      const kind = document.createElement('select'); kind.className = 'com-kind'; kind.ariaLabel = `Kind of aggressor ${k + 1}`;
      kind.append(...[['fext', 'FEXT'], ['next', 'NEXT']].map(([value, text]) => Object.assign(document.createElement('option'), {value, textContent: text, selected: a.kind === value})));
      const name = Object.assign(document.createElement('input'), {type: 'text', autocomplete: 'off', value: a.name, className: 'com-name'}); name.ariaLabel = `Name of aggressor ${k + 1}`;
      const net = document.createElement('select'); net.className = 'com-source'; net.ariaLabel = `Network of aggressor ${k + 1}`; net.append(...options(a.source));
      const ports = Object.assign(document.createElement('input'), {type: 'text', autocomplete: 'off', value: a.ports, className: 'com-ports'}); ports.ariaLabel = `Ports of aggressor ${k + 1}`;
      const remove = Object.assign(document.createElement('button'), {type: 'button', className: 'com-remove', textContent: 'Remove'}); remove.ariaLabel = `Remove aggressor ${k + 1}`;
      tr.append(...[kind, name, net, ports, remove].map(el => { const td = document.createElement('td'); td.append(el); return td; }));
      return tr;
    }));
  }
  function readForm() {
    for (const [id] of FIELDS) state.fields[id] = $(id).value;
    state.package = $('com-package').checked;
    state.thru = {source: $('com-thru').value, ports: $('com-thru-ports').value};
    for (const tr of $('com-rows').children) {
      const a = state.aggressors[Number(tr.dataset.index)];
      Object.assign(a, {kind: tr.querySelector('.com-kind').value, name: tr.querySelector('.com-name').value, source: tr.querySelector('.com-source').value, ports: tr.querySelector('.com-ports').value});
    }
    return state;
  }
  function writeForm(s) {
    state = structuredClone(s);
    for (const [id] of FIELDS) $(id).value = state.fields[id];
    $('com-package').checked = state.package;
    $('com-thru').replaceChildren(...options(state.thru.source)); $('com-thru-ports').value = state.thru.ports;
    renderRows(); controls();
  }
  // Called by the shell when Loss & channel's network list changes.
  function refresh() { readForm(); writeForm(state); }
  function controls() {
    for (const el of root.querySelectorAll('input, select, #com-add, #com-run, #com-save, #com-open, .com-remove')) el.disabled = busy;
    for (const id of ['com-package-lengths', 'com-package-more']) for (const el of $(id).querySelectorAll('input')) el.disabled = busy || !$('com-package').checked;
    $('com-cancel').disabled = !busy;
    $('com-export').disabled = busy || !receiptText || $('com-result').classList.contains('stale');
  }
  function stale() {
    if (!shown) return;
    $('com-result').classList.add('stale'); $('com-stale').hidden = false; $('com-export').disabled = true;
  }
  async function task(label, work) {
    if (busy) return;
    const from = root.contains(document.activeElement) ? document.activeElement : null;
    busy = true; controls(); say(label, 'busy');
    if (from) $('com-cancel').focus({preventScroll: true});
    try { await work(); }
    catch (error) { say(error.name === 'AbortError' ? 'Calculation cancelled. No result retained.' : error.message, 'error'); }
    finally {
      busy = false; controls();
      const now = document.activeElement;
      if (from?.isConnected && !from.disabled && (!now || now === document.body || now === $('com-cancel'))) from.focus({preventScroll: true});
    }
  }
  function clearResult() { shown = false; receiptText = ''; $('com-result').hidden = true; }
  function renderResult(r) {
    shown = true; $('com-result').hidden = false; $('com-result').classList.remove('stale'); $('com-stale').hidden = true;
    $('com-result-rows').replaceChildren(...resultRows(r).map(([label, value]) => {
      const tr = document.createElement('tr');
      const td = Object.assign(document.createElement('td'), {textContent: value}); td.setAttribute('data-i18n-skip', '');
      tr.append(Object.assign(document.createElement('th'), {scope: 'row', textContent: label}), td);
      return tr;
    }));
    drawPulse($('com-plot'), r.pulse);
    $('com-notes').replaceChildren(...r.notes.map(text => Object.assign(document.createElement('li'), {textContent: text})));
    controls();
  }
  const network = async id => { const s = find(id); if (!s) throw new Error('Choose the thru network in Loss & channel.'); return s.network(); };
  const documentText = async () => transport.run({action: 'com-document', document: await comDocument(readForm(), network)});
  const runLine = text => {
    const bytes = new TextEncoder().encode(text).length;
    return bytes <= 262144 ? 'Saved sipi-com-estimate.json. Run it with “sipi run FILE --output result.json”.'
      : `Saved sipi-com-estimate.json. It is larger than 256 KiB: run it with “sipi run FILE --max-input-bytes 8388608 --output result.json”.`;
  };

  $('com-rows').addEventListener('input', () => { readForm(); stale(); });
  $('com-rows').addEventListener('change', event => {
    if (event.target.classList.contains('com-source')) {
      const tr = event.target.closest('tr'); tr.querySelector('.com-ports').value = defaultPorts(event.target.value);
    }
    readForm(); stale();
  });
  $('com-rows').addEventListener('click', event => {
    if (!event.target.classList.contains('com-remove')) return;
    readForm(); state.aggressors.splice(Number(event.target.closest('tr').dataset.index), 1); renderRows(); controls(); stale();
  });
  $('com-add').addEventListener('click', () => {
    readForm();
    state.aggressors.push({kind: 'fext', name: `aggressor ${state.aggressors.length + 1}`, source: '', ports: ''});
    renderRows(); controls(); stale();
  });
  $('com-thru').addEventListener('change', () => { $('com-thru-ports').value = defaultPorts($('com-thru').value); readForm(); stale(); });
  $('com-package').addEventListener('change', () => { readForm(); controls(); stale(); });
  for (const el of root.querySelectorAll('.fields input, #com-thru-ports')) el.addEventListener('input', () => { readForm(); stale(); });
  $('com-run').addEventListener('click', () => task('Estimating COM in the engine…', async () => {
    clearResult();      // a new run replaces the shown result; a refused or stopped run leaves none
    const built = await documentText();
    const reply = await transport.run({action: 'com-run', text: built.document_text});
    const execution = reply.receipt.execution;
    if (execution.status !== 'complete') {
      clearResult();
      throw new Error(execution.error?.type === 'EyeCancelled' ? `Stopped by the ${built.document.budgets.max_seconds} s time budget: ${execution.error.message}`
        : execution.error?.message ?? 'The COM estimate did not complete.');
    }
    receiptText = reply.receipt_text; renderResult(execution.result);
    say('Calculated.', 'success');
  }));
  $('com-cancel').addEventListener('click', () => { cancel?.(); });
  $('com-save').addEventListener('click', () => task('Preparing the COM estimate file…', async () => {
    const built = await documentText();
    download('sipi-com-estimate.json', built.document_text + '\n');
    say(runLine(built.document_text + '\n'), 'success');
  }));
  $('com-export').addEventListener('click', () => { if (receiptText && !$('com-result').classList.contains('stale')) download('sipi-com-estimate-result.json', receiptText); });
  $('com-open').addEventListener('click', () => $('com-file').click());
  // A saved document's networks become choices of their own, so it opens unchanged.
  function load(doc, label) {
    const stamp = Date.now();
    const entry = (network, pairs, name) => {
      const item = {id: 'com-saved-' + stamp + '-' + saved.length, label: `${label} · ${name}`, ports: [...pairs.tx, ...pairs.rx], network: async () => network};
      saved.push(item); return item.id;
    };
    const ids = {thru: entry(doc.channel.thru.network, doc.channel.thru.pairs, 'thru'),
      fext: doc.channel.fext.map(a => entry(a.network, a.pairs, a.name)), next: doc.channel.next.map(a => entry(a.network, a.pairs, a.name))};
    writeForm(stateFromComDocument(doc, ids));
  }
  $('com-file').addEventListener('change', () => {
    const file = $('com-file').files[0]; $('com-file').value = ''; if (!file) return;
    task(`Reading ${file.name}…`, async () => {
      if (file.size > 12 * 1024 * 1024) throw new Error('COM estimate files must be at most 12 MiB.');
      const text = await file.text();
      const reply = await transport.run({action: 'com-open', text});
      load(reply.document, file.name);
      if (reply.kind === 'receipt') {
        if (reply.status !== 'complete') { clearResult(); throw new Error(reply.error?.message ?? 'The receipt records a failed COM estimate.'); }
        renderResult(reply.result);
        receiptText = reply.consistent ? text : ''; controls();
        say(reply.consistent ? `Opened ${file.name}: a result checked against its own input, not run again.`
          : 'Warning: the receipt does not match its own input or identity; do not rely on it.', reply.consistent ? 'success' : 'error');
      } else {
        clearResult();
        say(`Opened ${file.name}. Calculate to run it.`, 'success');
      }
    });
  });
  writeForm(defaultComState());
  return {refresh, state: () => readForm()};
}
