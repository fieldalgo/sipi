import test from 'node:test';
import assert from 'node:assert/strict';
import {searchRequest, studyRequest, displayValue} from '../ui/catalog.js';

const entry = {template: 'asymmetric_coupled_microstrip', search_variables: ['left_width', 'right_width'], study_variables: ['eps_r', 'gap', 'left_width'],
  parameters: [{name: 'left_width', kind: 'length'}, {name: 'right_width', kind: 'length'}, {name: 'gap', kind: 'length'}, {name: 'eps_r', kind: 'relative_permittivity'}, {name: 'box_width', kind: 'length'}]};
const resolved = {left_width: 3e-4, right_width: 2.5e-4, gap: 2e-4, eps_r: 4, box_width: 0.016};

test('searches send resolved parameters, SI bounds and an explicit variable for unequal pairs', () => {
  const r = searchRequest(entry, resolved, null, {variable: 'right_width', target: 100, lower: 0.1, upper: 0.6, tolerance: 0.1});
  assert.deepEqual(r, {action: 'design', template: entry.template, parameters: resolved, design: {target: 100, bounds: [0.1 * 1e-3, 0.6 * 1e-3], tolerance: 0.1, variable: 'right_width'}});
  const single = searchRequest({...entry, search_variables: ['width'], parameters: [{name: 'width', kind: 'length'}]}, {width: 1}, {edge_size: 1}, {variable: 'width', target: 50, lower: 0.1, upper: 1, tolerance: 0.05});
  assert.equal(single.design.variable, undefined); assert.deepEqual(single.mesh, {edge_size: 1});
  assert.throws(() => searchRequest(entry, resolved, null, {variable: 'gap', target: 100, lower: .1, upper: .6, tolerance: .1}), /not validated/);
  assert.throws(() => searchRequest(entry, resolved, null, {variable: 'left_width', target: 100, lower: .6, upper: .1, tolerance: .1}), /increasing bounds/);
  assert.throws(() => searchRequest({...entry, search_variables: []}, resolved, null, {variable: 'width', target: 1, lower: 0, upper: 1, tolerance: 1}), /not validated/);
});

test('studies convert only length bounds, limit inputs per mode and refuse unreviewed inputs', () => {
  const r = studyRequest(entry, resolved, null, {mode: 'corners', points: 4, seed: 1,
    variables: [{parameter: 'gap', lower: 0.18, upper: 0.22}, {parameter: 'eps_r', lower: 3.8, upper: 4.2}]});
  assert.deepEqual(r.study, {mode: 'corners', points: 4, seed: 1, variables: [{parameter: 'gap', lower: 0.18 * 1e-3, upper: 0.22 * 1e-3}, {parameter: 'eps_r', lower: 3.8, upper: 4.2}]});
  assert.equal(studyRequest(entry, resolved, null, {mode: 'sweep', points: 5, seed: 0, variables: [{parameter: 'gap', lower: .1, upper: .3}, {parameter: '', lower: NaN, upper: NaN}]}).study.variables.length, 1);
  assert.throws(() => studyRequest(entry, resolved, null, {mode: 'sweep', points: 5, seed: 0, variables: [{parameter: 'gap', lower: .1, upper: .3}, {parameter: 'eps_r', lower: 3, upper: 4}]}), /one input/);
  assert.throws(() => studyRequest(entry, resolved, null, {mode: 'corners', points: 4, seed: 0, variables: [{parameter: 'box_width', lower: 1, upper: 2}]}), /not validated/);
  assert.throws(() => studyRequest(entry, resolved, null, {mode: 'corners', points: 4, seed: 0, variables: [{parameter: '', lower: 1, upper: 2}]}), /Choose one or two/);
  assert.throws(() => studyRequest(entry, resolved, null, {mode: 'corners', points: 4, seed: 0, variables: [{parameter: 'gap', lower: .3, upper: .1}]}), /increasing/);
});

test('display values show lengths in mm and other inputs unchanged', () => {
  assert.equal(displayValue(entry, 'left_width', 0.000123456789), '0.123456789');
  assert.equal(displayValue(entry, 'eps_r', 4.1), '4.1');
});
