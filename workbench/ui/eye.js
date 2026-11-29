// Module 3, eye & signal quality: a saved NRZ eye analysis (sipi.eye/1) of a channel from
// module 2, run by the engine with the same receipt as `sipi run`. The page builds the
// document from the form, draws the returned pulse, bit-eye histogram, statistical-eye BER
// map and its bathtub slices, and lists the engine's diagnostics and warnings. Every number
// comes from the engine; the bathtubs are rows and columns of the engine's BER map.

export const EYE_SCHEMA = 'sipi.eye/1';

// Drive and observation for the ports of a channel: a near/far pair is driven and observed
// differentially, two ports end to end, otherwise the first port to the last.
export function linkPreset(ports) {
  const near = ports.filter(p => /^near:/.test(p)), far = ports.filter(p => /^far:/.test(p));
  const weights = {};
  for (const p of ports) weights[p] = {drive: '0', observe: '0', termination: '50'};
  if (ports.length === 4 && near.length === 2 && far.length === 2) {
    weights[near[0]].drive = '0.5'; weights[near[1]].drive = '-0.5';
    weights[far[0]].observe = '1'; weights[far[1]].observe = '-1';
  } else if (ports.length) {
    weights[ports[0]].drive = '1'; weights[ports.at(-1)].observe = '1';
  }
  return weights;
}
// The engine needs `given` when the data include 0 Hz and `extrapolate` when they do not.
export const dcMode = frequencies => frequencies?.length && frequencies[0] === 0 ? 'given' : 'extrapolate';

export function defaultState() {
  return {
    signal: {gbps: '10', samples_per_ui: '16', pattern: 'prbs', prbs_order: '7', prbs_bits: '', bits: '', swing_v: '0.8'},
    tx: {rise_ps: '30', ffe: false, ffe_taps: '-0.1, 0.9', ffe_main: '1'},
    rx: {ctle: false, dc_gain_db: '-3', fz_ghz: '2', fp1_ghz: '8', fp2_ghz: '20', dfe: false, dfe_taps: '2'},
    time: {window_ui: '64', pre_ui: '4', post_cursors: '50', dc: 'extrapolate', band_taper: '0.1'},
    bit: {on: true, voltage_bins: '128', block_bits: '4096'},
    stat: {on: true, target_ber: '1e-12', noise_mv: '1', rj_ui: '0.01', dj_ui: '0.05', sj_ui: '0', voltage_bins: '256', isi_oversample: '16'},
    budgets: {max_waveform_samples: String(2 ** 20), max_seconds: '30'},
    aggressors: [],
  };
}
const num = (text, what) => {
  const value = Number(String(text).trim());
  if (String(text).trim() === '' || !Number.isFinite(value)) throw new Error(`Enter a number for ${what}.`);
  return value;
};
const int = (text, what) => {
  const value = num(text, what);
  if (!Number.isInteger(value)) throw new Error(`Enter a whole number for ${what}.`);
  return value;
};
// The sipi.eye/1 document for a network object and the form state (display units → SI).
export function eyeDocument(network, link, s) {
  if (!network) throw new Error('Choose a channel from module 2.');
  const ports = Object.keys(link);
  const pick = key => Object.fromEntries(ports.map(p => [p, num(link[p][key], `the ${key} of ${p}`)]).filter(([, v]) => v !== 0));
  const drive = pick('drive'), observe = pick('observe');
  if (!Object.keys(drive).length) throw new Error('Drive at least one port.');
  if (!Object.keys(observe).length) throw new Error('Observe at least one port.');
  const pattern = s.signal.pattern === 'bits' ? {kind: 'bits', bits: String(s.signal.bits).replace(/\s+/g, '')}
    : {kind: 'prbs', order: int(s.signal.prbs_order, 'the PRBS order'), bits: String(s.signal.prbs_bits).trim() === '' ? null : int(s.signal.prbs_bits, 'the pattern length')};
  return {
    schema: EYE_SCHEMA, network,
    signal: {bit_rate_bps: num(s.signal.gbps, 'the bit rate') * 1e9, modulation: 'nrz', samples_per_ui: int(s.signal.samples_per_ui, 'samples per UI'), pattern, swing_v: num(s.signal.swing_v, 'the swing')},
    link: {drive, observe, terminations_ohms: Object.fromEntries(ports.map(p => [p, num(link[p].termination, `the termination of ${p}`)])), aggressors: s.aggressors},
    tx: {model: 'builtin', rise: {kind: 'gaussian', t20_80_s: num(s.tx.rise_ps, 'the rise time') * 1e-12},
      ffe: s.tx.ffe ? {taps: String(s.tx.ffe_taps).split(',').map(t => num(t, 'the FFE taps')), main: int(s.tx.ffe_main, 'the FFE main tap')} : null},
    rx: {ctle: s.rx.ctle ? {dc_gain_db: num(s.rx.dc_gain_db, 'the CTLE DC gain'), fz_hz: num(s.rx.fz_ghz, 'the CTLE zero') * 1e9,
      fp1_hz: num(s.rx.fp1_ghz, 'the first CTLE pole') * 1e9, fp2_hz: num(s.rx.fp2_ghz, 'the second CTLE pole') * 1e9} : null,
    dfe: s.rx.dfe ? {taps: int(s.rx.dfe_taps, 'the DFE taps'), phase: 'main-cursor'} : null},
    time_domain: {window_ui: int(s.time.window_ui, 'the window'), pre_ui: int(s.time.pre_ui, 'the pre-window'), post_cursors: int(s.time.post_cursors, 'post-cursors'),
      dc: s.time.dc, band_taper: num(s.time.band_taper, 'the band taper'), causality: 'report', passivity: 'report'},
    analysis: {
      bit_eye: s.bit.on ? {voltage_bins: int(s.bit.voltage_bins, 'bit-eye voltage bins'), block_bits: int(s.bit.block_bits, 'the block length')} : null,
      statistical_eye: s.stat.on ? {target_ber: num(s.stat.target_ber, 'the target BER'), noise_sigma_v: num(s.stat.noise_mv, 'the noise') * 1e-3,
        rj_ui: num(s.stat.rj_ui, 'RJ'), dj_ui: num(s.stat.dj_ui, 'DJ'), sj_ui: num(s.stat.sj_ui, 'SJ'),
        voltage_bins: int(s.stat.voltage_bins, 'statistical voltage bins'), isi_oversample: int(s.stat.isi_oversample, 'ISI oversampling')} : null,
    },
    budgets: {max_waveform_samples: int(s.budgets.max_waveform_samples, 'the waveform budget'), max_seconds: num(s.budgets.max_seconds, 'the time budget')},
  };
}
// Form state and link table for a saved document (the inverse of eyeDocument).
export function stateFromDocument(doc) {
  const g = v => String(Number(Number(v).toPrecision(12)));
  const d = defaultState(), a = doc.analysis;
  const ports = Object.keys(doc.link.terminations_ohms);
  const link = Object.fromEntries(ports.map(p => [p, {drive: g(doc.link.drive[p] ?? 0), observe: g(doc.link.observe[p] ?? 0), termination: g(doc.link.terminations_ohms[p])}]));
  const pattern = doc.signal.pattern;
  return {link, state: {
    signal: {gbps: g(doc.signal.bit_rate_bps / 1e9), samples_per_ui: String(doc.signal.samples_per_ui), pattern: pattern.kind,
      prbs_order: pattern.kind === 'prbs' ? String(pattern.order) : d.signal.prbs_order, prbs_bits: pattern.kind === 'prbs' && pattern.bits !== null ? String(pattern.bits) : '',
      bits: pattern.kind === 'bits' ? pattern.bits : '', swing_v: g(doc.signal.swing_v)},
    tx: {rise_ps: g(doc.tx.rise.t20_80_s * 1e12), ffe: Boolean(doc.tx.ffe), ffe_taps: doc.tx.ffe ? doc.tx.ffe.taps.map(g).join(', ') : d.tx.ffe_taps, ffe_main: doc.tx.ffe ? String(doc.tx.ffe.main) : d.tx.ffe_main},
    rx: {ctle: Boolean(doc.rx.ctle), dc_gain_db: doc.rx.ctle ? g(doc.rx.ctle.dc_gain_db) : d.rx.dc_gain_db, fz_ghz: doc.rx.ctle ? g(doc.rx.ctle.fz_hz / 1e9) : d.rx.fz_ghz,
      fp1_ghz: doc.rx.ctle ? g(doc.rx.ctle.fp1_hz / 1e9) : d.rx.fp1_ghz, fp2_ghz: doc.rx.ctle ? g(doc.rx.ctle.fp2_hz / 1e9) : d.rx.fp2_ghz,
      dfe: Boolean(doc.rx.dfe), dfe_taps: doc.rx.dfe ? String(doc.rx.dfe.taps) : d.rx.dfe_taps},
    time: {window_ui: String(doc.time_domain.window_ui), pre_ui: String(doc.time_domain.pre_ui), post_cursors: String(doc.time_domain.post_cursors), dc: doc.time_domain.dc, band_taper: g(doc.time_domain.band_taper)},
    bit: a.bit_eye ? {on: true, voltage_bins: String(a.bit_eye.voltage_bins), block_bits: String(a.bit_eye.block_bits)} : {...d.bit, on: false},
    stat: a.statistical_eye ? {on: true, target_ber: String(a.statistical_eye.target_ber), noise_mv: g(a.statistical_eye.noise_sigma_v * 1e3), rj_ui: g(a.statistical_eye.rj_ui),
      dj_ui: g(a.statistical_eye.dj_ui), sj_ui: g(a.statistical_eye.sj_ui), voltage_bins: String(a.statistical_eye.voltage_bins), isi_oversample: String(a.statistical_eye.isi_oversample)} : {...d.stat, on: false},
    budgets: {max_waveform_samples: String(doc.budgets.max_waveform_samples), max_seconds: g(doc.budgets.max_seconds)},
    aggressors: doc.link.aggressors,
  }};
}
// Bathtub curves are slices of the engine's BER map: BER against phase at the voltage
// nearest 0 V (the NRZ decision threshold) and against voltage at the best phase.
export function bathtubs(stat) {
  const iv = stat.voltage_v.reduce((best, v, i, all) => Math.abs(v) < Math.abs(all[best]) ? i : best, 0);
  const ip = stat.phase_ui.reduce((best, p, i, all) => Math.abs(p - stat.best_phase_ui) < Math.abs(all[best] - stat.best_phase_ui) ? i : best, 0);
  return {timing: {x: stat.phase_ui, ber: stat.ber.map(row => row[iv]), voltage_v: stat.voltage_v[iv]},
    voltage: {x: stat.voltage_v, ber: stat.ber[ip], phase_ui: stat.phase_ui[ip]}};
}
// log10 for display; a BER of exactly 0 is drawn at the floor and said so.
export const LOG_FLOOR = -30;
export const logBer = v => v > 0 ? Math.max(Math.log10(v), LOG_FLOOR) : LOG_FLOOR;
// Line segments where a grid crosses `level` (marching squares, linear interpolation).
// grid[i][j] at (xs[i], ys[j]); used only to outline the target BER on the drawn map.
export function contourSegments(grid, xs, ys, level) {
  const out = [];
  const at = (a, b, va, vb) => a + (b - a) * (level - va) / (vb - va);
  for (let i = 0; i + 1 < xs.length; i++) for (let j = 0; j + 1 < ys.length; j++) {
    const v = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]];
    const p = [[xs[i], ys[j]], [xs[i + 1], ys[j]], [xs[i + 1], ys[j + 1]], [xs[i], ys[j + 1]]];
    const cross = [];
    for (let k = 0; k < 4; k++) {
      const a = v[k], b = v[(k + 1) % 4];
      if ((a < level) !== (b < level)) cross.push([at(p[k][0], p[(k + 1) % 4][0], a, b), at(p[k][1], p[(k + 1) % 4][1], a, b)]);
    }
    for (let k = 0; k + 1 < cross.length; k += 2) out.push([...cross[k], ...cross[k + 1]]);
  }
  return out;
}

const NS = 'http://www.w3.org/2000/svg';
function node(name, attrs, text) {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
// A phase × voltage map as cells; `color` maps a value to a fill or null (not drawn).
function heatmap(svg, {xs, ys, value, color, xLabel, yLabel, overlay}) {
  const W = 760, H = 340, L = 64, R = 12, T = 12, B = 40;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.replaceChildren();
  const [x0, x1] = [xs[0], xs.at(-1)], [y0, y1] = [ys[0], ys.at(-1)];
  const X = x => L + (x - x0) / (x1 - x0 || 1) * (W - L - R), Y = y => T + (y1 - y) / (y1 - y0 || 1) * (H - T - B);
  const dx = (W - L - R) / Math.max(xs.length - 1, 1), dy = (H - T - B) / Math.max(ys.length - 1, 1);
  svg.append(node('rect', {x: L, y: T, width: W - L - R, height: H - T - B, class: 'eye-frame'}));
  const cells = node('g', {class: 'eye-cells'});
  for (let i = 0; i < xs.length; i++) for (let j = 0; j < ys.length; j++) {
    const fill = color(value(i, j)); if (!fill) continue;
    cells.append(node('rect', {x: (X(xs[i]) - dx / 2).toFixed(2), y: (Y(ys[j]) - dy / 2).toFixed(2), width: (dx + 0.6).toFixed(2), height: (dy + 0.6).toFixed(2), fill}));
  }
  svg.append(cells);
  if (overlay) for (const [a, b, c, d] of overlay) svg.append(node('line', {x1: X(a), y1: Y(b), x2: X(c), y2: Y(d), class: 'eye-contour'}));
  for (let k = 0; k <= 4; k++) {
    const xv = x0 + (x1 - x0) * k / 4, yv = y0 + (y1 - y0) * k / 4;
    svg.append(node('text', {x: X(xv), y: H - B + 16, class: 'plot-tick', 'text-anchor': 'middle'}, xv.toPrecision(3)));
    svg.append(node('text', {x: L - 6, y: Y(yv) + 4, class: 'plot-tick', 'text-anchor': 'end'}, yv.toPrecision(3)));
  }
  svg.append(node('text', {x: (L + W - R) / 2, y: H - 6, class: 'plot-label', 'text-anchor': 'middle'}, xLabel));
  svg.append(node('text', {x: 14, y: T + (H - T - B) / 2, class: 'plot-label', transform: `rotate(-90 14 ${T + (H - T - B) / 2})`, 'text-anchor': 'middle'}, yLabel));
}
// High BER is dark; the eye opening (BER below 1e-15) stays blank.
const BANDS = [[-3, '#4a1414'], [-6, '#8e2a22'], [-9, '#c4532f'], [-12, '#e9894a'], [-15, '#fbd9a4']];
export const berColor = lg => BANDS.find(([edge]) => lg >= edge)?.[1] ?? null;

export function mountEye(root, {transport, cancel, sources, plot, download}) {
  const field = (label, id, attrs = '') => `<label>${label}<input id="${id}" type="text" inputmode="decimal" autocomplete="off" ${attrs}></label>`;
  root.innerHTML = `<div class="channel catalog-main eye">
    <section class="panel" aria-labelledby="eye-title"><div class="panel-heading"><div><p class="eyebrow">EYE &amp; SIGNAL QUALITY</p><h1 id="eye-title">NRZ eye analysis</h1></div><span class="tag">ENGINE RESULTS</span></div>
      <p class="hint">The engine terminates the channel, forms the pulse response with the transmitter rise and equalization, then simulates the bit eye and the statistical eye (sipi.eye/1). Causality and passivity are reported, never repaired. Check the warnings below every result.</p>
      <p id="eye-status" class="status" role="status" aria-live="polite">Calculate a line, open a Touchstone file or build a cascade in Loss &amp; channel, then choose it here.</p>
      <h2>Channel &amp; link</h2>
      <div class="fields"><label>Channel<select id="eye-source"></select></label><label>Low-frequency data<select id="eye-dc"><option value="extrapolate">Extrapolate to 0 Hz</option><option value="given">Given at 0 Hz</option></select></label></div>
      <div class="table-scroll"><table class="eye-link"><thead><tr><th scope="col">Port</th><th scope="col">Drive · V/V</th><th scope="col">Observe weight</th><th scope="col">Termination · Ω</th></tr></thead><tbody id="eye-link"></tbody></table></div>
      <p class="hint">Drive weights scale the source EMF at each port; the observed voltage is the weighted sum of port voltages. Every port is terminated, also as the source impedance. <span id="eye-aggressors"></span></p>
      <h2>Signal</h2>
      <div class="fields">${field('Bit rate · Gb/s', 'eye-gbps')}${field('Samples per UI', 'eye-spu')}
        <label>Pattern<select id="eye-pattern"><option value="prbs">PRBS</option><option value="bits">Explicit bits</option></select></label>
        ${field('PRBS order', 'eye-prbs-order')}${field('Pattern length · bits', 'eye-prbs-bits', 'placeholder="one period"')}${field('Bits', 'eye-bits', 'placeholder="0110…"')}
        ${field('Swing · V peak-to-peak', 'eye-swing')}</div>
      <h2>Transmitter &amp; receiver</h2>
      <div class="fields">${field('Rise time 20–80 % · ps', 'eye-rise')}
        <label><span><input id="eye-ffe" type="checkbox"> Transmit FFE</span></label>${field('FFE taps', 'eye-ffe-taps', 'placeholder="-0.1, 0.9"')}${field('FFE main tap index', 'eye-ffe-main')}
        <label><span><input id="eye-ctle" type="checkbox"> Receive CTLE</span></label>${field('CTLE DC gain · dB', 'eye-ctle-dc')}${field('CTLE zero · GHz', 'eye-ctle-fz')}${field('CTLE pole 1 · GHz', 'eye-ctle-fp1')}${field('CTLE pole 2 · GHz', 'eye-ctle-fp2')}
        <label><span><input id="eye-dfe" type="checkbox"> Receive DFE</span></label>${field('DFE taps', 'eye-dfe-taps')}</div>
      <h2>Time grid, jitter &amp; analysis</h2>
      <div class="fields">${field('Window · UI', 'eye-window')}${field('Before the pulse · UI', 'eye-pre')}${field('Post-cursors used', 'eye-post')}${field('Band taper', 'eye-taper')}
        <label><span><input id="eye-bit" type="checkbox"> Bit eye</span></label>${field('Bit-eye voltage bins', 'eye-bit-bins')}${field('Block · bits', 'eye-bit-block')}
        <label><span><input id="eye-stat" type="checkbox"> Statistical eye</span></label>${field('Target BER', 'eye-ber')}${field('Noise σ · mV', 'eye-noise')}${field('RJ σ · UI', 'eye-rj')}${field('DJ · UI peak-to-peak', 'eye-dj')}${field('SJ · UI amplitude', 'eye-sj')}
        ${field('Statistical voltage bins', 'eye-stat-bins')}${field('ISI oversampling', 'eye-isi')}
        ${field('Waveform budget · samples', 'eye-max-samples')}${field('Time budget · s', 'eye-max-seconds')}</div>
      <p class="hint">The engine stops a run between bit blocks or statistical phases once the time budget is spent. Phones and small devices save the input for a computer instead of running it.</p>
      <div class="files"><button id="eye-run" class="primary" type="button">Calculate eye</button><button id="eye-cancel" type="button" disabled>Cancel calculation</button>
        <button id="eye-save" type="button">Save eye analysis</button><button id="eye-open" type="button">Open eye analysis or result…</button><button id="eye-export" type="button" disabled>Export result</button>
        <input id="eye-file" type="file" accept=".json,application/json" hidden></div>
    </section>
    <section class="panel" id="eye-result" hidden aria-labelledby="eye-result-heading"><h2 id="eye-result-heading">Eye results</h2>
      <p class="stale-note" id="eye-stale" hidden>Out of date: the inputs changed after this calculation. Calculate again; it cannot be exported.</p>
      <div id="eye-warnings" class="eye-warnings" role="alert" hidden></div>
      <div class="table-scroll"><table><thead><tr><th scope="col">Eye</th><th scope="col">Height · mV</th><th scope="col">Width · UI</th><th scope="col">Best phase · UI</th><th scope="col">DFE weights · mV</th></tr></thead><tbody id="eye-metrics"></tbody></table></div>
      <h3>Pulse response</h3><svg id="eye-pulse" class="ch-plot" role="img" aria-label="Pulse response"></svg>
      <h3>Bit eye</h3><svg id="eye-bit-map" class="ch-plot eye-map" role="img" aria-label="Bit eye histogram"></svg><p id="eye-bit-note" class="hint"></p>
      <h3>Statistical eye</h3><svg id="eye-ber-map" class="ch-plot eye-map" role="img" aria-label="Statistical eye BER map"></svg>
      <p class="hint eye-legend" id="eye-legend"></p>
      <h3>Bathtub curves</h3><svg id="eye-bathtub-t" class="ch-plot" role="img" aria-label="Timing bathtub"></svg><svg id="eye-bathtub-v" class="ch-plot" role="img" aria-label="Voltage bathtub"></svg>
      <p id="eye-bathtub-note" class="hint"></p>
      <details><summary>Engine diagnostics</summary><div class="table-scroll"><table><tbody id="eye-diag"></tbody></table></div><ul id="eye-notes" class="hint"></ul></details>
    </section></div>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('eye-status'); s.textContent = text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success'); };
  const IDS = {signal: {gbps: 'eye-gbps', samples_per_ui: 'eye-spu', pattern: 'eye-pattern', prbs_order: 'eye-prbs-order', prbs_bits: 'eye-prbs-bits', bits: 'eye-bits', swing_v: 'eye-swing'},
    tx: {rise_ps: 'eye-rise', ffe: 'eye-ffe', ffe_taps: 'eye-ffe-taps', ffe_main: 'eye-ffe-main'},
    rx: {ctle: 'eye-ctle', dc_gain_db: 'eye-ctle-dc', fz_ghz: 'eye-ctle-fz', fp1_ghz: 'eye-ctle-fp1', fp2_ghz: 'eye-ctle-fp2', dfe: 'eye-dfe', dfe_taps: 'eye-dfe-taps'},
    time: {window_ui: 'eye-window', pre_ui: 'eye-pre', post_cursors: 'eye-post', dc: 'eye-dc', band_taper: 'eye-taper'},
    bit: {on: 'eye-bit', voltage_bins: 'eye-bit-bins', block_bits: 'eye-bit-block'},
    stat: {on: 'eye-stat', target_ber: 'eye-ber', noise_mv: 'eye-noise', rj_ui: 'eye-rj', dj_ui: 'eye-dj', sj_ui: 'eye-sj', voltage_bins: 'eye-stat-bins', isi_oversample: 'eye-isi'},
    budgets: {max_waveform_samples: 'eye-max-samples', max_seconds: 'eye-max-seconds'}};
  let link = {}, aggressors = [], saved = [], result = null, receiptText = '', busy = false, sourceId = '';
  function writeForm(state) {
    for (const [group, ids] of Object.entries(IDS)) for (const [key, id] of Object.entries(ids)) {
      const el = $(id); if (el.type === 'checkbox') el.checked = Boolean(state[group][key]); else el.value = state[group][key];
    }
    aggressors = state.aggressors ?? [];
    $('eye-aggressors').textContent = aggressors.length ? `${aggressors.length} aggressors from the opened file are kept unchanged.` : '';
    toggles();
  }
  function readForm() {
    const state = {aggressors};
    for (const [group, ids] of Object.entries(IDS)) {
      state[group] = {};
      for (const [key, id] of Object.entries(ids)) { const el = $(id); state[group][key] = el.type === 'checkbox' ? el.checked : el.value; }
    }
    return state;
  }
  function toggles() {
    const off = (ids, on) => ids.forEach(id => { $(id).closest('label').classList.toggle('field-off', !on); $(id).disabled = busy || !on; });
    off(['eye-ffe-taps', 'eye-ffe-main'], $('eye-ffe').checked);
    off(['eye-ctle-dc', 'eye-ctle-fz', 'eye-ctle-fp1', 'eye-ctle-fp2'], $('eye-ctle').checked);
    off(['eye-dfe-taps'], $('eye-dfe').checked);
    off(['eye-bit-bins', 'eye-bit-block'], $('eye-bit').checked);
    off(['eye-ber', 'eye-noise', 'eye-rj', 'eye-dj', 'eye-sj', 'eye-stat-bins', 'eye-isi'], $('eye-stat').checked);
    const bits = $('eye-pattern').value === 'bits';
    off(['eye-prbs-order', 'eye-prbs-bits'], !bits); off(['eye-bits'], bits);
  }
  const all = () => [...sources(), ...saved];
  const chosen = () => all().find(s => s.id === $('eye-source').value);
  function renderLink() {
    $('eye-link').replaceChildren(...Object.entries(link).map(([port, w]) => {
      const tr = document.createElement('tr'), th = Object.assign(document.createElement('th'), {scope: 'row', textContent: port});
      tr.append(th, ...['drive', 'observe', 'termination'].map(key => {
        const td = document.createElement('td'), input = Object.assign(document.createElement('input'), {type: 'text', inputMode: 'decimal', value: w[key], autocomplete: 'off'});
        input.setAttribute('aria-label', `${port} ${key}`);
        input.addEventListener('input', () => { w[key] = input.value; stale(); });
        td.append(input); return td;
      }));
      return tr;
    }));
  }
  function selectSource() {
    const s = chosen(); sourceId = s?.id ?? '';
    link = s ? (s.link ? structuredClone(s.link) : linkPreset(s.ports)) : {};
    if (s?.frequency_hz) $('eye-dc').value = dcMode(s.frequency_hz);
    renderLink(); stale(); controls();
  }
  // Called by the shell when module 2's network list changes.
  function refresh() {
    const list = all(), keep = $('eye-source').value;
    $('eye-source').replaceChildren(...list.map(s => Object.assign(document.createElement('option'), {value: s.id, textContent: s.label})));
    if (list.some(s => s.id === keep)) $('eye-source').value = keep;
    if ($('eye-source').value !== sourceId) selectSource(); else controls();
  }
  function controls() {
    const ready = Boolean(chosen());
    for (const id of ['eye-run', 'eye-save']) $(id).disabled = busy || !ready;
    $('eye-open').disabled = busy; $('eye-cancel').disabled = !busy;
    $('eye-export').disabled = busy || !receiptText || $('eye-result').classList.contains('stale');
    for (const el of root.querySelectorAll('section:first-child input, section:first-child select')) if (!['eye-file'].includes(el.id)) el.disabled = busy;
    if (!busy) toggles();
  }
  function stale() {
    if (!result) return;
    $('eye-result').classList.add('stale'); $('eye-stale').hidden = false; $('eye-export').disabled = true;
  }
  async function documentText() {
    const s = chosen();
    const network = await s.network();
    return transport.run({action: 'eye-document', document: eyeDocument(network, link, readForm())});
  }
  async function task(label, work) {
    if (busy) return; busy = true; controls(); say(label, 'busy');
    try { await work(); }
    catch (error) {
      if (error.name === 'AbortError') say('Calculation cancelled. No result retained.', 'error');
      else say(error.message, 'error');
    } finally { busy = false; controls(); }
  }
  const mv = v => v === null || v === undefined ? '—' : (v * 1e3).toPrecision(4);
  const ui = v => v === null || v === undefined ? '—' : Number(v).toPrecision(4);
  function renderResult(r) {
    result = r; $('eye-result').hidden = false; $('eye-result').classList.remove('stale'); $('eye-stale').hidden = true;
    const warnings = r.diagnostics.warnings ?? [];
    $('eye-warnings').hidden = !warnings.length;
    $('eye-warnings').replaceChildren(Object.assign(document.createElement('strong'), {textContent: 'Engine warnings'}),
      // Engine warnings stay in the engine's words; the heading says so in either language.
      ...warnings.map(w => { const p = Object.assign(document.createElement('p'), {textContent: w}); p.setAttribute('data-i18n-skip', ''); p.lang = 'en'; return p; }));
    const rows = [['Peak distortion', r.peak_distortion], ['Bit eye', r.bit_eye], ['Statistical eye', r.statistical_eye]].filter(([, e]) => e);
    $('eye-metrics').replaceChildren(...rows.map(([name, e]) => {
      const tr = document.createElement('tr');
      tr.append(Object.assign(document.createElement('th'), {scope: 'row', textContent: name === 'Statistical eye' ? `${name} at BER ${e.target_ber}` : name}),
        ...[mv(e.height_v), ui(e.width_ui), ui(e.best_phase_ui), (e.dfe_weights_v ?? []).map(mv).join(', ') || '—'].map(t => Object.assign(document.createElement('td'), {textContent: t})));
      return tr;
    }));
    const p = r.pulse;
    plot($('eye-pulse'), [{name: 'Pulse response', x: p.time_s.map(t => t * 1e9), y: p.response_v_per_v}], {yLabel: 'V/V', xLabel: 'Time · ns', xScale: 1});
    // Bit eye: counts per phase and voltage bin, drawn on a log scale of the count.
    const b = r.bit_eye;
    if (b) {
      const centers = b.voltage_edges_v.slice(0, -1).map((v, k) => (v + b.voltage_edges_v[k + 1]) / 2 * 1e3);
      const peak = Math.max(1, ...b.histogram.flat());
      heatmap($('eye-bit-map'), {xs: b.phase_ui, ys: centers, value: (i, j) => b.histogram[i][j], xLabel: 'Phase · UI', yLabel: 'Voltage · mV',
        color: c => c > 0 ? `hsl(${200 - 160 * Math.log(c) / Math.log(peak)} 70% ${70 - 30 * Math.log(c) / Math.log(peak)}%)` : null});
      $('eye-bit-note').textContent = `${b.bits} bits simulated; colour shows how many samples fall in each phase and voltage bin.`;
    }
    $('eye-bit-map').closest('svg').previousElementSibling.hidden = !b; $('eye-bit-map').hidden = !b; $('eye-bit-note').hidden = !b;
    const s = r.statistical_eye;
    for (const id of ['eye-ber-map', 'eye-legend', 'eye-bathtub-t', 'eye-bathtub-v', 'eye-bathtub-note']) $(id).hidden = !s;
    $('eye-ber-map').previousElementSibling.hidden = !s; $('eye-bathtub-t').previousElementSibling.hidden = !s;
    if (s) {
      const logs = s.ber.map(row => row.map(logBer)), volts = s.voltage_v.map(v => v * 1e3);
      heatmap($('eye-ber-map'), {xs: s.phase_ui, ys: volts, value: (i, j) => logs[i][j], color: berColor, xLabel: 'Phase · UI', yLabel: 'Voltage · mV',
        overlay: contourSegments(logs, s.phase_ui, volts, Math.log10(s.target_ber))});
      $('eye-legend').textContent = `Colour bands from dark to light: BER of at least 1e-3, 1e-6, 1e-9, 1e-12 and 1e-15; blank below 1e-15. The outline is the target BER ${s.target_ber}. BER 0 is drawn at 1e${LOG_FLOOR}.`;
      const tubs = bathtubs(s);
      plot($('eye-bathtub-t'), [{name: `BER at ${(tubs.timing.voltage_v * 1e3).toPrecision(3)} mV`, x: tubs.timing.x, y: tubs.timing.ber.map(logBer)}], {yLabel: 'log10 BER', xLabel: 'Phase · UI', xScale: 1});
      plot($('eye-bathtub-v'), [{name: `BER at phase ${tubs.voltage.phase_ui.toPrecision(3)} UI`, x: tubs.voltage.x.map(v => v * 1e3), y: tubs.voltage.ber.map(logBer)}], {yLabel: 'log10 BER', xLabel: 'Voltage · mV', xScale: 1});
      $('eye-bathtub-note').textContent = 'Bathtubs are a row and a column of the engine BER map: against phase at the voltage nearest 0 V, and against voltage at the best phase.';
    }
    const d = r.diagnostics;
    const keys = ['passivity_max_sigma', 'reciprocity_max', 'dc_value', 'dc_method', 'fitted_delay_s', 'data_band_hz', 'nyquist_hz', 'band_edge_fraction',
      'precursor_energy_fraction', 'precursor_area_fraction', 'window_tail_energy_fraction', 'terminal_condition_max', 'max_abs_scd21', 'max_abs_sdc21'];
    $('eye-diag').replaceChildren(...keys.filter(k => k in d).map(k => {
      const tr = document.createElement('tr'), v = d[k];
      tr.append(Object.assign(document.createElement('th'), {scope: 'row', textContent: k}), Object.assign(document.createElement('td'), {textContent: typeof v === 'number' ? v.toPrecision(6) : v === null ? '—' : String(v)}));
      return tr;
    }));
    $('eye-notes').replaceChildren(...(d.notes ?? []).map(n => Object.assign(document.createElement('li'), {textContent: n})));
    controls();
  }
  // A saved document's channel becomes a choice of its own, so it opens unchanged.
  function load(doc, label) {
    const form = stateFromDocument(doc);
    const entry = {id: `saved-${Date.now()}`, label: `${label} · ${doc.network.kind}`, ports: Object.keys(form.link), link: form.link, network: async () => doc.network};
    saved.push(entry);
    refresh(); $('eye-source').value = entry.id; sourceId = entry.id; link = structuredClone(form.link); renderLink();
    writeForm(form.state);
  }

  $('eye-source').addEventListener('change', selectSource);
  for (const el of root.querySelectorAll('section:first-child input:not([type=file]), section:first-child select'))
    if (el.id !== 'eye-source') el.addEventListener(el.tagName === 'SELECT' || el.type === 'checkbox' ? 'change' : 'input', () => { stale(); toggles(); });
  $('eye-run').addEventListener('click', () => task('Calculating the eye in the engine…', async () => {
    const built = await documentText();
    const reply = await transport.run({action: 'eye-run', text: built.document_text});
    const execution = reply.receipt.execution;
    if (execution.status !== 'complete') {
      result = null; receiptText = ''; $('eye-result').hidden = true;
      throw new Error(execution.error?.type === 'EyeCancelled' ? `Stopped by the ${built.document.budgets.max_seconds} s time budget: ${execution.error.message}` : execution.error?.message ?? 'The eye analysis did not complete.');
    }
    receiptText = reply.receipt_text; renderResult(execution.result);
    say(`Eye calculated: ${(execution.result.diagnostics.warnings ?? []).length} engine warnings.`, (execution.result.diagnostics.warnings ?? []).length ? '' : 'success');
  }));
  $('eye-cancel').addEventListener('click', () => { cancel?.(); });
  $('eye-save').addEventListener('click', () => task('Preparing the eye analysis file…', async () => {
    const built = await documentText();
    download('sipi-eye.json', built.document_text + '\n');
    say(built.controls.max_input_bytes > 262144
      ? `Saved sipi-eye.json. It is larger than 256 KiB: run it with “sipi run FILE --max-input-bytes ${built.controls.max_input_bytes} --output result.json”.`
      : 'Saved sipi-eye.json. Run it with “sipi run FILE --output result.json”.', 'success');
  }));
  $('eye-export').addEventListener('click', () => { if (receiptText && !$('eye-result').classList.contains('stale')) download('sipi-eye-result.json', receiptText); });
  $('eye-open').addEventListener('click', () => $('eye-file').click());
  $('eye-file').addEventListener('change', () => {
    const file = $('eye-file').files[0]; $('eye-file').value = ''; if (!file) return;
    task(`Reading ${file.name}…`, async () => {
      if (file.size > 12 * 1024 * 1024) throw new Error('Eye files must be at most 12 MiB.');
      const text = await file.text();
      const reply = await transport.run({action: 'eye-open', text});
      load(reply.document, file.name);
      if (reply.kind === 'receipt') {
        if (reply.status !== 'complete') throw new Error(reply.error?.message ?? 'The receipt records a failed eye analysis.');
        receiptText = reply.consistent ? text : '';
        renderResult(reply.result);
        say(reply.consistent ? `Opened ${file.name}: a result checked against its own input, not run again.`
          : 'Warning: the receipt does not match its own input or identity; do not rely on it.', reply.consistent ? 'success' : 'error');
      } else {
        result = null; receiptText = ''; $('eye-result').hidden = true;
        say(`Opened ${file.name}. Calculate to run it.`, 'success');
      }
    });
  });
  writeForm(defaultState()); refresh();
  return {refresh};
}
