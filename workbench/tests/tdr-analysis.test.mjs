// TDR/TDT helpers (ui/tdr.js): the window rule, an explicit sipi.tdr/1 document in SI units
// that reopens unchanged, default ports, note kinds and the device-cost rule.
//   node --test workbench/tests/tdr-analysis.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {TDR_SCHEMA, windowRule, dcMode, defaultState, measurementPorts, defaultPorts, networkPorts, tdrDocument, stateFromDocument, tdrCost, noteKind, NOTE_GUIDANCE} from '../ui/tdr.js';

const network = {kind: 'touchstone', text: '# GHz S RI R 50\n0 0 0 1 0 1 0 0 0\n1 0 0 1 0 1 0 0 0\n', ports: 2, port_names: ['near:s', 'far:s']};
const grid = Array.from({length: 401}, (_, k) => k * 50e6);

test('window rule: at least 1/Δf of the data, suggested in whole nanoseconds', () => {
  const rule = windowRule(grid);
  assert.equal(rule.spacing_hz, 50e6); assert.ok(Math.abs(rule.minimum_s - 20e-9) < 1e-21); assert.ok(Math.abs(rule.suggested_s - 20e-9) < 1e-21);
  assert.ok(Math.abs(windowRule([0, 30e6, 60e6]).suggested_s - 34e-9) < 1e-21, '33.3 ns rounds up');
  assert.equal(windowRule([1e9]), null);
  const s = defaultState(grid);
  assert.equal(s.duration_ns, '20'); assert.equal(s.dc, 'auto'); assert.equal(s.dc_fallback, 'given'); assert.equal(defaultState([1e8, 2e8]).dc_fallback, 'extrapolate'); assert.equal(dcMode([0]), 'given');
});

test('ports: mixed-mode names, far end of the first port, saved networks', () => {
  assert.deepEqual(measurementPorts('mixed-mode', ['a']), ['d_near', 'd_far', 'c_near', 'c_far']);
  assert.deepEqual(defaultPorts(['near:p', 'near:n', 'far:p', 'far:n']), {port: 'near:p', input_port: 'near:p', output_port: 'far:p'});
  assert.deepEqual(defaultPorts(['d_near', 'd_far', 'c_near', 'c_far']).output_port, 'd_far');
  assert.deepEqual(defaultPorts(['p1', 'p2', 'p3']).output_port, 'p3');
  assert.deepEqual(networkPorts({kind: 'rlgc', names: ['s']}), ['near:s', 'far:s']);
  assert.deepEqual(networkPorts(network), ['near:s', 'far:s']);
});

test('the document is explicit and in SI units; peeling and distance only when chosen', () => {
  const s = {...defaultState(grid), port: 'near:s'};
  const doc = tdrDocument(network, s);
  assert.equal(doc.schema, TDR_SCHEMA);
  assert.deepEqual(doc.measurement, {kind: 'tdr', basis: 'single-ended', port: 'near:s'});
  assert.deepEqual(doc.rise, {kind: 'gaussian', t20_80_s: 30e-12});
  assert.deepEqual(doc.time_domain, {dt_s: 3e-12, duration_s: 20e-9, pre_time_s: 0.2e-9, dc: 'given', band_taper: 0.1});
  assert.equal(doc.distance, null); assert.equal('layer_peeling' in doc, false);
  const peeled = tdrDocument(network, {...s, distance: 'eps_eff', eps_eff: '3.7', peel: true, peel_until_ns: '1.5'});
  assert.deepEqual(peeled.distance, {eps_eff: 3.7}); assert.deepEqual(peeled.layer_peeling, {peel_until_s: 1.5e-9});
  const tdt = tdrDocument(network, {...s, kind: 'tdt', input_port: 'near:s', output_port: 'far:s', peel: true, distance: 'velocity', velocity: '1.5e8'});
  assert.deepEqual(tdt.measurement, {kind: 'tdt', basis: 'single-ended', input_port: 'near:s', output_port: 'far:s'});
  assert.equal('layer_peeling' in tdt, false, 'peeling is TDR only'); assert.deepEqual(tdt.distance, {velocity_m_per_s: 1.5e8});
  for (const d of [doc, peeled, tdt]) assert.deepEqual(tdrDocument(network, stateFromDocument(JSON.parse(JSON.stringify(d)))), d);
  assert.throws(() => tdrDocument(null, s), /Choose a network/);
  assert.throws(() => tdrDocument(network, {...s, dt_ps: 'x'}), /time step/);
});

test('cost: time samples, peeling layers and field solves', () => {
  const doc = tdrDocument(network, {...defaultState(grid), port: 'near:s'});
  assert.equal(tdrCost(doc), 'light', '20 ns / 3 ps');
  assert.equal(tdrCost({...doc, time_domain: {...doc.time_domain, dt_s: 0.1e-12}}), 'heavy');
  assert.equal(tdrCost({...doc, layer_peeling: {peel_until_s: 20e-9}}), 'heavy');
  assert.equal(tdrCost({...doc, network: {kind: 'transmission-line'}}), 'heavy');
});

test('engine notes are classified for a guidance line; the causality note is not a window note', () => {
  assert.equal(noteKind('Z(t) is a first-order reflection reading: multiple reflections, ...'), 'first-order');
  assert.equal(noteKind('the layer-peeled profile assumes a lossless line of uniform layers dt/2 long; ...'), 'peeled');
  assert.equal(noteKind('precursor area fraction 0.02 exceeds 0.0001: response arrives before t = 0. Check ... a tail wrapped by a short window_ui ...'), 'causality');
  assert.equal(noteKind('window tail energy fraction 8.9e-06 exceeds 1e-08: the response may wrap around; lengthen window_ui.'), 'window');
  assert.equal(noteKind('sigma_max(S) 1.01 exceeds 1 at 1e+10 Hz: the sampled network is not passive; nothing is repaired.'), 'passivity');
  assert.equal(noteKind('grid Nyquist 1.7e+11 Hz exceeds the data band 2e+10 Hz; transfer is zero above the data band'), null);
  for (const text of Object.values(NOTE_GUIDANCE)) assert.match(text, /^[A-Z][a-z-]+( [a-z]+)?: /);
});
