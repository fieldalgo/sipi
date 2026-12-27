// Decap selection helpers (ui/decap.js): the sipi.decap-selection/1 document of the form in
// SI units, the target table, exact reopening, the summary line and the Korean messages.
//   node --test workbench/tests/decap.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';

import {scaled, DECAP_SCHEMA, defaultDecapState, decapDocument, stateFromDecapDocument, parseTargetTable, targetTableText, summaryText, chosen} from '../ui/decap.js';
import {translate} from '../ui/i18n.js';

test('a new document is the guide’s example in SI units', () => {
  const doc = decapDocument(defaultDecapState());
  assert.equal(doc.schema, DECAP_SCHEMA);
  assert.deepEqual(Object.keys(doc).sort(), ['fixed', 'frequency', 'parts', 'plane_capacitance_f', 'schema', 'search', 'target', 'vrm']);
  assert.deepEqual(doc.frequency, {start_hz: 1e4, stop_hz: 2e7, points: 121});
  assert.deepEqual(doc.target, {impedance_ohms: 0.025});
  assert.deepEqual(doc.vrm, {resistance_ohms: 1e-3, inductance_h: 20e-9});
  assert.equal(doc.plane_capacitance_f, 5e-9); assert.deepEqual(doc.fixed, []); assert.deepEqual(doc.search, {max_parts: 12});
  // The decimal exponent shift gives the same doubles as the guide's literals.
  assert.deepEqual(doc.parts[0], {name: '100u', capacitance_f: 100e-6, esr_ohms: 5e-3, esl_h: 1.5e-9, mounting_inductance_h: 0.5e-9, max_count: 4, cost: 0.3});
  assert.deepEqual(doc.parts.map(p => [p.name, p.capacitance_f, p.max_count]), [['100u', 100e-6, 4], ['10u', 10e-6, 8], ['1u', 1e-6, 8], ['100n', 0.1e-6, 8]]);
});

test('unit conversion keeps the decimal value', () => {
  assert.equal(scaled(0.1, -6), 1e-7); assert.equal(scaled(4.7, -9), 4.7e-9); assert.equal(scaled(1e-7, 6), 0.1);
  assert.equal(scaled(1.5e21, -9), 1.5e12); assert.equal(scaled(0, -3), 0);
  assert.notEqual(0.1 / 1e6, 1e-7, 'the division this avoids');
});

test('no regulator, no cost, a target table and board capacitors', () => {
  const s = defaultDecapState();
  Object.assign(s, {vrm_r_mohm: '', vrm_l_nh: '', plane_nf: '', target_kind: 'table', table: '1e4, 30\n1e6; 10\n2e7 50'});
  s.parts.forEach(p => { p.cost = ''; });
  s.fixed.push({name: 'bulk', c_uf: '470', esr_mohm: '10', esl_nh: '2', mount_nh: '1', count: '2'});
  const doc = decapDocument(s);
  assert.equal(doc.vrm, null); assert.equal(doc.plane_capacitance_f, 0);
  assert.deepEqual(doc.target, {table: [{frequency_hz: 1e4, impedance_ohms: 0.03}, {frequency_hz: 1e6, impedance_ohms: 0.01}, {frequency_hz: 2e7, impedance_ohms: 0.05}]});
  assert.ok(doc.parts.every(p => p.cost === null));
  assert.deepEqual(doc.fixed, [{name: 'bulk', capacitance_f: 470e-6, esr_ohms: 0.01, esl_h: 2e-9, mounting_inductance_h: 1e-9, count: 2}]);
  assert.equal(targetTableText(doc.target.table), '10000, 30\n1000000, 10\n20000000, 50');
  assert.throws(() => parseTargetTable('1e4 30 40'), /Write target table line 1 as “frequency_Hz, impedance_mΩ”\./);
  assert.throws(() => decapDocument({...s, points: '12.5'}), /Enter a whole number for the point count\./);
  assert.throws(() => decapDocument({...s, parts: [{...s.parts[0], esr_mohm: 'x'}]}), /Enter a number for the ESR of part 100u\./);
});

test('an opened document is written back exactly, and edits are kept', () => {
  const source = decapDocument(defaultDecapState());
  source.parts[3].capacitance_f = 1.0000000000000001e-7; source.vrm.inductance_h = 2.0000000000000003e-8;
  source.target = {table: [{frequency_hz: 1e4, impedance_ohms: 0.030000000000000002}, {frequency_hz: 2e7, impedance_ohms: 0.05}]};
  source.fixed = [{name: 'bulk', capacitance_f: 4.7e-4, esr_ohms: 0.01, esl_h: 2e-9, mounting_inductance_h: 1e-9, count: 2}];
  const state = stateFromDecapDocument(source);
  assert.deepEqual(decapDocument(state), source);
  state.parts[0].count = '2'; state.max_parts = '6';
  const edited = decapDocument(state);
  assert.equal(edited.parts[0].max_count, 2); assert.equal(edited.search.max_parts, 6);
});

test('the summary line of a selection and of none', () => {
  const selected = {status: 'selected', combinations: 1385, closest: null,
    selection: {counts: [{name: '100u', count: 3}], parts: 7, cost: 1.07, margin: 0.9968, frequency_at_margin_hz: 63095.7, impedance_ohms: []}};
  assert.equal(summaryText(selected), 'Target met with 7 parts · cost 1.07 · margin 0.997 at 63.1 kHz · 1385 combinations');
  assert.equal(chosen(selected), selected.selection);
  const none = {status: 'none', combinations: 4, selection: null,
    closest: {counts: [], parts: 0, cost: null, margin: null, frequency_at_margin_hz: 1e5, impedance_ohms: [null]}};
  assert.equal(summaryText(none), 'No combination meets the target. Closest: 0 parts · margin infinite · 4 combinations');
});

test('messages read in Korean with their numbers and names', () => {
  for (const [en, ko] of [
    ['Target met with 7 parts · cost 1.07 · margin 0.997 at 63.1 kHz · 1385 combinations', '부품 7개로 목표 충족 · 비용 1.07 · 63.1 kHz에서 여유 0.997 · 조합 1385개'],
    ['No combination meets the target. Closest: 0 parts · margin infinite · 4 combinations', '목표를 만족하는 조합이 없습니다. 가장 가까운 조합: 부품 0개 · 여유 무한대 · 조합 4개'],
    ['Enter a number for the ESR of part 100u.', '부품 100u의 ESR에 숫자를 입력하세요.'],
    ['Enter a whole number for the most of part 10u.', '부품 10u의 최대 개수에 정수를 입력하세요.'],
    ['Enter a number for the regulator inductance.', '레귤레이터 인덕턴스에 숫자를 입력하세요.'],
    ['Write target table line 2 as “frequency_Hz, impedance_mΩ”.', '목표 표 2번째 줄을 “주파수_Hz, 임피던스_mΩ”로 쓰세요.'],
    ['ESR · mΩ of part 2', '부품 2의 ESR · mΩ'], ['Remove board capacitor 1', '보드 커패시터 1 삭제'],
    ['Decoupling capacitor selection', '디커플링 커패시터 선택']])
    assert.equal(translate(en), ko);
});
