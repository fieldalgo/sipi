// Module 3, eye & signal quality: a saved NRZ or PAM4 eye analysis (sipi.eye/1) of a channel from
// module 2, run by the engine with the same receipt as `sipi run`. The page builds the
// document from the form, draws the returned pulse, bit-eye histogram, statistical-eye BER
// map and its bathtub slices, and lists the engine's diagnostics and warnings. Every number
// comes from the engine; the bathtubs are rows and columns of the engine's BER map.

import {mountIbis} from './ibis.js';
import {mountAmi} from './ami.js';
import {dcOptionsHtml, chooseDc, dcChoiceText, dcNoteKind, DC_GUIDANCE} from './dc.js';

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
    signal: {gbps: '10', modulation: 'nrz', inner_level: '0.333333333333', samples_per_ui: '16', pattern: 'prbs', prbs_order: '7', prbs_bits: '', bits: '', swing_v: '0.8'},
    tx: {rise_ps: '30', ffe: false, ffe_taps: '-0.1, 0.9', ffe_main: '1'},
    rx: {ctle: false, dc_gain_db: '-3', fz_ghz: '2', fp1_ghz: '8', fp2_ghz: '20', dc_gain2_db: '', f_lf_ghz: '', dfe: false, dfe_taps: '2', dfe_limit: ''},
    time: {window_ui: '64', pre_ui: '4', post_cursors: '50', dc: 'auto', band_taper: '0.1'},
    bit: {on: true, voltage_bins: '128', block_bits: '4096'},
    stat: {on: true, target_ber: '1e-12', noise_mv: '1', rj_ui: '0.01', dj_ui: '0.05', sj_ui: '0', voltage_bins: '256', isi_oversample: '16'},
    budgets: {max_waveform_samples: String(2 ** 20), max_seconds: '30'},
    edge: {on: false, rj_ui: '0.01', dj_ui: '0', sj_ui: '0', sj_mhz: '0', seed: '1'},
    mask: {on: false, kind: 'hexagon', width_ui: '0.4', height_mv: '100', flat_ui: '0.2', points: '-0.2, 0; 0, -50; 0.2, 0; 0, 50', centre_ui: '0'},
    search: {on: false, ctle_gains: '', ffe: '', objective: 'peak-distortion', ctle_gains2: '', ctle_fz: '', ctle_fp1: '', ctle_fp2: '', dfe_taps: ''},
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
// Mask shape: a hexagon (width, height, flat top) or a simple polygon (convex or not, containing
// the centre) of "UI, mV" points relative to the eye centre, separated by semicolons.
export function maskShape(m) {
  if (m.kind === 'hexagon') return {kind: 'hexagon', width_ui: num(m.width_ui, 'the mask width'), height_v: num(m.height_mv, 'the mask height') * 1e-3, flat_ui: num(m.flat_ui, 'the mask flat top')};
  const points = String(m.points).split(';').map(t => t.trim()).filter(Boolean).map(pair => {
    const [ui, mv] = pair.split(',').map(t => t.trim());
    if (ui === undefined || mv === undefined) throw new Error('Enter mask points as “UI, mV” pairs separated by semicolons.');
    return [num(ui, 'a mask point'), num(mv, 'a mask point') * 1e-3];
  });
  return {kind: 'polygon', points};
}
// Aggressors: form rows (drive as "port=weight, …"; an empty bit rate is synchronous with
// the victim, a bit rate makes the aggressor asynchronous) and their engine objects.
export function aggressorDoc(row) {
  const name = String(row.name).trim();
  const drive = Object.fromEntries(String(row.drive).split(',').map(t => t.trim()).filter(Boolean).map(pair => {
    const [port, weight] = pair.split('=').map(t => t.trim());
    if (!port || weight === undefined) throw new Error(`Enter the drive of aggressor ${name} as “port=weight” pairs.`);
    return [port, num(weight, `the drive of aggressor ${name}`)];
  }));
  const pattern = row.pattern === 'bits' ? {kind: 'bits', bits: String(row.bits).replace(/\s+/g, '')}
    : {kind: 'prbs', order: int(row.order, `the PRBS order of aggressor ${name}`), bits: String(row.length).trim() === '' ? null : int(row.length, `the pattern length of aggressor ${name}`)};
  // Jitter (optional): a group with any value filled in is present; its empty numbers are 0.
  const blank = v => String(v ?? '').trim() === '';
  const or0 = (v, what, scale = 1) => blank(v) ? 0 : num(v, what) * scale;
  const edge = ['ej_rj', 'ej_dj', 'ej_sj', 'ej_mhz', 'ej_seed'].some(k => !blank(row[k]));
  const timing = ['tj_rj', 'tj_dj', 'tj_sj'].some(k => !blank(row[k]));
  return {name, drive, pattern, offset_ui: num(row.offset_ui, `the offset of aggressor ${name}`), swing_v: num(row.swing_v, `the swing of aggressor ${name}`),
    ...(String(row.gbps).trim() === '' ? {} : {bit_rate_bps: num(row.gbps, `the bit rate of aggressor ${name}`) * 1e9}),
    ...(edge ? {edge_jitter: {rj_ui: or0(row.ej_rj, `the edge RJ of aggressor ${name}`), dj_ui: or0(row.ej_dj, `the edge DJ of aggressor ${name}`),
      sj_ui: or0(row.ej_sj, `the edge SJ of aggressor ${name}`), sj_frequency_hz: or0(row.ej_mhz, `the edge SJ frequency of aggressor ${name}`, 1e6),
      seed: int(row.ej_seed ?? '', `the edge-jitter seed of aggressor ${name}`)}} : {}),
    ...(timing ? {timing_jitter: {rj_ui: or0(row.tj_rj, `the timing RJ of aggressor ${name}`), dj_ui: or0(row.tj_dj, `the timing DJ of aggressor ${name}`),
      sj_ui: or0(row.tj_sj, `the timing SJ of aggressor ${name}`)}} : {})};
}
export function aggressorRow(a) {
  const g = v => String(Number(Number(v).toPrecision(12)));
  return {name: a.name, drive: Object.entries(a.drive).map(([p, w]) => `${p}=${g(w)}`).join(', '), pattern: a.pattern.kind,
    order: a.pattern.kind === 'prbs' ? String(a.pattern.order) : '9', length: a.pattern.kind === 'prbs' && a.pattern.bits !== null ? String(a.pattern.bits) : '',
    bits: a.pattern.kind === 'bits' ? a.pattern.bits : '', offset_ui: g(a.offset_ui), swing_v: g(a.swing_v), gbps: a.bit_rate_bps === undefined ? '' : g(a.bit_rate_bps / 1e9),
    ...(a.edge_jitter ? {ej_rj: g(a.edge_jitter.rj_ui), ej_dj: g(a.edge_jitter.dj_ui), ej_sj: g(a.edge_jitter.sj_ui), ej_mhz: g(a.edge_jitter.sj_frequency_hz / 1e6), ej_seed: String(a.edge_jitter.seed)}
      : {}),
    ...(a.timing_jitter ? {tj_rj: g(a.timing_jitter.rj_ui), tj_dj: g(a.timing_jitter.dj_ui), tj_sj: g(a.timing_jitter.sj_ui)} : {})};
}
// Mask outline for drawing, in UI and mV around an engine mask result's centre;
// the hexagon has the engine's EyeMask.hexagon vertices.
export function maskOutline(shape, result) {
  const pts = shape.kind === 'hexagon'
    ? (shape.flat_ui === 0 ? [[-shape.width_ui / 2, 0], [0, -shape.height_v / 2], [shape.width_ui / 2, 0], [0, shape.height_v / 2]]
      : [[-shape.width_ui / 2, 0], [-shape.flat_ui / 2, -shape.height_v / 2], [shape.flat_ui / 2, -shape.height_v / 2], [shape.width_ui / 2, 0], [shape.flat_ui / 2, shape.height_v / 2], [-shape.flat_ui / 2, shape.height_v / 2]])
    : shape.points;
  return pts.map(([u, v]) => [result.centre_phase_ui + u, (result.centre_v + v) * 1e3]);
}
// Equalization search: a CTLE DC-gain list (dB) and FFE candidates, one per line as
// "taps | main tap"; an empty list leaves that part fixed (null). The optional lists (second CTLE
// gain in dB, zeros and poles in GHz, DFE tap counts) are written only when filled in, so other
// documents keep their bytes.
const numbers = (text, what, scale = 1) => String(text ?? '').trim() === '' ? null : String(text).split(',').map(t => num(t, what) * scale);
export function searchBlock(q) {
  const gains = numbers(q.ctle_gains, 'the CTLE gain list');
  const lines = String(q.ffe).split('\n').map(t => t.trim()).filter(Boolean);
  const ffe = lines.length ? lines.map(line => {
    const [taps, main] = line.split('|').map(t => t.trim());
    if (main === undefined) throw new Error('Enter each FFE candidate as “taps | main tap”.');
    return {taps: taps.split(',').map(t => num(t, 'the FFE candidates')), main: int(main, 'the FFE main tap')};
  }) : null;
  const lists = {
    ctle_dc_gain2_db: numbers(q.ctle_gains2, 'the second CTLE gain list'),
    ctle_fz_hz: numbers(q.ctle_fz, 'the CTLE zero list', 1e9),
    ctle_fp1_hz: numbers(q.ctle_fp1, 'the first CTLE pole list', 1e9),
    ctle_fp2_hz: numbers(q.ctle_fp2, 'the second CTLE pole list', 1e9),
    dfe_taps: String(q.dfe_taps ?? '').trim() === '' ? null : String(q.dfe_taps).split(',').map(t => int(t, 'the DFE tap counts')),
  };
  const extra = Object.fromEntries(Object.entries(lists).filter(([, v]) => v !== null));
  if (!gains && !ffe && !Object.keys(extra).length) throw new Error('Enter CTLE gains, poles, FFE candidates or DFE tap counts to search.');
  return {ctle_dc_gain_db: gains, ffe, objective: q.objective, ...extra};
}
// The receiver blocks: the CTLE (with the optional low-frequency pair) and the DFE (with the
// optional tap limit), each absent from the document unless filled in.
function ctleBlock(rx) {
  const second = [String(rx.dc_gain2_db ?? '').trim(), String(rx.f_lf_ghz ?? '').trim()];
  if ((second[0] === '') !== (second[1] === '')) throw new Error('Enter both the second CTLE gain and its pole-zero frequency, or neither.');
  return {dc_gain_db: num(rx.dc_gain_db, 'the CTLE DC gain'), fz_hz: num(rx.fz_ghz, 'the CTLE zero') * 1e9,
    fp1_hz: num(rx.fp1_ghz, 'the first CTLE pole') * 1e9, fp2_hz: num(rx.fp2_ghz, 'the second CTLE pole') * 1e9,
    ...(second[0] === '' ? {} : {dc_gain2_db: num(second[0], 'the second CTLE gain'), f_lf_hz: num(second[1], 'the CTLE pole-zero frequency') * 1e9})};
}
function dfeBlock(rx) {
  const limit = numbers(rx.dfe_limit, 'the DFE tap limit');
  return {taps: int(rx.dfe_taps, 'the DFE taps'), phase: 'main-cursor', ...(limit === null ? {} : {limit: limit.length === 1 ? limit[0] : limit})};
}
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
    signal: {bit_rate_bps: num(s.signal.gbps, 'the bit rate') * 1e9, modulation: s.signal.modulation, samples_per_ui: int(s.signal.samples_per_ui, 'samples per UI'), pattern, swing_v: num(s.signal.swing_v, 'the swing'),
      // The pam4 block exists only for PAM4 (an NRZ document keeps the engine's NRZ bytes).
      ...(s.signal.modulation === 'pam4' ? {pam4: {inner_level: s.signal.inner_level === '0.333333333333' ? 1 / 3 : num(s.signal.inner_level, 'the inner level')}} : {})},
    link: {drive, observe, terminations_ohms: Object.fromEntries(ports.map(p => [p, num(link[p].termination, `the termination of ${p}`)])), aggressors: s.aggressors.map(aggressorDoc)},
    tx: {model: 'builtin', rise: {kind: 'gaussian', t20_80_s: num(s.tx.rise_ps, 'the rise time') * 1e-12},
      ffe: s.tx.ffe ? {taps: String(s.tx.ffe_taps).split(',').map(t => num(t, 'the FFE taps')), main: int(s.tx.ffe_main, 'the FFE main tap')} : null,
      // Optional engine blocks are absent unless used, so other documents keep their bytes.
      ...(s.edge?.on ? {edge_jitter: {rj_ui: num(s.edge.rj_ui, 'the edge RJ'), dj_ui: num(s.edge.dj_ui, 'the edge DJ'), sj_ui: num(s.edge.sj_ui, 'the edge SJ'),
        sj_frequency_hz: num(s.edge.sj_mhz, 'the SJ frequency') * 1e6, seed: int(s.edge.seed, 'the seed')}} : {})},
    rx: {ctle: s.rx.ctle ? ctleBlock(s.rx) : null, dfe: s.rx.dfe ? dfeBlock(s.rx) : null},
    time_domain: {window_ui: int(s.time.window_ui, 'the window'), pre_ui: int(s.time.pre_ui, 'the pre-window'), post_cursors: int(s.time.post_cursors, 'post-cursors'),
      dc: s.time.dc === 'auto' ? 'extrapolate' : s.time.dc, band_taper: num(s.time.band_taper, 'the band taper'), causality: 'report', passivity: 'report'},
    analysis: {
      bit_eye: s.bit.on ? {voltage_bins: int(s.bit.voltage_bins, 'bit-eye voltage bins'), block_bits: int(s.bit.block_bits, 'the block length')} : null,
      statistical_eye: s.stat.on ? {target_ber: num(s.stat.target_ber, 'the target BER'), noise_sigma_v: num(s.stat.noise_mv, 'the noise') * 1e-3,
        rj_ui: num(s.stat.rj_ui, 'RJ'), dj_ui: num(s.stat.dj_ui, 'DJ'), sj_ui: num(s.stat.sj_ui, 'SJ'),
        voltage_bins: int(s.stat.voltage_bins, 'statistical voltage bins'), isi_oversample: int(s.stat.isi_oversample, 'ISI oversampling')} : null,
      ...(s.mask?.on ? {mask: {shape: maskShape(s.mask), centre_ui: num(s.mask.centre_ui, 'the mask centre')}} : {}),
      ...(s.search?.on ? {equalization_search: searchBlock(s.search)} : {}),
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
    signal: {gbps: g(doc.signal.bit_rate_bps / 1e9), modulation: doc.signal.modulation,
      inner_level: doc.signal.pam4 ? (doc.signal.pam4.inner_level === 1 / 3 ? d.signal.inner_level : g(doc.signal.pam4.inner_level)) : d.signal.inner_level,
      samples_per_ui: String(doc.signal.samples_per_ui), pattern: pattern.kind,
      prbs_order: pattern.kind === 'prbs' ? String(pattern.order) : d.signal.prbs_order, prbs_bits: pattern.kind === 'prbs' && pattern.bits !== null ? String(pattern.bits) : '',
      bits: pattern.kind === 'bits' ? pattern.bits : '', swing_v: g(doc.signal.swing_v)},
    tx: {rise_ps: g(doc.tx.rise.t20_80_s * 1e12), ffe: Boolean(doc.tx.ffe), ffe_taps: doc.tx.ffe ? doc.tx.ffe.taps.map(g).join(', ') : d.tx.ffe_taps, ffe_main: doc.tx.ffe ? String(doc.tx.ffe.main) : d.tx.ffe_main},
    rx: {ctle: Boolean(doc.rx.ctle), dc_gain_db: doc.rx.ctle ? g(doc.rx.ctle.dc_gain_db) : d.rx.dc_gain_db, fz_ghz: doc.rx.ctle ? g(doc.rx.ctle.fz_hz / 1e9) : d.rx.fz_ghz,
      fp1_ghz: doc.rx.ctle ? g(doc.rx.ctle.fp1_hz / 1e9) : d.rx.fp1_ghz, fp2_ghz: doc.rx.ctle ? g(doc.rx.ctle.fp2_hz / 1e9) : d.rx.fp2_ghz,
      dc_gain2_db: doc.rx.ctle?.dc_gain2_db !== undefined ? g(doc.rx.ctle.dc_gain2_db) : '', f_lf_ghz: doc.rx.ctle?.f_lf_hz !== undefined ? g(doc.rx.ctle.f_lf_hz / 1e9) : '',
      dfe: Boolean(doc.rx.dfe), dfe_taps: doc.rx.dfe ? String(doc.rx.dfe.taps) : d.rx.dfe_taps,
      dfe_limit: doc.rx.dfe?.limit === undefined ? '' : [doc.rx.dfe.limit].flat().map(g).join(', ')},
    time: {window_ui: String(doc.time_domain.window_ui), pre_ui: String(doc.time_domain.pre_ui), post_cursors: String(doc.time_domain.post_cursors), dc: doc.time_domain.dc, band_taper: g(doc.time_domain.band_taper)},
    bit: a.bit_eye ? {on: true, voltage_bins: String(a.bit_eye.voltage_bins), block_bits: String(a.bit_eye.block_bits)} : {...d.bit, on: false},
    stat: a.statistical_eye ? {on: true, target_ber: String(a.statistical_eye.target_ber), noise_mv: g(a.statistical_eye.noise_sigma_v * 1e3), rj_ui: g(a.statistical_eye.rj_ui),
      dj_ui: g(a.statistical_eye.dj_ui), sj_ui: g(a.statistical_eye.sj_ui), voltage_bins: String(a.statistical_eye.voltage_bins), isi_oversample: String(a.statistical_eye.isi_oversample)} : {...d.stat, on: false},
    budgets: {max_waveform_samples: String(doc.budgets.max_waveform_samples), max_seconds: g(doc.budgets.max_seconds)},
    aggressors: doc.link.aggressors.map(aggressorRow),
    edge: doc.tx.edge_jitter ? {on: true, rj_ui: g(doc.tx.edge_jitter.rj_ui), dj_ui: g(doc.tx.edge_jitter.dj_ui), sj_ui: g(doc.tx.edge_jitter.sj_ui),
      sj_mhz: g(doc.tx.edge_jitter.sj_frequency_hz / 1e6), seed: String(doc.tx.edge_jitter.seed)} : {...d.edge},
    mask: a.mask ? {on: true, centre_ui: g(a.mask.centre_ui), kind: a.mask.shape.kind,
      width_ui: a.mask.shape.kind === 'hexagon' ? g(a.mask.shape.width_ui) : d.mask.width_ui, height_mv: a.mask.shape.kind === 'hexagon' ? g(a.mask.shape.height_v * 1e3) : d.mask.height_mv,
      flat_ui: a.mask.shape.kind === 'hexagon' ? g(a.mask.shape.flat_ui) : d.mask.flat_ui,
      points: a.mask.shape.kind === 'polygon' ? a.mask.shape.points.map(([u, v]) => `${g(u)}, ${g(v * 1e3)}`).join('; ') : d.mask.points} : {...d.mask},
    search: a.equalization_search ? {on: true, objective: a.equalization_search.objective,
      ctle_gains: a.equalization_search.ctle_dc_gain_db ? a.equalization_search.ctle_dc_gain_db.map(g).join(', ') : '',
      ffe: a.equalization_search.ffe ? a.equalization_search.ffe.map(c => `${c.taps.map(g).join(', ')} | ${c.main}`).join('\n') : '',
      ctle_gains2: (a.equalization_search.ctle_dc_gain2_db ?? []).map(g).join(', '),
      ctle_fz: (a.equalization_search.ctle_fz_hz ?? []).map(v => g(v / 1e9)).join(', '),
      ctle_fp1: (a.equalization_search.ctle_fp1_hz ?? []).map(v => g(v / 1e9)).join(', '),
      ctle_fp2: (a.equalization_search.ctle_fp2_hz ?? []).map(v => g(v / 1e9)).join(', '),
      dfe_taps: (a.equalization_search.dfe_taps ?? []).join(', ')} : {...d.search},
  }};
}
// The CTLE zero/poles and DFE tap count a search candidate carries, when they were searched.
export function candidateSetting(c) {
  const parts = [];
  if (c.ctle) {
    const ghz = v => String(Number((v / 1e9).toPrecision(6)));
    parts.push(`fz ${ghz(c.ctle.fz_hz)} · fp1 ${ghz(c.ctle.fp1_hz)} · fp2 ${ghz(c.ctle.fp2_hz)} GHz`);
    if (c.ctle.dc_gain2_db !== undefined) parts.push(`${c.ctle.dc_gain2_db} dB @ ${ghz(c.ctle.f_lf_hz)} GHz`);
  }
  if (c.dfe_taps !== undefined) parts.push(`DFE ${c.dfe_taps}`);
  return parts.join('; ') || '—';
}
// One eye of a statistical-eye result: NRZ has one map around 0 V; PAM4 has a lower,
// middle and upper map, each around the midpoint of its two levels.
export function statEye(stat, k = 1) {
  if (!stat.eyes) return {ber: stat.ber, best_phase_ui: stat.best_phase_ui, height_v: stat.height_v, width_ui: stat.width_ui, threshold_v: 0};
  const e = stat.eyes[k];
  return {ber: stat.ber[k], ...e, threshold_v: (stat.levels_v[k] + stat.levels_v[k + 1]) / 2};
}
// Bathtub curves are slices of the engine's BER map: BER against phase at the voltage
// nearest the eye's threshold (0 V for NRZ) and against voltage at the eye's best phase.
export function bathtubs(stat, k = 1) {
  const eye = statEye(stat, k);
  const iv = stat.voltage_v.reduce((best, v, i, all) => Math.abs(v - eye.threshold_v) < Math.abs(all[best] - eye.threshold_v) ? i : best, 0);
  const ip = stat.phase_ui.reduce((best, p, i, all) => Math.abs(p - eye.best_phase_ui) < Math.abs(all[best] - eye.best_phase_ui) ? i : best, 0);
  return {timing: {x: stat.phase_ui, ber: eye.ber.map(row => row[iv]), voltage_v: stat.voltage_v[iv]},
    voltage: {x: stat.voltage_v, ber: eye.ber[ip], phase_ui: stat.phase_ui[ip]}, eye};
}
// The kind of an engine warning, for a guidance line in the interface language.
export function warningKind(text) {
  if (/^sigma_max\(S\)/.test(text)) return 'passivity';
  if (/^precursor area fraction/.test(text)) return 'causality';
  if (/^window tail energy fraction/.test(text)) return 'window';
  if (/^the shaped transfer is still/.test(text)) return 'band-edge';
  return dcNoteKind(text) ?? 'other';
}
export const WARNING_GUIDANCE = {
  passivity: 'Passivity: the sampled network gains energy at some frequency. Check the file or the model; the engine does not repair it.',
  causality: 'Causality: the response arrives before t = 0. Check for a noncausal loss model, data without delay, a short window or a short pre-window.',
  window: 'Window length: the response has not decayed at the end of the window. Lengthen the window.',
  'band-edge': 'Band edge: the data end while the shaped signal is still significant. Extend the data band or slow the transmitter rise.',
  other: 'Engine warning: read it before relying on the result.',
  ...DC_GUIDANCE,
};
// Cost of an eye run for the device hand-off: simulated waveform samples and statistical
// grid size, and channels that solve fields again. Thresholds are for the browser engine.
export const EYE_LIGHT_SAMPLES = 2 ** 18, EYE_LIGHT_STAT = 2 ** 14, EYE_LIGHT_EDGE = 2 ** 22;
export function eyeCost(doc) {
  const p = doc?.signal?.pattern, spu = doc?.signal?.samples_per_ui ?? 0;
  const bits = p?.kind === 'bits' ? String(p.bits).length : p?.kind === 'prbs' ? (p.bits ?? 2 ** p.order - 1) : Infinity;
  const stat = doc?.analysis?.statistical_eye;
  // Only line extractions (also nested in assemblies or transforms) solve fields again.
  const fields = v => Array.isArray(v) ? v.some(fields) : v && typeof v === 'object' ? ['transmission-line', 'volume-line'].includes(v.kind) || Object.values(v).some(fields) : false;
  const solves = fields(doc?.network);
  // A search repeats the work per candidate; edge jitter costs symbols × samples per pattern.
  const q = doc?.analysis?.equalization_search;
  const candidates = q ? (q.ctle_dc_gain_db?.length ?? 1) * (q.ffe?.length ?? 1) : 1;
  const edge = doc?.tx?.edge_jitter ? bits * bits * spu / 2 : 0;
  return solves || bits * spu * candidates > EYE_LIGHT_SAMPLES || edge > EYE_LIGHT_EDGE
    || (stat ? stat.voltage_bins * stat.isi_oversample * (q?.objective === 'statistical' ? candidates : 1) > EYE_LIGHT_STAT : false) ? 'heavy' : 'light';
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
export function heatmap(svg, {xs, ys, value, color, xLabel, yLabel, overlay, polygons = []}) {
  const W = 760, H = 340, L = 64, R = 12, T = 12, B = 40;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.replaceChildren();
  const [x0, x1] = [xs[0], xs.at(-1)], [y0, y1] = [ys[0], ys.at(-1)];
  const X = x => L + (x - x0) / (x1 - x0 || 1) * (W - L - R), Y = y => T + (y1 - y) / (y1 - y0 || 1) * (H - T - B);
  const dx = (W - L - R) / Math.max(xs.length - 1, 1), dy = (H - T - B) / Math.max(ys.length - 1, 1);
  svg.append(node('rect', {x: L, y: T, width: W - L - R, height: H - T - B, class: 'eye-frame'}));
  // Cells are pixels of a canvas (one per phase and voltage bin), stretched over the plot;
  // axes, labels and outlines stay SVG.
  const canvas = document.createElement('canvas'); canvas.width = xs.length; canvas.height = ys.length;
  const ctx = canvas.getContext('2d'), image = ctx.createImageData(xs.length, ys.length);
  let painted = 0;
  for (let i = 0; i < xs.length; i++) for (let j = 0; j < ys.length; j++) {
    const fill = color(value(i, j)); if (!fill) continue;
    const [r, g, b] = fill, k = ((ys.length - 1 - j) * xs.length + i) * 4;
    image.data[k] = r; image.data[k + 1] = g; image.data[k + 2] = b; image.data[k + 3] = 255; painted++;
  }
  ctx.putImageData(image, 0, 0);
  svg.append(node('image', {href: canvas.toDataURL('image/png'), x: X(xs[0]) - dx / 2, y: Y(ys.at(-1)) - dy / 2, width: (W - L - R) + dx, height: (H - T - B) + dy,
    preserveAspectRatio: 'none', class: 'eye-cells', 'data-cells': String(painted)}));
  if (overlay) for (const [a, b, c, d] of overlay) svg.append(node('line', {x1: X(a), y1: Y(b), x2: X(c), y2: Y(d), class: 'eye-contour'}));
  for (const poly of polygons) svg.append(node('polygon', {points: poly.map(([x, y]) => `${X(x).toFixed(2)},${Y(y).toFixed(2)}`).join(' '), class: 'eye-mask'}));
  for (let k = 0; k <= 4; k++) {
    // Ticks within rounding of zero print as 0.
    const snap = (v, span) => Math.abs(v) < Math.abs(span) * 1e-9 ? 0 : v;
    const xv = snap(x0 + (x1 - x0) * k / 4, x1 - x0), yv = snap(y0 + (y1 - y0) * k / 4, y1 - y0);
    svg.append(node('text', {x: X(xv), y: H - B + 16, class: 'plot-tick', 'text-anchor': 'middle'}, xv.toPrecision(3)));
    svg.append(node('text', {x: L - 6, y: Y(yv) + 4, class: 'plot-tick', 'text-anchor': 'end'}, yv.toPrecision(3)));
  }
  svg.append(node('text', {x: (L + W - R) / 2, y: H - 6, class: 'plot-label', 'text-anchor': 'middle'}, xLabel));
  svg.append(node('text', {x: 14, y: T + (H - T - B) / 2, class: 'plot-label', transform: `rotate(-90 14 ${T + (H - T - B) / 2})`, 'text-anchor': 'middle'}, yLabel));
}
// High BER is dark; the eye opening (BER below 1e-15) stays blank.
const BANDS = [[-3, [74, 20, 20]], [-6, [142, 42, 34]], [-9, [196, 83, 47]], [-12, [233, 137, 74]], [-15, [251, 217, 164]]];
export const berColor = lg => BANDS.find(([edge]) => lg >= edge)?.[1] ?? null;

export function mountEye(root, {transport, cancel, sources, plot, download, ami}) {
  const field = (label, id, attrs = '') => `<label>${label}<input id="${id}" type="text" inputmode="decimal" autocomplete="off" ${attrs}></label>`;
  root.innerHTML = `<div class="channel catalog-main eye">
    <h1 class="analysis-title" id="eye-title">NRZ and PAM4 eye analysis</h1>
    <div class="analysis-layout">
      <section class="analysis-canvas" aria-labelledby="eye-figure-title">
        <h2 id="eye-figure-title">Signaling levels</h2>
        <div class="analysis-grid"><svg class="analysis-art" viewBox="0 0 560 230" role="img" aria-labelledby="eye-figure-title">
          <path class="art-dim" d="M55 28v150h456"/>
          <g id="eye-symbols" fill="none" class="art-wire"></g>
          <text class="art-label" x="282" y="207">Symbol sequence · schematic</text>
        </svg></div>
        <div class="analysis-readouts"><div><span>Modulation</span><strong id="eye-scheme" data-i18n-skip></strong></div><div><span>Bit rate</span><strong id="eye-rate-mark" data-i18n-skip></strong></div></div>
        <p id="eye-status" class="status" role="status" aria-live="polite">Calculate a line, open a Touchstone file or build a cascade in Loss &amp; channel, then choose it here.</p>
        <a href="#/channel" id="eye-channel-link" class="analysis-link">Open Loss &amp; channel</a>
      </section>
      <section class="analysis-inspector">
      <h2>Channel &amp; link</h2>
      <div class="fields"><label class="full-field">Channel<select id="eye-source"></select></label></div><details class="analysis-advanced"><summary>Ports and low-frequency data</summary><div class="fields"><label>Low-frequency data<select id="eye-dc">${dcOptionsHtml()}</select></label></div><div id="eye-dc-info" class="hint"></div>
      <div class="table-scroll"><table class="eye-link"><thead><tr><th scope="col">Port</th><th scope="col">Drive · V/V</th><th scope="col">Observe weight</th><th scope="col">Termination · Ω</th></tr></thead><tbody id="eye-link"></tbody></table></div>
      <p class="hint">Drive weights scale the source EMF at each port; the observed voltage is the weighted sum of port voltages. Every port is terminated, also as the source impedance.</p>
      </details>
      <details class="analysis-advanced"><summary>Aggressors</summary><div id="eye-aggr-rows" class="cmp-rows"></div><button id="eye-aggr-add" type="button">Add aggressor</button>
      <p class="hint">Each aggressor drives its ports (“port=weight”, separated by commas) with its own pattern, swing and offset in victim UI. Without a bit rate it is synchronous and its offset must be a whole number of samples; with a bit rate it runs asynchronously. The engine refuses combinations it does not support yet and says why.</p>
      </details>
      <h2>Signal</h2>
      <div class="fields">${field('Bit rate · Gb/s', 'eye-gbps')}<label>Modulation<select id="eye-modulation"><option value="nrz">NRZ</option><option value="pam4">PAM4</option></select></label>
        ${field('Swing · V peak-to-peak', 'eye-swing')}</div>
      <div class="files"><button id="eye-run" class="primary" type="button">Calculate eye</button><button id="eye-cancel" type="button" disabled>Cancel calculation</button></div>
      <details class="analysis-advanced"><summary>Pattern and sampling</summary><div class="fields">
        ${field('PAM4 inner level', 'eye-inner')}${field('Samples per UI', 'eye-spu')}
        <label>Pattern<select id="eye-pattern"><option value="prbs">PRBS</option><option value="bits">Explicit bits</option></select></label>
        ${field('PRBS order', 'eye-prbs-order')}${field('Pattern length · bits', 'eye-prbs-bits', 'placeholder="one period"')}${field('Bits', 'eye-bits', 'placeholder="0110…"')}
        </div></details>
      <details class="analysis-advanced"><summary>Transmitter &amp; receiver</summary>
      <div class="fields">${field('Rise time 20–80 % · ps', 'eye-rise')}
        <label><span><input id="eye-ffe" type="checkbox"> Transmit FFE</span></label>${field('FFE taps', 'eye-ffe-taps', 'placeholder="-0.1, 0.9"')}${field('FFE main tap index', 'eye-ffe-main')}
        <label><span><input id="eye-ctle" type="checkbox"> Receive CTLE</span></label>${field('CTLE DC gain · dB', 'eye-ctle-dc')}${field('CTLE zero · GHz', 'eye-ctle-fz')}${field('CTLE pole 1 · GHz', 'eye-ctle-fp1')}${field('CTLE pole 2 · GHz', 'eye-ctle-fp2')}
        ${field('CTLE second DC gain · dB', 'eye-ctle-dc2', 'placeholder="none"')}${field('CTLE low-frequency pole-zero · GHz', 'eye-ctle-flf', 'placeholder="none"')}
        <label><span><input id="eye-dfe" type="checkbox"> Receive DFE</span></label>${field('DFE taps', 'eye-dfe-taps')}${field('DFE tap limit · × main cursor', 'eye-dfe-limit', 'placeholder="none"')}</div>
      <p class="hint">The second CTLE gain and its pole-zero frequency add a low-frequency pair to the CTLE (leave both empty for the Annex 93A form). The DFE tap limit (b_max) caps each DFE weight at that multiple of the main cursor: one number for every tap, or one per tap separated by commas; empty means no limit.</p>
      </details><details class="analysis-advanced" id="eye-ibis-box"><summary>Transmitter from IBIS</summary><div id="eye-ibis"></div>
      </details><details class="analysis-advanced" id="eye-ami-box"><summary>IBIS-AMI models (local Python only)</summary><div id="eye-ami"></div>
      </details><details class="analysis-advanced"><summary>Time grid, jitter &amp; analysis</summary>
      <div class="fields">${field('Window · UI', 'eye-window')}${field('Before the pulse · UI', 'eye-pre')}${field('Post-cursors used', 'eye-post')}${field('Band taper', 'eye-taper')}
        <label><span><input id="eye-bit" type="checkbox"> Bit eye</span></label>${field('Bit-eye voltage bins', 'eye-bit-bins')}${field('Block · bits', 'eye-bit-block')}
        <label><span><input id="eye-stat" type="checkbox"> Statistical eye</span></label>${field('Target BER', 'eye-ber')}${field('Noise σ · mV', 'eye-noise')}${field('RJ σ · UI', 'eye-rj')}${field('DJ · UI peak-to-peak', 'eye-dj')}${field('SJ · UI amplitude', 'eye-sj')}
        ${field('Statistical voltage bins', 'eye-stat-bins')}${field('ISI oversampling', 'eye-isi')}
        ${field('Waveform budget · samples', 'eye-max-samples')}${field('Time budget · s', 'eye-max-seconds')}</div>
      </details><details class="analysis-advanced"><summary>Edge jitter, mask &amp; equalization search</summary>
      <div class="fields"><label><span><input id="eye-edge" type="checkbox"> Transmitted-edge jitter</span></label>${field('Edge RJ σ · UI', 'eye-edge-rj')}${field('Edge DJ · UI peak-to-peak', 'eye-edge-dj')}
        ${field('Edge SJ · UI amplitude', 'eye-edge-sj')}${field('Edge SJ frequency · MHz', 'eye-edge-sjf')}${field('Random seed', 'eye-edge-seed')}</div>
      <p class="hint">Edge jitter moves every transmitted edge exactly and adds an edge-jitter eye; the same seed gives the same eye. The statistical eye's RJ, DJ and SJ move the receiver's sampling instant instead.</p>
      <div class="fields"><label><span><input id="eye-mask" type="checkbox"> Eye mask</span></label>
        <label>Mask shape<select id="eye-mask-kind"><option value="hexagon">Hexagon</option><option value="polygon">Polygon</option></select></label>
        ${field('Mask width · UI', 'eye-mask-w')}${field('Mask height · mV', 'eye-mask-h')}${field('Mask flat top · UI', 'eye-mask-flat')}
        ${field('Mask points · UI, mV; …', 'eye-mask-points')}${field('Mask centre from the main cursor · UI', 'eye-mask-centre')}</div>
      <p class="hint">The mask is centred at that phase from the main cursor and at the eye's level midpoint, and applied to every eye; the engine counts bit-eye samples inside it and reports the margin. A polygon may be non-convex but must be simple (no crossing edges) and contain its centre.</p>
      <div class="fields"><label><span><input id="eye-search" type="checkbox"> Equalization search</span></label>${field('CTLE DC gains · dB', 'eye-search-gains', 'placeholder="-9, -6, -3, 0"')}
        <label>FFE candidates<textarea id="eye-search-ffe" rows="3" autocomplete="off" spellcheck="false"></textarea></label>
        <label>Objective<select id="eye-search-objective"><option value="peak-distortion">Peak distortion</option><option value="statistical">Statistical eye</option></select></label>
        ${field('CTLE second DC gains · dB', 'eye-search-gains2', 'placeholder="-6, -3, 0"')}${field('CTLE zeros · GHz', 'eye-search-fz', 'placeholder="1.5, 2.5"')}
        ${field('CTLE first poles · GHz', 'eye-search-fp1', 'placeholder="4, 8"')}${field('CTLE second poles · GHz', 'eye-search-fp2', 'placeholder="20"')}${field('DFE tap counts', 'eye-search-dfe', 'placeholder="0, 2, 4"')}</div>
      <p class="hint">The engine tries every CTLE gain with every FFE candidate (one per line as “taps | main tap”, for example “-0.1, 0.8, -0.1 | 1”), at most 256, and uses the best for the eyes. The CTLE lists (gains, second gains, zeros, poles) are searched together as a grid, then the FFE candidates, then the DFE tap counts; at most 256 settings in all. CTLE lists need the CTLE on (second gains need its second gain filled in); the statistical objective needs the statistical eye; a DFE tap limit must be one number when DFE tap counts are searched.</p>
      <p class="hint">The engine stops a run between bit blocks or statistical phases once the time budget is spent. On phones and small devices, eyes over 262144 waveform samples, statistical grids over 16384 cells or channels that solve fields are saved for a computer instead of running.</p>
      </details>
      <details class="analysis-advanced"><summary>Analysis files</summary><div class="files"><button id="eye-save" type="button">Save eye analysis</button><button id="eye-open" type="button">Open eye analysis or result…</button><button id="eye-export" type="button" disabled>Export result</button>
        <input id="eye-file" type="file" accept=".json,application/json" hidden></div></details>
    </section></div>
    <section class="panel" id="eye-result" hidden aria-labelledby="eye-result-heading"><h2 id="eye-result-heading">Eye results</h2>
      <p class="stale-note" id="eye-stale" hidden>Out of date: the inputs changed after this calculation. Calculate again; it cannot be exported.</p>
      <div id="eye-warnings" class="eye-warnings" role="alert" hidden></div>
      <div class="table-scroll"><table><thead><tr><th scope="col">Eye</th><th scope="col">Height · mV</th><th scope="col">Width · UI</th><th scope="col">Best phase · UI</th><th scope="col">DFE weights · mV</th></tr></thead><tbody id="eye-metrics"></tbody></table></div>
      <div id="eye-mask-box" hidden><h3>Mask</h3><div class="table-scroll"><table><thead><tr><th scope="col">Eye</th><th scope="col">Centre · UI</th><th scope="col">Centre · mV</th><th scope="col">Violations</th><th scope="col">Margin · mV</th><th scope="col">Result</th></tr></thead><tbody id="eye-mask-rows"></tbody></table></div></div>
      <div id="eye-search-box" hidden><h3>Equalization search</h3><p class="hint" id="eye-search-note"></p>
        <div class="table-scroll"><table><thead><tr><th scope="col">#</th><th scope="col">CTLE DC gain · dB</th><th scope="col">FFE taps</th><th scope="col">Main tap</th><th scope="col">CTLE · DFE</th><th scope="col">Height · mV</th><th scope="col">Width · UI</th><th scope="col">Setting</th></tr></thead><tbody id="eye-search-rows"></tbody></table></div></div>
      <p class="hint" id="eye-edge-note" hidden></p>
      <h3>Pulse response</h3><svg id="eye-pulse" class="ch-plot" role="img" aria-label="Pulse response"></svg>
      <h3 id="eye-bit-heading">Bit eye</h3><svg id="eye-bit-map" class="ch-plot eye-map" role="img" aria-label="Bit eye histogram"></svg><p id="eye-bit-note" class="hint"></p>
      <h3 id="eye-stat-heading">Statistical eye</h3>
      <div class="fields" id="eye-which-field" hidden><label>Eye shown<select id="eye-which"><option value="0">Lower eye</option><option value="1" selected>Middle eye</option><option value="2">Upper eye</option></select></label></div>
      <svg id="eye-ber-map" class="ch-plot eye-map" role="img" aria-label="Statistical eye BER map"></svg>
      <p class="hint eye-legend" id="eye-legend"></p>
      <h3 id="eye-tub-heading">Bathtub curves</h3><svg id="eye-bathtub-t" class="ch-plot" role="img" aria-label="Timing bathtub"></svg><svg id="eye-bathtub-v" class="ch-plot" role="img" aria-label="Voltage bathtub"></svg>
      <p id="eye-bathtub-note" class="hint"></p>
      <details><summary>Engine diagnostics</summary>
      <p class="hint">The engine terminates the channel, forms the pulse response with the transmitter rise and equalization, then simulates the bit eye and the statistical eye (sipi.eye/1); PAM4 has a lower, middle and upper eye with Gray-coded levels. Causality and passivity are reported, never repaired. Check the warnings below every result.</p>
<div class="table-scroll"><table><tbody id="eye-diag"></tbody></table></div><ul id="eye-notes" class="hint"></ul></details>
    </section></div>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('eye-status'); s.textContent = text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success'); };
  const IDS = {signal: {gbps: 'eye-gbps', modulation: 'eye-modulation', inner_level: 'eye-inner', samples_per_ui: 'eye-spu', pattern: 'eye-pattern', prbs_order: 'eye-prbs-order', prbs_bits: 'eye-prbs-bits', bits: 'eye-bits', swing_v: 'eye-swing'},
    tx: {rise_ps: 'eye-rise', ffe: 'eye-ffe', ffe_taps: 'eye-ffe-taps', ffe_main: 'eye-ffe-main'},
    rx: {ctle: 'eye-ctle', dc_gain_db: 'eye-ctle-dc', fz_ghz: 'eye-ctle-fz', fp1_ghz: 'eye-ctle-fp1', fp2_ghz: 'eye-ctle-fp2', dc_gain2_db: 'eye-ctle-dc2', f_lf_ghz: 'eye-ctle-flf', dfe: 'eye-dfe', dfe_taps: 'eye-dfe-taps', dfe_limit: 'eye-dfe-limit'},
    time: {window_ui: 'eye-window', pre_ui: 'eye-pre', post_cursors: 'eye-post', dc: 'eye-dc', band_taper: 'eye-taper'},
    bit: {on: 'eye-bit', voltage_bins: 'eye-bit-bins', block_bits: 'eye-bit-block'},
    stat: {on: 'eye-stat', target_ber: 'eye-ber', noise_mv: 'eye-noise', rj_ui: 'eye-rj', dj_ui: 'eye-dj', sj_ui: 'eye-sj', voltage_bins: 'eye-stat-bins', isi_oversample: 'eye-isi'},
    budgets: {max_waveform_samples: 'eye-max-samples', max_seconds: 'eye-max-seconds'},
    edge: {on: 'eye-edge', rj_ui: 'eye-edge-rj', dj_ui: 'eye-edge-dj', sj_ui: 'eye-edge-sj', sj_mhz: 'eye-edge-sjf', seed: 'eye-edge-seed'},
    mask: {on: 'eye-mask', kind: 'eye-mask-kind', width_ui: 'eye-mask-w', height_mv: 'eye-mask-h', flat_ui: 'eye-mask-flat', points: 'eye-mask-points', centre_ui: 'eye-mask-centre'},
    search: {on: 'eye-search', ctle_gains: 'eye-search-gains', ffe: 'eye-search-ffe', objective: 'eye-search-objective', ctle_gains2: 'eye-search-gains2',
      ctle_fz: 'eye-search-fz', ctle_fp1: 'eye-search-fp1', ctle_fp2: 'eye-search-fp2', dfe_taps: 'eye-search-dfe'}};
  let link = {}, aggressors = [], saved = [], result = null, resultDoc = null, receiptText = '', busy = false, sourceId = '';
  function writeForm(state) {
    for (const [group, ids] of Object.entries(IDS)) for (const [key, id] of Object.entries(ids)) {
      const el = $(id); if (el.type === 'checkbox') el.checked = Boolean(state[group][key]); else el.value = state[group][key];
    }
    aggressors = (state.aggressors ?? []).map(r => ({...r})); renderAggressors();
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
    const pam4 = $('eye-modulation').value === 'pam4';
    $('eye-scheme').textContent = pam4 ? 'PAM4' : 'NRZ';
    const rate = $('eye-gbps').value;
    $('eye-rate-mark').textContent = Number(rate) > 0 ? rate + ' Gb/s' : '—';
    const symbols = pam4 ? [0, 1, 3, 2, 0, 3, 1, 2] : [0, 1, 1, 0, 1, 0, 0, 1];
    const inner = Number($('eye-inner').value);
    const ratio = inner > 0 && inner < 1 ? inner : 1 / 3;
    const levels = pam4 ? [0, (1 - ratio) / 2, (1 + ratio) / 2, 1] : [0, 1];
    const points = symbols.map((symbol, i) => {
      const y = 153 - levels[symbol] * 110;
      return (i ? 'L' : 'M') + (65 + i * 54) + ' ' + y + 'h44';
    }).join(' ');
    $('eye-symbols').replaceChildren(node('path', {d: points}));
    const off = (ids, on) => ids.forEach(id => { $(id).closest('label').classList.toggle('field-off', !on); $(id).disabled = busy || !on; });
    off(['eye-ffe-taps', 'eye-ffe-main'], $('eye-ffe').checked);
    off(['eye-ctle-dc', 'eye-ctle-fz', 'eye-ctle-fp1', 'eye-ctle-fp2'], $('eye-ctle').checked);
    off(['eye-dfe-taps', 'eye-dfe-limit'], $('eye-dfe').checked);
    off(['eye-bit-bins', 'eye-bit-block'], $('eye-bit').checked);
    off(['eye-ber', 'eye-noise', 'eye-rj', 'eye-dj', 'eye-sj', 'eye-stat-bins', 'eye-isi'], $('eye-stat').checked);
    off(['eye-inner'], $('eye-modulation').value === 'pam4');
    off(['eye-edge-rj', 'eye-edge-dj', 'eye-edge-sj', 'eye-edge-sjf', 'eye-edge-seed'], $('eye-edge').checked);
    const mask = $('eye-mask').checked, hex = $('eye-mask-kind').value === 'hexagon';
    off(['eye-mask-kind', 'eye-mask-centre'], mask); off(['eye-mask-w', 'eye-mask-h', 'eye-mask-flat'], mask && hex); off(['eye-mask-points'], mask && !hex);
    off(['eye-search-gains', 'eye-search-ffe', 'eye-search-objective', 'eye-search-gains2', 'eye-search-fz', 'eye-search-fp1', 'eye-search-fp2', 'eye-search-dfe'], $('eye-search').checked);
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
    // A new choice of channel starts from the automatic rule; an opened document then sets its own value.
    $('eye-dc').value = 'auto'; dcInfo(null);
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
    if (!ready && !$('eye-source').options.length) {
      $('eye-source').append(Object.assign(document.createElement('option'), {value: '', textContent: 'Choose a channel in Loss & channel'}));
    }
    $('eye-channel-link').hidden = ready;
    for (const id of ['eye-run', 'eye-save']) $(id).disabled = busy || !ready;
    $('eye-open').disabled = busy; $('eye-cancel').disabled = !busy;
    $('eye-export').disabled = busy || !receiptText || $('eye-result').classList.contains('stale');
    for (const el of root.querySelectorAll('.analysis-inspector input, .analysis-inspector select')) if (!['eye-file'].includes(el.id)) el.disabled = busy;
    if (!busy) toggles();
  }
  function stale() {
    if (!result) return;
    $('eye-result').classList.add('stale'); $('eye-stale').hidden = false; $('eye-export').disabled = true;
  }
  // Automatic low-frequency handling: the engine's rule for this network, shown with its reason.
  async function documentText() {
    const s = chosen();
    const network = await s.network(), form = readForm();
    if (form.time.dc === 'auto') { const choice = await chooseDc(transport, network); dcInfo(choice); form.time = {...form.time, dc: choice.dc}; } else dcInfo(null);
    const doc = eyeDocument(network, link, form);
    // A rise time taken from IBIS keeps the engine's exact seconds while the field still shows it.
    if (ibisRise && form.tx.rise_ps === ibisRise.text) doc.tx.rise.t20_80_s = ibisRise.seconds;
    return transport.run({action: 'eye-document', document: doc});
  }
  function dcInfo(choice) {
    const lines = [];
    if (choice) lines.push(Object.assign(document.createElement('p'), {textContent: dcChoiceText(choice)}));
    if (choice?.refused) {
      const original = Object.assign(document.createElement('p'), {textContent: choice.refused}); original.setAttribute('data-i18n-skip', ''); original.lang = 'en';
      lines.push(original, Object.assign(document.createElement('p'), {className: 'eye-guidance', textContent: DC_GUIDANCE['model-refused']}));
    }
    if (!choice && $('eye-dc').value === 'auto') lines.push(Object.assign(document.createElement('p'), {textContent: 'Automatic: chosen by the engine’s rules when you calculate or save.'}));
    $('eye-dc-info').replaceChildren(...lines);
  }
  async function task(label, work) {
    if (busy) return;
    // Disabling the focused control would drop keyboard focus to the page: it moves to Cancel while
    // the task runs and returns afterwards, unless the user has moved it elsewhere.
    const from = root.contains(document.activeElement) ? document.activeElement : null;
    busy = true; controls(); say(label, 'busy');
    if (from) $('eye-cancel').focus({preventScroll: true});
    try { await work(); }
    catch (error) {
      if (error.name === 'AbortError') say('Calculation cancelled. No result retained.', 'error');
      else say(error.message, 'error');
    } finally { busy = false; controls();
      const now = document.activeElement;
      if (from?.isConnected && !from.disabled && (!now || now === document.body || now === $('eye-cancel'))) from.focus({preventScroll: true});
    }
  }
  const mv = v => v === null || v === undefined ? '—' : (v * 1e3).toPrecision(4);
  const ui = v => v === null || v === undefined ? '—' : Number(v).toPrecision(4);
  const EYE_NAMES = ['lower', 'middle', 'upper'];
  function metricRows(r) {
    const rows = [];
    const add = (label, e) => rows.push([label, e]);
    for (const [name, e] of [['Peak distortion', r.peak_distortion], ['Bit eye', r.bit_eye], ['Statistical eye', r.statistical_eye], ['Edge-jitter eye', r.edge_jitter_eye]]) {
      if (!e) continue;
      const label = name === 'Statistical eye' ? `${name} at BER ${e.target_ber}` : name;
      if (e.eyes && e.eyes.length === 3) e.eyes.forEach((eye, k) => add(`${label} · ${EYE_NAMES[k]}`, {...eye, dfe_weights_v: e.dfe_weights_v}));
      else if (e.eyes) add(label, {...e.eyes[0], dfe_weights_v: e.dfe_weights_v});   // NRZ edge-jitter eye
      else add(label, e);
    }
    return rows;
  }
  function drawStatistical() {
    const s = result?.statistical_eye; if (!s) return;
    const k = s.eyes ? Number($('eye-which').value) : 0;
    const eye = statEye(s, k), logs = eye.ber.map(row => row.map(logBer)), volts = s.voltage_v.map(v => v * 1e3);
    const statMask = s.masks ? s.masks[k] : s.mask, shape = resultDoc?.analysis?.mask?.shape;
    heatmap($('eye-ber-map'), {xs: s.phase_ui, ys: volts, value: (i, j) => logs[i][j], color: berColor, xLabel: 'Phase · UI', yLabel: 'Voltage · mV',
      overlay: contourSegments(logs, s.phase_ui, volts, Math.log10(s.target_ber)), polygons: statMask && shape ? [maskOutline(shape, statMask)] : []});
    $('eye-legend').textContent = `Colour bands from dark to light: BER of at least 1e-3, 1e-6, 1e-9, 1e-12 and 1e-15; blank below 1e-15. The outline is the target BER ${s.target_ber}. BER 0 is drawn at 1e${LOG_FLOOR}.`;
    const tubs = bathtubs(s, k), target = Math.log10(s.target_ber);
    plot($('eye-bathtub-t'), [{name: `BER at ${(tubs.timing.voltage_v * 1e3).toPrecision(3)} mV`, x: tubs.timing.x, y: tubs.timing.ber.map(logBer)},
      {name: `Target BER ${s.target_ber}: width ${Number(eye.width_ui).toPrecision(4)} UI`, x: [tubs.timing.x[0], tubs.timing.x.at(-1)], y: [target, target]}], {yLabel: 'log10 BER', xLabel: 'Phase · UI', xScale: 1});
    plot($('eye-bathtub-v'), [{name: `BER at phase ${tubs.voltage.phase_ui.toPrecision(3)} UI`, x: tubs.voltage.x.map(v => v * 1e3), y: tubs.voltage.ber.map(logBer)},
      {name: `Target BER ${s.target_ber}: height ${(eye.height_v * 1e3).toPrecision(4)} mV`, x: [tubs.voltage.x[0] * 1e3, tubs.voltage.x.at(-1) * 1e3], y: [target, target]}], {yLabel: 'log10 BER', xLabel: 'Voltage · mV', xScale: 1});
    $('eye-bathtub-note').textContent = s.eyes
      ? 'Bathtubs are a row and a column of the chosen eye\'s BER map: against phase at the voltage nearest the midpoint of its two levels, and against voltage at its best phase. Width and height are the engine\'s.'
      : 'Bathtubs are a row and a column of the engine BER map: against phase at the voltage nearest 0 V, and against voltage at the best phase. Width and height are the engine\'s.';
  }
  function renderResult(r, doc) {
    result = r; resultDoc = doc; $('eye-result').hidden = false; $('eye-result').classList.remove('stale'); $('eye-stale').hidden = true;
    const warnings = r.diagnostics.warnings ?? [];
    $('eye-warnings').hidden = !warnings.length;
    // Engine warnings stay in the engine's words; a guidance line follows in the interface language.
    $('eye-warnings').replaceChildren(Object.assign(document.createElement('strong'), {textContent: 'Engine warnings'}),
      ...warnings.flatMap(w => {
        const original = Object.assign(document.createElement('p'), {textContent: w}); original.setAttribute('data-i18n-skip', ''); original.lang = 'en';
        const guide = Object.assign(document.createElement('p'), {className: 'eye-guidance', textContent: WARNING_GUIDANCE[warningKind(w)]});
        return [original, guide];
      }));
    $('eye-metrics').replaceChildren(...metricRows(r).map(([name, e]) => {
      const tr = document.createElement('tr');
      tr.append(Object.assign(document.createElement('th'), {scope: 'row', textContent: name}),
        ...[mv(e.height_v), ui(e.width_ui), ui(e.best_phase_ui), (e.dfe_weights_v ?? []).map(mv).join(', ') || '—'].map(t => Object.assign(document.createElement('td'), {textContent: t})));
      return tr;
    }));
    // Pulse response with the main-phase cursors marked.
    const p = r.pulse, dt = r.grid.dt_s, spu = r.grid.samples_per_ui, t0 = p.time_s[p.main_cursor_index];
    plot($('eye-pulse'), [{name: 'Pulse response', x: p.time_s.map(t => t * 1e9), y: p.response_v_per_v},
      {name: 'Cursors', markers: true, x: p.cursors.lags.map(l => (t0 + l * spu * dt) * 1e9), y: p.cursors.response_v_per_v}], {yLabel: 'V/V', xLabel: 'Time · ns', xScale: 1});
    // Bit eye: counts per phase and voltage bin, drawn on a log scale of the count.
    const b = r.bit_eye;
    $('eye-bit-heading').hidden = $('eye-bit-map').hidden = $('eye-bit-note').hidden = !b;
    if (b) {
      const centers = b.voltage_edges_v.slice(0, -1).map((v, k) => (v + b.voltage_edges_v[k + 1]) / 2 * 1e3);
      const peak = Math.max(2, ...b.histogram.flat());
      // PAM4 keeps the phase grid in each of its eyes; the histogram covers all levels.
      const shape = resultDoc?.analysis?.mask?.shape, masks = b.masks ?? (b.mask ? [b.mask] : []);
      heatmap($('eye-bit-map'), {polygons: shape ? masks.map(m => maskOutline(shape, m)) : [], xs: b.phase_ui ?? b.eyes[0].phase_ui, ys: centers, value: (i, j) => b.histogram[i][j], xLabel: 'Phase · UI', yLabel: 'Voltage · mV',
        color: c => { if (!(c > 0)) return null; const t = Math.log(c) / Math.log(peak); return [Math.round(40 + 190 * t), Math.round(140 + 60 * (1 - t)), Math.round(220 - 170 * t)]; }});
      $('eye-bit-note').textContent = `${b.bits ?? b.symbols} ${b.symbols ? 'symbols' : 'bits'} simulated; colour shows how many samples fall in each phase and voltage bin.`;
    }
    const s = r.statistical_eye;
    for (const id of ['eye-stat-heading', 'eye-ber-map', 'eye-legend', 'eye-tub-heading', 'eye-bathtub-t', 'eye-bathtub-v', 'eye-bathtub-note']) $(id).hidden = !s;
    $('eye-which-field').hidden = !s?.eyes;
    drawStatistical();
    // Mask results per eye: bit eye and statistical eye (PAM4: lower, middle, upper).
    const maskRows = [['Bit eye', r.bit_eye], ['Statistical eye', r.statistical_eye]].filter(([, e]) => e && (e.mask || e.masks))
      .flatMap(([name, e]) => e.masks ? e.masks.map((m, k) => [`${name} · ${EYE_NAMES[k]}`, m]) : [[name, e.mask]]);
    $('eye-mask-box').hidden = !maskRows.length;
    $('eye-mask-rows').replaceChildren(...maskRows.map(([name, m]) => {
      const tr = document.createElement('tr');
      tr.append(Object.assign(document.createElement('th'), {scope: 'row', textContent: name}),
        ...[ui(m.centre_phase_ui), mv(m.centre_v), m.violations === null ? '—' : String(m.violations), mv(m.margin_v), m.passed ? 'Within mask' : 'Mask violated']
          .map(t => Object.assign(document.createElement('td'), {textContent: t})));
      tr.classList.toggle('eye-fail', !m.passed);
      return tr;
    }));
    // Equalization search: every candidate the engine tried; the best one was used above.
    const q = r.equalization_search;
    $('eye-search-box').hidden = !q;
    if (q) {
      $('eye-search-note').textContent = `${q.candidates.length} candidates evaluated; candidate ${q.best + 1} gave the eyes above. The saved input keeps its own settings until you use a candidate.`;
      $('eye-search-rows').replaceChildren(...q.candidates.map((c, i) => {
        const tr = document.createElement('tr'); tr.classList.toggle('eye-best', i === q.best);
        const use = Object.assign(document.createElement('button'), {type: 'button', textContent: i === q.best ? 'Use best setting' : 'Use this setting'});
        use.addEventListener('click', () => applyCandidate(c));
        const cell = document.createElement('td'); cell.append(use);
        tr.append(Object.assign(document.createElement('th'), {scope: 'row', textContent: String(i + 1)}),
          ...[c.ctle_dc_gain_db === null ? '—' : String(c.ctle_dc_gain_db), c.ffe_taps ? c.ffe_taps.join(', ') : '—', c.ffe_main === null || c.ffe_main === undefined ? '—' : String(c.ffe_main),
            candidateSetting(c), mv(c.height_v), ui(c.width_ui)].map(t => Object.assign(document.createElement('td'), {textContent: t})), cell);
        return tr;
      }));
    }
    const ej = r.edge_jitter_eye;
    $('eye-edge-note').hidden = !ej;
    if (ej) $('eye-edge-note').textContent = `Edge-jitter eye from ${ej.symbols} symbols: RMS edge jitter ${ui(ej.rms_jitter_ui)} UI, peak ${ui(ej.peak_jitter_ui)} UI (exact edge phase).`;
    const d = r.diagnostics;
    const keys = ['passivity_max_sigma', 'reciprocity_max', 'dc_value', 'dc_method', 'fitted_delay_s', 'data_band_hz', 'nyquist_hz', 'band_edge_fraction',
      'precursor_energy_fraction', 'precursor_area_fraction', 'window_tail_energy_fraction', 'terminal_condition_max', 'max_abs_scd21', 'max_abs_sdc21'];
    $('eye-diag').replaceChildren(...keys.filter(k => k in d).map(k => {
      const tr = document.createElement('tr'), v = d[k];
      tr.append(Object.assign(document.createElement('th'), {scope: 'row', textContent: k}), Object.assign(document.createElement('td'), {textContent: typeof v === 'number' ? v.toPrecision(6) : v === null ? '—' : String(v)}));
      return tr;
    }));
    // Engine notes in the engine's words; DC notes get a guidance line in the interface language.
    $('eye-notes').replaceChildren(...(d.notes ?? []).flatMap(n => {
      const li = Object.assign(document.createElement('li'), {textContent: n}); li.setAttribute('data-i18n-skip', ''); li.lang = 'en';
      const kind = dcNoteKind(n);
      return kind ? [li, Object.assign(document.createElement('li'), {className: 'eye-guidance', textContent: DC_GUIDANCE[kind]})] : [li];
    }));
    controls();
  }
  // An aggressor's jitter, folded: empty is no jitter. The hint says which eye uses each group.
  function jitterFields(a, field) {
    const box = document.createElement('details'); box.className = 'aggr-jitter';
    box.open = ['ej_rj', 'ej_dj', 'ej_sj', 'ej_mhz', 'ej_seed', 'tj_rj', 'tj_dj', 'tj_sj'].some(k => String(a[k] ?? '').trim() !== '');
    const summary = document.createElement('summary'); summary.textContent = 'Jitter';
    const dec = {inputMode: 'decimal', placeholder: '0'};
    const hint = Object.assign(document.createElement('p'), {className: 'hint', textContent: 'Edge jitter moves this aggressor’s transitions in the edge-jitter eye only; it needs the victim’s edge jitter, and each lane needs its own seed. Timing jitter is this lane’s timing against the victim’s clock, used by the statistical eye only; with its own bit rate the aggressor’s phase is already uniform, so timing jitter changes nothing. Each lane’s jitter is independent of the others’.'});
    const grid = document.createElement('div'); grid.className = 'fields';
    grid.append(field('Edge RJ σ · UI', 'ej_rj', dec), field('Edge DJ · UI peak-to-peak', 'ej_dj', dec), field('Edge SJ · UI amplitude', 'ej_sj', dec),
      field('Edge SJ frequency · MHz', 'ej_mhz', dec), field('Edge seed', 'ej_seed', {inputMode: 'numeric', placeholder: 'off'}),
      field('Timing RJ σ · UI', 'tj_rj', dec), field('Timing DJ · UI peak-to-peak', 'tj_dj', dec), field('Timing SJ · UI amplitude', 'tj_sj', dec));
    box.append(summary, grid, hint);
    return box;
  }
  function renderAggressors() {
    $('eye-aggr-rows').replaceChildren(...aggressors.flatMap((a, k) => {
      const row = document.createElement('div'); row.className = 'fields cmp-row';
      const field = (label, key, attrs = {}) => {
        const l = document.createElement('label'), input = Object.assign(document.createElement('input'), {type: 'text', value: a[key] ?? '', autocomplete: 'off', ...attrs});
        input.addEventListener('input', () => { a[key] = input.value; stale(); }); l.append(label, input); return l;
      };
      const kind = document.createElement('select');
      kind.replaceChildren(...[['prbs', 'PRBS'], ['bits', 'Explicit bits']].map(([v, t]) => Object.assign(document.createElement('option'), {value: v, textContent: t})));
      kind.value = a.pattern; kind.addEventListener('change', () => { a.pattern = kind.value; stale(); renderAggressors(); });
      const pattern = document.createElement('label'); pattern.append('Pattern', kind);
      const remove = Object.assign(document.createElement('button'), {type: 'button', textContent: 'Remove'});
      remove.addEventListener('click', () => { aggressors.splice(k, 1); stale(); renderAggressors(); });
      row.append(field('Name', 'name'), field('Drive · port=weight', 'drive'), pattern,
        ...(a.pattern === 'bits' ? [field('Bits', 'bits')] : [field('PRBS order', 'order', {inputMode: 'numeric'}), field('Pattern length · bits', 'length', {placeholder: 'one period'})]),
        field('Offset · UI', 'offset_ui', {inputMode: 'decimal'}), field('Swing · V peak-to-peak', 'swing_v', {inputMode: 'decimal'}),
        field('Own bit rate · Gb/s', 'gbps', {inputMode: 'decimal', placeholder: 'synchronous'}), remove);
      const jitter = jitterFields(a, field);         // below its row, so the row's own fields keep their order
      for (const el of [...row.querySelectorAll('input, select, button'), ...jitter.querySelectorAll('input')]) el.disabled = busy;
      return [row, jitter];
    }));
  }
  // A search candidate becomes the form's CTLE, FFE and DFE; the result is then out of date.
  function applyCandidate(c) {
    // Only the searched parts change: a fixed CTLE or FFE keeps the form's own values.
    const searched = resultDoc?.analysis?.equalization_search ?? {};
    if (c.ctle) {
      $('eye-ctle').checked = true; $('eye-ctle-dc').value = String(c.ctle.dc_gain_db);
      $('eye-ctle-fz').value = String(c.ctle.fz_hz / 1e9); $('eye-ctle-fp1').value = String(c.ctle.fp1_hz / 1e9); $('eye-ctle-fp2').value = String(c.ctle.fp2_hz / 1e9);
      if (c.ctle.dc_gain2_db !== undefined) { $('eye-ctle-dc2').value = String(c.ctle.dc_gain2_db); $('eye-ctle-flf').value = String(c.ctle.f_lf_hz / 1e9); }
    } else if (searched.ctle_dc_gain_db && c.ctle_dc_gain_db !== null) { $('eye-ctle').checked = true; $('eye-ctle-dc').value = String(c.ctle_dc_gain_db); }
    if (c.dfe_taps !== undefined) { $('eye-dfe').checked = c.dfe_taps > 0; if (c.dfe_taps > 0) $('eye-dfe-taps').value = String(c.dfe_taps); }
    if (searched.ffe && c.ffe_taps) { $('eye-ffe').checked = true; $('eye-ffe-taps').value = c.ffe_taps.join(', '); $('eye-ffe-main').value = String(c.ffe_main); }
    $('eye-search').checked = false;
    toggles(); stale();
    say('Setting applied to the form. Calculate to see its eyes without the search.', 'success');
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
  $('eye-dc').addEventListener('change', () => dcInfo(null));
  $('eye-which').addEventListener('change', drawStatistical);
  $('eye-aggr-add').addEventListener('click', () => {
    const victim = Object.entries(link).filter(([, w]) => Number(w.drive)).map(([p, w]) => `${p}=${w.drive}`).join(', ');
    aggressors.push({name: `aggressor ${aggressors.length + 1}`, drive: victim, pattern: 'prbs', order: '9', length: '', bits: '', offset_ui: '0.5', swing_v: $('eye-swing').value, gbps: ''});
    stale(); renderAggressors();
  });
  for (const el of root.querySelectorAll('.analysis-inspector input:not([type=file]), .analysis-inspector select'))
    if (el.id !== 'eye-source') el.addEventListener(el.tagName === 'SELECT' || el.type === 'checkbox' ? 'change' : 'input', () => { stale(); toggles(); });
  // IBIS: mounted after the listeners above, so choosing a model does not mark a result out of date.
  let ibisRise = null;
  mountIbis($('eye-ibis'), {transport, download,
    frequencies: () => chosen()?.frequency_hz ?? Array.from({length: 41}, (_, k) => k * 0.5e9),
    onEdge: rise => { ibisRise = rise; $('eye-rise').value = rise.text; stale(); }});
  if (ami) mountAmi($('eye-ami'), {client: ami, download, say: (text, kind) => say(text, kind),
    buildDocument: async () => (await documentText()).document, renderEye: (eye, doc) => { receiptText = ''; renderResult(eye, doc); controls(); }});
  else $('eye-ami-box').hidden = true;
  $('eye-run').addEventListener('click', () => task('Calculating the eye in the engine…', async () => {
    const built = await documentText();
    const reply = await transport.run({action: 'eye-run', text: built.document_text});
    const execution = reply.receipt.execution;
    if (execution.status !== 'complete') {
      result = null; receiptText = ''; $('eye-result').hidden = true;
      throw new Error(execution.error?.type === 'EyeCancelled' ? `Stopped by the ${built.document.budgets.max_seconds} s time budget: ${execution.error.message}` : execution.error?.message ?? 'The eye analysis did not complete.');
    }
    receiptText = reply.receipt_text; renderResult(execution.result, built.document);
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
        renderResult(reply.result, reply.document);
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
