// Dielectric material form logic (materials.js) and the plane-pair material file (power.js).
// No engine: the engine's canonical form and samples are checked in test_material_adapter.py.
//   node --test workbench/tests/materials.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {defaultMaterialState, materialState, materialDocument, lineMaterials, syncMaterials, materialFileName, sampleSummary,
  MATERIAL_KINDS, KIND_FIELDS} from '../ui/materials.js';
import {lineDocument} from '../ui/channel.js';
import {withMaterial, dielectricDocument, defaultPowerState} from '../ui/power.js';

const DOCS = {
  constant: {schema: 'sipi.dielectric/1', kind: 'constant', parameters: {eps_r: 4.3, tan_delta: 0.02}},
  wideband: {schema: 'sipi.dielectric/1', kind: 'wideband', parameters: {eps_ref: 4.2, tan_delta_ref: 0.017, reference_hz: 1e9, low_hz: 1e3, high_hz: 1e12}},
  debye: {schema: 'sipi.dielectric/1', kind: 'debye', parameters: {eps_inf: 3.9, strengths: [0.3, 0.1], relaxation_hz: [1e8, 1e10]}},
  table: {schema: 'sipi.dielectric/1', kind: 'table', parameters: {frequency: [1e8, 1e9, 1e10], eps_r: [4.4, 4.3, 4.2], tan_delta: [0.015, 0.018, 0.02]}},
};
const PRINCIPAL = {schema: 'sipi.dielectric/2', kind: 'principal-axes', parameters: {angle_rad: 0, axis1: DOCS.constant, axis2: DOCS.wideband}};
// Numbers that 12 significant digits do not show exactly.
const AWKWARD = {schema: 'sipi.dielectric/1', kind: 'wideband', parameters: {eps_ref: 4.123456789012345, tan_delta_ref: 0.01234567890123456,
  reference_hz: 1234567890.123456, low_hz: 1000.0000000001, high_hz: 1e12}};

test('every editable kind opens and is saved again as the same document', () => {
  for (const [kind, doc] of Object.entries(DOCS)) {
    const s = materialState(doc, defaultMaterialState('substrate', 4, 0));
    assert.equal(s.kind, kind);
    assert.deepEqual(materialDocument(s), doc, kind);
  }
});

test('an opened value the form cannot show exactly is saved with its own number', () => {
  const s = materialState(AWKWARD, defaultMaterialState('substrate'));
  assert.equal(s.eps_r, '4.12345678901');
  assert.deepEqual(materialDocument(s), AWKWARD);
  // An edit is taken as typed.
  assert.equal(materialDocument({...s, eps_r: '4.5'}).parameters.eps_ref, 4.5);
});

test('the same kinds built from typed text', () => {
  const base = defaultMaterialState('substrate', 4, 0.02);
  assert.deepEqual(materialDocument({...base, kind: 'constant'}), {schema: 'sipi.dielectric/1', kind: 'constant', parameters: {eps_r: 4, tan_delta: 0.02}});
  assert.deepEqual(materialDocument({...base, kind: 'wideband', reference_ghz: '2'}).parameters, {eps_ref: 4, tan_delta_ref: 0.02, reference_hz: 2e9, low_hz: 1e3, high_hz: 1e12});
  assert.deepEqual(materialDocument({...base, kind: 'debye', eps_inf: '3.9', strengths: '0.3, 0.1', relaxation_hz: '1e8 1e10'}), DOCS.debye);
  assert.deepEqual(materialDocument({...base, kind: 'table', table: '1e8, 4.4, 0.015\n1e9 4.3 0.018\n\n1e10; 4.2; 0.02'}), DOCS.table);
});

test('form errors are refused before the engine', () => {
  const base = defaultMaterialState('substrate', 4, 0.02);
  assert.throws(() => materialDocument({...base, kind: 'constant', eps_r: ''}), /Enter a number for εr\./);
  assert.throws(() => materialDocument({...base, kind: 'debye', strengths: '0.3, 0.1', relaxation_hz: '1e8'}), /one relaxation frequency for each/);
  assert.throws(() => materialDocument({...base, kind: 'debye', strengths: '', relaxation_hz: ''}), /the Debye strengths/);
  assert.throws(() => materialDocument({...base, kind: 'table', table: '1e9 4 0.02'}), /at least two table rows/);
  assert.throws(() => materialDocument({...base, kind: 'table', table: '1e9 4\n1e10 4 0.02'}), /at least two table rows/);
  assert.throws(() => materialDocument({...base, kind: 'kept'}), /Open a saved material file first/);
});

test('principal-axis and tensor models are kept as opened', () => {
  const s = materialState(PRINCIPAL, defaultMaterialState('substrate'));
  assert.equal(s.kind, 'kept');
  assert.deepEqual(materialDocument(s), PRINCIPAL);
  assert.deepEqual(KIND_FIELDS.kept, []);
  assert.ok(MATERIAL_KINDS.includes('kept'));
});

test('a model line keeps materials: {} unless a layer gets a material', () => {
  const states = [defaultMaterialState('substrate', 4, 0), defaultMaterialState('air', 1, 0)];
  assert.deepEqual(lineMaterials(states), {});
  const section = {schema: 'sipi.cross-section/1'};
  const options = {frequency_hz: [1e9], length_m: 0.1, reference_ohms: 50, conductivity: 5.8e7, roughness: {kind: 'smooth'}, ground_thickness: 3.5e-5};
  assert.deepEqual(lineDocument(section, options).materials, {}, 'existing callers build the same document');
  const chosen = [materialState(DOCS.debye, states[0]), states[1]];
  assert.deepEqual(lineMaterials(chosen), {substrate: DOCS.debye});
  assert.deepEqual(lineDocument(section, {...options, materials: lineMaterials(chosen)}).materials, {substrate: DOCS.debye});
});

test('layers follow the current design and keep their chosen model', () => {
  const old = [materialState(DOCS.table, defaultMaterialState('substrate', 4, 0)), defaultMaterialState('core', 3.5, 0)];
  const next = syncMaterials(old, [{name: 'substrate', eps_r: 4.4, tan_delta: 0.01}, {name: 'air', eps_r: 1, tan_delta: 0}]);
  assert.deepEqual(next.map(s => s.name), ['substrate', 'air']);
  assert.equal(next[0].kind, 'table'); assert.deepEqual(next[0].section, {eps_r: 4.4, tan_delta: 0.01});
  assert.equal(next[1].kind, 'section');
});

test('material file names and the engine value summary', () => {
  assert.equal(materialFileName('substrate'), 'substrate.sipi-dielectric.json');
  assert.equal(materialFileName('코어 1/2'), '코어_1_2.sipi-dielectric.json');
  assert.equal(materialFileName('../'), 'material.sipi-dielectric.json');
  assert.equal(sampleSummary({frequency_hz: [1e6, 1e9], eps_real: [4.352033, 4], tan_delta: [0.0183822, 0.02]}),
    'εr 4.352 → 4.000, tan δ 0.01838 → 0.02000 from 0.001000 to 1.000 GHz (engine values).');
});

test('the plane pair opens a material file and saves it again unchanged', () => {
  const s = defaultPowerState();
  for (const doc of [DOCS.constant, DOCS.wideband, AWKWARD]) assert.deepEqual(dielectricDocument(withMaterial(s, doc)), doc);
  const kept = withMaterial(s, DOCS.debye);
  assert.equal(kept.dielectric, 'kept'); assert.deepEqual(dielectricDocument(kept), DOCS.debye);
  assert.throws(() => withMaterial(s, PRINCIPAL), /needs a sipi\.dielectric\/1 material/);
  // Without an opened material the form builds exactly what it built before.
  assert.deepEqual(dielectricDocument(s), {schema: 'sipi.dielectric/1', kind: 'wideband', parameters: {eps_ref: 4.2, tan_delta_ref: 0.02, reference_hz: 1e9, low_hz: 1000, high_hz: 1e12}});
});
