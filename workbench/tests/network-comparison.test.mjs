// Measured-versus-model comparison helpers (ui/comparison.js): the document sent to the
// engine is explicit, unit conversion is exact and a saved document reopens to the same form.
//   node --test workbench/tests/network-comparison.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {COMPARISON_SCHEMA, MIXED_PORTS, KINDS, defaultPairs, quantityPorts, defaultQuantities, comparisonDocument, stateFromDocument, quantitySeries} from '../ui/comparison.js';

const touchstone = {kind: 'touchstone', text: '# GHz S RI R 50\n1 0 0 1 0 1 0 0 0\n', ports: 2, port_names: ['P1', 'P2']};
const model = {kind: 'touchstone', text: '# GHz S RI R 50\n1 0 0 1 0 1 0 0 0\n', ports: 2, port_names: ['a', 'b']};
const base = () => ({
  measured: touchstone, model,
  provenance: {label: ' coupon A ', file_name: 'coupon.s2p', instrument: '', date: '2026-11-01', notes: '', sha256: ''},
  pairs: defaultPairs(['P1', 'P2'], ['a', 'b']),
  reference: {kind: 'require-equal', ohms: '50'},
  frequency: {grid: 'model', interpolation: 'none', outside: 'reject'},
  basis: 'single-ended',
  quantities: defaultQuantities(['a', 'b']),
  bands: [],
});

test('ports pair by position and quantities default to transmission', () => {
  assert.deepEqual(defaultPairs(['P1', 'P2'], ['a', 'b']).map(p => [p.model, p.measured]), [['a', 'P1'], ['b', 'P2']]);
  assert.deepEqual(quantityPorts('single-ended', defaultPairs(['1', '2'], ['x', 'y'])), ['x', 'y']);
  assert.deepEqual(quantityPorts('mixed-mode', []), MIXED_PORTS);
  const q = defaultQuantities(['near:p', 'near:n', 'far:p', 'far:n']);
  assert.deepEqual(q.map(x => [x.kind, x.output_port, x.input_port]), [['magnitude_db', 'far:p', 'near:p'], ['phase_deg', 'far:p', 'near:p']]);
  assert.equal(defaultQuantities(MIXED_PORTS)[0].output_port, 'd_far');
  assert.equal(defaultQuantities(['s'])[0].output_port, 's');
});

test('the document is explicit: no delays, no limits and require-equal by default', () => {
  const doc = comparisonDocument(base());
  assert.equal(doc.schema, COMPARISON_SCHEMA);
  assert.deepEqual(doc.measured.provenance, {label: 'coupon A', file_name: 'coupon.s2p', date: '2026-11-01'});
  assert.deepEqual(doc.ports, [{measured: 'P1', model: 'a'}, {measured: 'P2', model: 'b'}]);
  assert.deepEqual(doc.reference, {kind: 'require-equal'});
  assert.equal(doc.port_delay_s, null);
  assert.deepEqual(doc.frequency, {grid: 'model', interpolation: 'none', outside: 'reject'});
  assert.deepEqual(doc.quantities[0], {name: 'S(b, a) dB', kind: 'magnitude_db', output_port: 'b', input_port: 'a', limit: null});
  assert.deepEqual(doc.bands, []);
});

test('display units become SI: ps delays, ps group-delay limits, GHz bands', () => {
  const state = base();
  state.pairs[1].measured_ps = '12.5'; state.pairs[0].model_ps = '-3';
  state.reference = {kind: 'renormalize', ohms: '45'};
  state.quantities.push({name: 'delay', kind: 'group_delay_s', output_port: 'b', input_port: 'a', limit: '2', floor: '1e-3'});
  state.quantities[0].limit = '0.05';
  state.bands = [{name: 'low', from_ghz: '0', to_ghz: '1.5'}];
  const doc = comparisonDocument(state);
  assert.deepEqual(doc.port_delay_s, {measured_s: [0, 12.5e-12], model_s: [-3e-12, 0]});
  assert.deepEqual(doc.reference, {kind: 'renormalize', reference_ohms: 45});
  assert.equal(doc.quantities[0].limit, 0.05);
  assert.deepEqual(doc.quantities[2], {name: 'delay', kind: 'group_delay_s', output_port: 'b', input_port: 'a', limit: 2e-12, magnitude_floor: 1e-3});
  assert.equal('magnitude_floor' in doc.quantities[0], false, 'only group delay has a floor');
  assert.deepEqual(doc.bands, [{name: 'low', frequency_hz: [0, 1.5e9]}]);
  // An empty floor is the engine's explicit 0 (only exact zeros are undefined).
  state.quantities[2].floor = '';
  assert.equal(comparisonDocument(state).quantities[2].magnitude_floor, 0);
});

test('missing choices and non-numbers are refused before the engine', () => {
  assert.throws(() => comparisonDocument({...base(), model: undefined}), /Choose a measured file and a model network/);
  assert.throws(() => comparisonDocument({...base(), provenance: {label: '  '}}), /measurement label/);
  assert.throws(() => comparisonDocument({...base(), quantities: []}), /at least one quantity/);
  const s = base(); s.quantities[0].limit = 'abc';
  assert.throws(() => comparisonDocument(s), /limit of S\(b, a\) dB/);
  const r = base(); r.reference = {kind: 'renormalize', ohms: ''};
  assert.throws(() => comparisonDocument(r), /reference/);
});

test('a saved document reopens to the same form and the same document', () => {
  const state = base();
  state.pairs[1].measured_ps = '12.5';
  state.quantities.push({name: 'delay', kind: 'group_delay_s', output_port: 'b', input_port: 'a', limit: '2', floor: '0.001'});
  state.bands = [{name: 'low', from_ghz: '0', to_ghz: '1.5'}];
  state.basis = 'single-ended';
  const doc = comparisonDocument(state);
  const again = comparisonDocument(stateFromDocument(JSON.parse(JSON.stringify(doc))));
  assert.deepEqual(again, doc);
});

test('plot series use display units and keep undefined samples undefined', () => {
  const gd = {kind: 'group_delay_s', measured: [1e-9, null], model: [1.1e-9, null], difference: [1e-10, null], abs_difference: [1e-10, null]};
  const s = quantitySeries(gd);
  assert.deepEqual(s.values[0][1].map(v => v && Math.round(v)), [1000, null]);
  assert.deepEqual(s.difference.map(v => v && Math.round(v)), [100, null]);
  assert.equal(s.unit, 'ps');
  const c = quantitySeries({kind: 'complex', measured: {real: [3], imag: [4]}, model: {real: [0], imag: [1]}, abs_difference: [Math.hypot(3, 3)]});
  assert.deepEqual(c.values.map(v => v[1][0]), [5, 1]);
  assert.equal(c.diffUnit, '|ΔS|');
  assert.deepEqual(Object.keys(KINDS), ['magnitude_db', 'phase_deg', 'complex', 'group_delay_s']);
});
