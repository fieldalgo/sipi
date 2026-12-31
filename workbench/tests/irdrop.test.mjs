// DC voltage drop helpers (ui/irdrop.js): the sipi.ir-drop/1 document of the form in SI
// units, contact text, exact reopening, the drop map's colours and the Korean messages.
//   node --test workbench/tests/irdrop.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';

import {IR_DROP_SCHEMA, defaultIrDropState, contactShape, contactText, irDropDocument, stateFromIrDropDocument, rampColor, triangleDrops} from '../ui/irdrop.js';
import {translate} from '../ui/i18n.js';

const close = (a, b) => assert.ok(Math.abs(a - b) <= 1e-15 * Math.max(1, Math.abs(b)), `${a} vs ${b}`);

test('a new document is the guide’s plane in SI units with the drop map', () => {
  const doc = irDropDocument(defaultIrDropState());
  assert.equal(doc.schema, IR_DROP_SCHEMA);
  assert.deepEqual(Object.keys(doc).sort(), ['mesh', 'output', 'plane', 'schema', 'terminals']);
  assert.deepEqual(doc.plane.outline, {polygon: [[0, 0], [0.06, 0], [0.06, 0.04], [0, 0.04]]});
  assert.deepEqual(doc.plane.holes, [{polygon: [[0.025, 0.01], [0.032, 0.01], [0.032, 0.032], [0.025, 0.032]]}]);
  close(doc.plane.thickness_m, 35e-6); assert.equal(doc.plane.conductivity_s_per_m, 5.8e7);
  assert.deepEqual(doc.terminals.map(t => [t.name, t.role, t.voltage_v ?? t.current_a]), [['vrm', 'source', 1], ['cpu', 'sink', 10], ['mem', 'sink', 3]]);
  assert.deepEqual(doc.terminals[1].contact, {circle: {center: [0.048, 0.026], radius_m: 0.003, segments: 32}});
  assert.deepEqual(doc.mesh, {edge_size_m: null, far_size_m: null, grade: 0.2, min_angle_deg: 28});
  assert.deepEqual(doc.output, {field: true});
});

test('contacts: pads, an outline edge and the whole outline', () => {
  assert.deepEqual(contactShape('outline', 'v'), {outline: true});
  assert.deepEqual(contactShape('edge 0 0 0 5', 'v'), {edge: [[0, 0], [0, 0.005]]});
  assert.deepEqual(contactShape('rect 1 2 3 4', 'v'), {polygon: [[0.001, 0.002], [0.003, 0.002], [0.003, 0.004], [0.001, 0.004]]});
  assert.throws(() => contactShape('edge 0 0 1', 'vrm'), /Write the contact of vrm as “edge x0 y0 x1 y1”\./);
  assert.throws(() => contactShape('circle 1 x 2', 'vrm'), /Enter a number for contact of vrm \(value 2\)\./);
  for (const text of ['outline', 'edge 0 0 0 5', 'circle 6 6 2 32', 'polygon 1 2 3 2 3 4'])
    assert.equal(contactText(contactShape(text, 'v')), text);
});

test('an opened document is written back exactly, and edits are kept', () => {
  // Numbers another program wrote with more digits than the form shows.
  const source = irDropDocument(defaultIrDropState());
  source.plane.thickness_m = 3.4999999999999997e-05; source.terminals[0].voltage_v = 1.0000000000000002;
  source.terminals.push({name: 'edge', role: 'sink', contact: {edge: [[0, 0], [0.06, 0]]}, current_a: 0.1});
  source.mesh.edge_size_m = 1.0000000000000001e-4; source.output.field = false;
  const state = stateFromIrDropDocument(source);
  assert.deepEqual(irDropDocument(state), source);
  state.terminals[1].value = '12'; state.thickness_um = '70';
  const edited = irDropDocument(state);
  assert.equal(edited.terminals[1].current_a, 12); close(edited.plane.thickness_m, 70e-6);
  assert.throws(() => irDropDocument({...state, grade: ''}), /Enter a number for the mesh grade\./);
});

test('the drop map colours the drop from the highest voltage', () => {
  assert.equal(rampColor(0), '#fff7bc'); assert.equal(rampColor(1), '#8c2d04'); assert.equal(rampColor(2), '#8c2d04'); assert.equal(rampColor(NaN), '#fff7bc');
  const field = {nodes: [[0, 0], [1, 0], [0, 1], [1, 1]], triangles: [[0, 1, 2], [1, 3, 2]], potential_v: [1, 0.997, 0.997, 0.994], current_density_a_per_m2: [1, 1]};
  const {top, drops, largest} = triangleDrops(field);
  const near = (a, b) => assert.ok(Math.abs(a - b) <= 1e-12, `${a} vs ${b}`);
  assert.equal(top, 1); near(drops[0], 2); near(drops[1], 4); near(largest, 4);
});

test('messages read in Korean with their numbers and names', () => {
  for (const [en, ko] of [
    ['Enter a number for the voltage of vrm.', 'vrm의 전압에 숫자를 입력하세요.'],
    ['Enter a number for the current of cpu.', 'cpu의 전류에 숫자를 입력하세요.'],
    ['Enter a number for contact of vrm (value 2).', 'vrm의 접점(값 2)에 숫자를 입력하세요.'],
    ['Write the contact of vrm as “edge x0 y0 x1 y1”.', 'vrm의 접점을(를) “edge x0 y0 x1 y1”로 쓰세요.'],
    ['Largest drop 13.20 mV at cpu · copper loss 0.1686 W · largest current density 46.38 A/mm² · 3293 mesh nodes',
      '최대 전압 강하 13.20 mV(cpu) · 구리 손실 0.1686 W · 최대 전류 밀도 46.38 A/mm² · 메시 절점 3293개'],
    ['Remove terminal 3', '단자 3 삭제'], ['DC voltage drop (IR drop)', 'DC 전압 강하(IR drop)']])
    assert.equal(translate(en), ko);
});

test('other layers, vias or a return make a sipi.ir-drop/2 document', async () => {
  const {IR_DROP_STACK_SCHEMA, isStack, newLayer, newVia} = await import('../ui/irdrop.js');
  const s = defaultIrDropState();
  assert.equal(isStack(s), false);
  s.terminals[1].ret = 'gnd';
  assert.equal(isStack(s), true);
  s.layers.push({...newLayer(0), name: 'gnd', z_mm: '0.4'}, {...newLayer(1), name: 'inner', z_mm: '0.2', outline: 'rect 0 0 60 40', holes: 'circle 10 10 1 16; rect 1 1 2 2'});
  s.terminals[1].layer = 'inner';
  s.vias.push({...newVia(0, ['top', 'inner']), contact: 'circle 40 20 0.15 32'}, {...newVia(1, ['top', 'inner']), r_mohm: '0.2'});
  const doc = irDropDocument(s);
  assert.equal(doc.schema, IR_DROP_STACK_SCHEMA);
  assert.deepEqual(doc.layers.map(l => [l.name, l.z_m]), [['top', 0], ['gnd', 0.0004], ['inner', 0.0002]]);
  assert.deepEqual(doc.layers[1].outline, doc.layers[0].outline, 'an empty outline is the first layer’s');
  assert.equal(doc.layers[2].holes.length, 2);
  assert.deepEqual(doc.sources.map(t => [t.name, t.layer]), [['vrm', 'top']]);
  assert.deepEqual(doc.loads.map(t => [t.name, t.supply.layer, t.return?.layer ?? null]), [['cpu', 'inner', 'gnd'], ['mem', 'top', null]]);
  assert.deepEqual(doc.loads[0].return.contact, doc.loads[0].supply.contact);
  assert.deepEqual(doc.vias[0].barrel, {drill_m: 0.0003, plating_m: 0.000025, conductivity_s_per_m: 5.8e7});
  assert.equal(doc.vias[0].resistances_ohms, null);
  assert.deepEqual([doc.vias[1].barrel, doc.vias[1].resistances_ohms], [null, [0.0002]]);
  // Reopened, it writes the same document back.
  assert.deepEqual(irDropDocument(stateFromIrDropDocument(doc)), doc);
  assert.throws(() => irDropDocument({...s, vias: [{...s.vias[0], drill_mm: ''}]}), /Enter a number for the drill of via v1\./);
  assert.equal(translate('Enter a number for the drill of via v1.'), '비아 v1의 드릴에 숫자를 입력하세요.');
  assert.equal(translate('Largest drop 21.86 mV at cpu · copper and barrel loss 0.2541 W · 3 layers, 4 via segments'),
    '최대 전압 강하 21.86 mV(cpu) · 구리·배럴 손실 0.2541 W · 층 3개, 비아 토막 4개');
});
