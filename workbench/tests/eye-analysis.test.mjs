// Eye analysis helpers (ui/eye.js): the sipi.eye/1 document is explicit, display units become
// SI exactly, a saved document reopens to the same document, and the drawn bathtubs and
// outline are plain selections of the engine's BER map.
//   node --test workbench/tests/eye-analysis.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {EYE_SCHEMA, linkPreset, dcMode, defaultState, eyeDocument, stateFromDocument, bathtubs, statEye, contourSegments, logBer, LOG_FLOOR, berColor, warningKind, WARNING_GUIDANCE, eyeCost, maskShape, searchBlock, maskOutline, aggressorDoc, aggressorRow, candidateSetting} from '../ui/eye.js';

const network = {kind: 'touchstone', text: '# GHz S RI R 50\n1 0 0 1 0 1 0 0 0\n', ports: 2, port_names: ['in', 'out']};

test('link presets: a near/far pair is differential, two ports end to end', () => {
  const pair = linkPreset(['near:p', 'near:n', 'far:p', 'far:n']);
  assert.deepEqual(Object.fromEntries(Object.entries(pair).map(([k, v]) => [k, [v.drive, v.observe, v.termination]])),
    {'near:p': ['0.5', '0', '50'], 'near:n': ['-0.5', '0', '50'], 'far:p': ['0', '1', '50'], 'far:n': ['0', '-1', '50']});
  const two = linkPreset(['in', 'out']);
  assert.deepEqual([two.in.drive, two.out.observe, two.in.observe], ['1', '1', '0']);
  assert.equal(dcMode([0, 1e9]), 'given'); assert.equal(dcMode([5e7, 1e8]), 'extrapolate'); assert.equal(dcMode(undefined), 'extrapolate');
});

test('the default document is explicit and in SI units', () => {
  const doc = eyeDocument(network, linkPreset(['in', 'out']), defaultState());
  assert.equal(doc.schema, EYE_SCHEMA);
  assert.deepEqual(doc.signal, {bit_rate_bps: 10e9, modulation: 'nrz', samples_per_ui: 16, pattern: {kind: 'prbs', order: 7, bits: null}, swing_v: 0.8});
  assert.deepEqual(doc.link, {drive: {in: 1}, observe: {out: 1}, terminations_ohms: {in: 50, out: 50}, aggressors: []});
  assert.deepEqual(doc.tx, {model: 'builtin', rise: {kind: 'gaussian', t20_80_s: 30e-12}, ffe: null});
  assert.deepEqual(doc.rx, {ctle: null, dfe: null});
  assert.deepEqual(doc.time_domain, {window_ui: 64, pre_ui: 4, post_cursors: 50, dc: 'extrapolate', band_taper: 0.1, causality: 'report', passivity: 'report'});
  assert.deepEqual(doc.analysis.statistical_eye, {target_ber: 1e-12, noise_sigma_v: 1e-3, rj_ui: 0.01, dj_ui: 0.05, sj_ui: 0, voltage_bins: 256, isi_oversample: 16});
  assert.deepEqual(doc.budgets, {max_waveform_samples: 2 ** 20, max_seconds: 30});
});

test('equalization, explicit bits and GHz/ps/mV fields convert exactly', () => {
  const s = defaultState();
  Object.assign(s.tx, {ffe: true, ffe_taps: '-0.1, 0.8, -0.1', ffe_main: '1', rise_ps: '25'});
  Object.assign(s.rx, {ctle: true, dc_gain_db: '-6', fz_ghz: '2.5', fp1_ghz: '10', fp2_ghz: '25', dfe: true, dfe_taps: '3'});
  Object.assign(s.signal, {pattern: 'bits', bits: '0110 1001', gbps: '16'});
  Object.assign(s.stat, {noise_mv: '2.5'}); s.bit.on = false;
  const doc = eyeDocument(network, linkPreset(['in', 'out']), s);
  assert.deepEqual(doc.tx.ffe, {taps: [-0.1, 0.8, -0.1], main: 1}); assert.equal(doc.tx.rise.t20_80_s, 25e-12);
  assert.deepEqual(doc.rx, {ctle: {dc_gain_db: -6, fz_hz: 2.5e9, fp1_hz: 10e9, fp2_hz: 25e9}, dfe: {taps: 3, phase: 'main-cursor'}});
  assert.deepEqual(doc.signal.pattern, {kind: 'bits', bits: '01101001'}); assert.equal(doc.signal.bit_rate_bps, 16e9);
  assert.equal(doc.analysis.bit_eye, null); assert.equal(doc.analysis.statistical_eye.noise_sigma_v, 2.5e-3);
});

test('refusals before the engine: no channel, no drive, non-numbers, fractions', () => {
  assert.throws(() => eyeDocument(null, {}, defaultState()), /Choose a channel/);
  const quiet = linkPreset(['in', 'out']); quiet.in.drive = '0';
  assert.throws(() => eyeDocument(network, quiet, defaultState()), /Drive at least one port/);
  const blind = linkPreset(['in', 'out']); blind.out.observe = '0';
  assert.throws(() => eyeDocument(network, blind, defaultState()), /Observe at least one port/);
  const s = defaultState(); s.signal.samples_per_ui = '16.5';
  assert.throws(() => eyeDocument(network, linkPreset(['in', 'out']), s), /whole number for samples per UI/);
  const t = linkPreset(['in', 'out']); t.out.termination = 'x';
  assert.throws(() => eyeDocument(network, t, defaultState()), /termination of out/);
});

test('a saved document reopens to the same document, aggressors kept', () => {
  const s = defaultState();
  Object.assign(s.rx, {ctle: true, dfe: true}); s.tx.ffe = true; s.signal.prbs_bits = '1000';
  s.aggressors = [{name: 'x', drive: 'in=1', pattern: 'prbs', order: '9', length: '', bits: '', offset_ui: '0.25', swing_v: '0.4', gbps: ''}];
  const doc = eyeDocument(network, linkPreset(['in', 'out']), s);
  const {link, state} = stateFromDocument(JSON.parse(JSON.stringify(doc)));
  assert.deepEqual(eyeDocument(network, link, state), doc);
  assert.deepEqual(state.aggressors, s.aggressors);
  assert.deepEqual(doc.link.aggressors, [{name: 'x', drive: {in: 1}, pattern: {kind: 'prbs', order: 9, bits: null}, offset_ui: 0.25, swing_v: 0.4}]);
});

test('bathtubs are a row and a column of the BER map; the outline follows the target', () => {
  const stat = {phase_ui: [-0.5, 0, 0.5], voltage_v: [-0.1, -0.001, 0.1], best_phase_ui: 0,
    ber: [[0.5, 0.5, 0.5], [0.5, 1e-15, 0.5], [0.5, 0.5, 0.5]]};
  const t = bathtubs(stat);
  assert.deepEqual(t.timing.ber, [0.5, 1e-15, 0.5]); assert.equal(t.timing.voltage_v, -0.001);
  assert.deepEqual(t.voltage.ber, [0.5, 1e-15, 0.5]); assert.equal(t.voltage.phase_ui, 0);
  assert.equal(logBer(0), LOG_FLOOR); assert.equal(logBer(1e-12), -12);
  const logs = stat.ber.map(r => r.map(logBer));
  const segments = contourSegments(logs, stat.phase_ui, stat.voltage_v, -12);
  assert.equal(segments.length, 4, 'a closed outline around the single open cell');
  for (const [x1, y1, x2, y2] of segments) for (const x of [x1, x2]) assert.ok(Math.abs(x) < 0.5);
  assert.equal(berColor(-16), null, 'the open eye is blank'); assert.ok(berColor(-1) && berColor(-13));
});

test('PAM4: the pam4 block exists only for PAM4; 1/3 is exact and reopens unchanged', () => {
  const s = defaultState(); s.signal.modulation = 'pam4';
  const doc = eyeDocument(network, linkPreset(['in', 'out']), s);
  assert.deepEqual(doc.signal.pam4, {inner_level: 1 / 3});
  assert.equal('pam4' in eyeDocument(network, linkPreset(['in', 'out']), defaultState()).signal, false);
  s.signal.inner_level = '0.3';
  const mismatch = eyeDocument(network, linkPreset(['in', 'out']), s);
  assert.equal(mismatch.signal.pam4.inner_level, 0.3);
  for (const d of [doc, mismatch]) { const {link, state} = stateFromDocument(JSON.parse(JSON.stringify(d))); assert.deepEqual(eyeDocument(network, link, state), d); }
});

test('PAM4 statistical eyes: each eye is its own map around the midpoint of its levels', () => {
  const map = v => [[0.5, 0.5, 0.5], [0.5, v, 0.5], [0.5, 0.5, 0.5]];
  const stat = {phase_ui: [-0.5, 0, 0.5], voltage_v: [-0.2, 0, 0.2], target_ber: 1e-12, levels_v: [-0.3, -0.1, 0.1, 0.3],
    ber: [map(1e-3), map(1e-20), map(1e-5)], eyes: [{best_phase_ui: 0, height_v: 0.01, width_ui: 0.1}, {best_phase_ui: 0, height_v: 0.02, width_ui: 0.2}, {best_phase_ui: 0, height_v: 0.03, width_ui: 0.3}]};
  assert.equal(statEye(stat, 0).threshold_v, -0.2); assert.equal(statEye(stat, 1).threshold_v, 0); assert.ok(Math.abs(statEye(stat, 2).threshold_v - 0.2) < 1e-15);
  assert.deepEqual(bathtubs(stat, 1).timing.ber, [0.5, 1e-20, 0.5]);
  assert.equal(bathtubs(stat, 2).timing.voltage_v, 0.2, 'the upper eye is read at its own threshold');
  assert.equal(bathtubs(stat, 2).eye.width_ui, 0.3, 'the width shown is the engine\'s');
});

test('engine warnings are classified for a guidance line and keep their own text', () => {
  assert.equal(warningKind('sigma_max(S) 1.02 exceeds 1 at 1e+10 Hz: the sampled network is not passive; nothing is repaired.'), 'passivity');
  assert.equal(warningKind('precursor area fraction 0.02 exceeds 0.001: response arrives before t = 0.'), 'causality');
  assert.equal(warningKind('window tail energy fraction 0.01 exceeds 1e-06: the response may wrap around; lengthen window_ui.'), 'window');
  assert.equal(warningKind('the shaped transfer is still 0.126 of its maximum where the data band ends (2e+10 Hz): ...'), 'band-edge');
  assert.equal(warningKind('something new'), 'other');
  for (const text of Object.values(WARNING_GUIDANCE)) assert.match(text, /^[A-Z][a-z ]+: /);
});

test('eye cost: waveform samples, statistical grid and field solves decide the device hand-off', () => {
  const doc = eyeDocument(network, linkPreset(['in', 'out']), defaultState());
  assert.equal(eyeCost(doc), 'light');
  assert.equal(eyeCost({...doc, signal: {...doc.signal, pattern: {kind: 'prbs', order: 15, bits: null}}}), 'heavy');
  assert.equal(eyeCost({...doc, signal: {...doc.signal, pattern: {kind: 'prbs', order: 31, bits: 1000}}}), 'light', 'an explicit length counts');
  assert.equal(eyeCost({...doc, network: {kind: 'transmission-line'}}), 'heavy');
});

test('optional engine blocks (mask, equalization search, edge jitter) are absent unless used', () => {
  const doc = eyeDocument(network, linkPreset(['in', 'out']), defaultState());
  assert.equal('edge_jitter' in doc.tx, false); assert.equal('mask' in doc.analysis, false); assert.equal('equalization_search' in doc.analysis, false);
  const s = defaultState();
  s.edge = {on: true, rj_ui: '0.02', dj_ui: '0.05', sj_ui: '0.01', sj_mhz: '100', seed: '7'};
  s.mask = {...s.mask, on: true, width_ui: '0.4', height_mv: '100', flat_ui: '0.2', centre_ui: '0.05'};
  Object.assign(s.rx, {ctle: true}); s.search = {on: true, ctle_gains: '-6, -3', ffe: '0, 1 | 1\n-0.1, 0.9 | 1', objective: 'statistical'};
  const full = eyeDocument(network, linkPreset(['in', 'out']), s);
  assert.deepEqual(full.tx.edge_jitter, {rj_ui: 0.02, dj_ui: 0.05, sj_ui: 0.01, sj_frequency_hz: 100e6, seed: 7});
  assert.deepEqual(full.analysis.mask, {shape: {kind: 'hexagon', width_ui: 0.4, height_v: 0.1, flat_ui: 0.2}, centre_ui: 0.05});
  assert.deepEqual(full.analysis.equalization_search, {ctle_dc_gain_db: [-6, -3], ffe: [{taps: [0, 1], main: 1}, {taps: [-0.1, 0.9], main: 1}], objective: 'statistical'});
  const {link, state} = stateFromDocument(JSON.parse(JSON.stringify(full)));
  assert.deepEqual(eyeDocument(network, link, state), full, 'reopens to the same document');
});

test('mask shapes, outlines and search lists', () => {
  assert.deepEqual(maskShape({kind: 'polygon', points: '-0.2, 0; 0, -50; 0.2, 0; 0, 50'}), {kind: 'polygon', points: [[-0.2, 0], [0, -0.05], [0.2, 0], [0, 0.05]]});
  assert.throws(() => maskShape({kind: 'polygon', points: '0.1; 0.2'}), /UI, mV/);
  const centre = {centre_phase_ui: 0.1, centre_v: 0.002};
  assert.deepEqual(maskOutline({kind: 'hexagon', width_ui: 0.4, height_v: 0.1, flat_ui: 0}, centre).map(([u, v]) => [+u.toFixed(12), +v.toFixed(9)]),
    [[-0.1, 2], [0.1, -48], [0.3, 2], [0.1, 52]], 'a diamond like the engine EyeMask.hexagon with flat 0');
  assert.equal(maskOutline({kind: 'hexagon', width_ui: 0.4, height_v: 0.1, flat_ui: 0.2}, centre).length, 6);
  assert.deepEqual(searchBlock({ctle_gains: '', ffe: '1 | 0', objective: 'peak-distortion'}), {ctle_dc_gain_db: null, ffe: [{taps: [1], main: 0}], objective: 'peak-distortion'});
  assert.throws(() => searchBlock({ctle_gains: '', ffe: '', objective: 'peak-distortion'}), /CTLE gains, poles, FFE candidates or DFE tap counts/);
  assert.throws(() => searchBlock({ctle_gains: '', ffe: '0.1, 0.9', objective: 'peak-distortion'}), /taps \| main tap/);
});

test('eye cost counts search candidates and edge-jitter work', () => {
  const base = eyeDocument(network, linkPreset(['in', 'out']), defaultState());
  const search = n => ({...base, analysis: {...base.analysis, equalization_search: {ctle_dc_gain_db: Array(n).fill(0), ffe: null, objective: 'peak-distortion'}}});
  assert.equal(eyeCost(search(16)), 'light', '16 × PRBS7 at 16 samples/UI');
  assert.equal(eyeCost(search(256)), 'heavy');
  assert.equal(eyeCost({...base, tx: {...base.tx, edge_jitter: {}}}), 'light', 'PRBS7 edge jitter');
  assert.equal(eyeCost({...base, signal: {...base.signal, pattern: {kind: 'prbs', order: 11, bits: null}}, tx: {...base.tx, edge_jitter: {}}}), 'heavy', 'PRBS11 edge jitter');
});

test('aggressors: synchronous without a bit rate, asynchronous with one; rows round-trip', () => {
  const sync = aggressorDoc({name: ' near ', drive: 'in=0.5, out=-0.5', pattern: 'prbs', order: '9', length: '1000', bits: '', offset_ui: '0.5', swing_v: '0.4', gbps: ''});
  assert.deepEqual(sync, {name: 'near', drive: {in: 0.5, out: -0.5}, pattern: {kind: 'prbs', order: 9, bits: 1000}, offset_ui: 0.5, swing_v: 0.4});
  const async = aggressorDoc({name: 'far', drive: 'in=1', pattern: 'bits', order: '9', length: '', bits: '01 10', offset_ui: '0.37', swing_v: '0.8', gbps: '12.5'});
  assert.deepEqual(async, {name: 'far', drive: {in: 1}, pattern: {kind: 'bits', bits: '0110'}, offset_ui: 0.37, swing_v: 0.8, bit_rate_bps: 12.5e9});
  for (const a of [sync, async]) assert.deepEqual(aggressorDoc(aggressorRow(a)), a);
  assert.throws(() => aggressorDoc({name: 'x', drive: 'in', pattern: 'prbs', order: '9', length: '', offset_ui: '0', swing_v: '1', gbps: ''}), /port=weight/);
  // Only nested line extractions count as field solves for the device hand-off.
  const base = eyeDocument(network, linkPreset(['in', 'out']), defaultState());
  assert.equal(eyeCost({...base, network: {kind: 'network-assembly', document: {network: {kind: 'touchstone'}}}}), 'light');
  assert.equal(eyeCost({...base, network: {kind: 'network-assembly', document: {network: {kind: 'transmission-line'}}}}), 'heavy');
});

test('CTLE second form, DFE limit and extended search lists: written only when filled in, and they reopen', () => {
  const plain = eyeDocument(network, linkPreset(['in', 'out']), defaultState());
  const s = defaultState();
  s.rx = {...s.rx, ctle: true, dfe: true, dfe_taps: '3'};
  const base = eyeDocument(network, linkPreset(['in', 'out']), s);
  assert.deepEqual(Object.keys(base.rx.ctle), ['dc_gain_db', 'fz_hz', 'fp1_hz', 'fp2_hz'], 'no second form unless filled in');
  assert.deepEqual(base.rx.dfe, {taps: 3, phase: 'main-cursor'}, 'no limit unless filled in');
  assert.deepEqual(plain.rx, {ctle: null, dfe: null});
  s.rx = {...s.rx, dc_gain2_db: '-4', f_lf_ghz: '0.2', dfe_limit: '0.1'};
  s.search = {...s.search, on: true, ctle_gains: '-6, -3', ctle_fz: '1.5, 2.5', ctle_fp2: '20', dfe_taps: '0, 2'};
  const doc = eyeDocument(network, linkPreset(['in', 'out']), s);
  assert.deepEqual(doc.rx.ctle, {dc_gain_db: -3, fz_hz: 2e9, fp1_hz: 8e9, fp2_hz: 20e9, dc_gain2_db: -4, f_lf_hz: 0.2e9});
  assert.deepEqual(doc.rx.dfe, {taps: 3, phase: 'main-cursor', limit: 0.1});
  assert.deepEqual(doc.analysis.equalization_search, {ctle_dc_gain_db: [-6, -3], ffe: null, objective: 'peak-distortion',
    ctle_fz_hz: [1.5e9, 2.5e9], ctle_fp2_hz: [20e9], dfe_taps: [0, 2]});
  const again = stateFromDocument(JSON.parse(JSON.stringify(doc)));
  assert.deepEqual(eyeDocument(network, again.link, again.state), doc, 'the saved document reopens to the same document');
  const perTap = defaultState();
  perTap.rx = {...perTap.rx, dfe: true, dfe_taps: '2', dfe_limit: '0.1, 0.05'};
  assert.deepEqual(eyeDocument(network, linkPreset(['in', 'out']), perTap).rx.dfe.limit, [0.1, 0.05]);
  const half = defaultState();
  half.rx = {...half.rx, ctle: true, dc_gain2_db: '-4'};
  assert.throws(() => eyeDocument(network, linkPreset(['in', 'out']), half), /second CTLE gain and its pole-zero frequency/);
  assert.deepEqual(searchBlock({ctle_gains: '', ffe: '', objective: 'peak-distortion', dfe_taps: '1, 2'}),
    {ctle_dc_gain_db: null, ffe: null, objective: 'peak-distortion', dfe_taps: [1, 2]});
  assert.equal(candidateSetting({ctle: {dc_gain_db: -3, fz_hz: 2e9, fp1_hz: 8e9, fp2_hz: 20e9}, dfe_taps: 2}), 'fz 2 · fp1 8 · fp2 20 GHz; DFE 2');
  assert.equal(candidateSetting({ctle_dc_gain_db: -3}), '—');
});

test('aggressor jitter: empty groups are absent, filled groups round-trip, a seed is required', () => {
  const row = {name: 'n', drive: 'in=1', pattern: 'prbs', order: '7', length: '', bits: '', offset_ui: '0.5', swing_v: '0.3', gbps: ''};
  assert.deepEqual(Object.keys(aggressorDoc({...row, ej_rj: ' ', tj_dj: ''})).sort(), ['drive', 'name', 'offset_ui', 'pattern', 'swing_v']);
  const doc = aggressorDoc({...row, ej_rj: '0.02', ej_seed: '8', tj_dj: '0.05'});
  assert.deepEqual(doc.edge_jitter, {rj_ui: 0.02, dj_ui: 0, sj_ui: 0, sj_frequency_hz: 0, seed: 8});
  assert.deepEqual(doc.timing_jitter, {rj_ui: 0, dj_ui: 0.05, sj_ui: 0});
  const full = {...doc, bit_rate_bps: 7.7e9, edge_jitter: {rj_ui: 0.02, dj_ui: 0.04, sj_ui: 0.01, sj_frequency_hz: 2e8, seed: 9}};
  assert.deepEqual(aggressorDoc(aggressorRow(full)), full);
  assert.throws(() => aggressorDoc({...row, ej_rj: '0.02'}), /edge-jitter seed of aggressor n/);
  assert.throws(() => aggressorDoc({...row, tj_rj: 'x'}), /timing RJ of aggressor n/);
});
