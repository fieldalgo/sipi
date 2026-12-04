import test from 'node:test';
import assert from 'node:assert/strict';
import {dimensionDrawing} from '../ui/dimension-drawing.js';
import {describeSection, sectionIllustration} from '../ui/section-library.js';
import {humanize, family, groupTemplates, starter, newState, catalogRequest, stateFromReply, quantityLabel, meshLimitSummary} from '../ui/catalog.js';

const entry = {template: 'coupled_microstrip', quantity: 'z_diff', summary: 'Two equal traces.', parameters: [
  {name: 'width', kind: 'length', required: true, default: null, nullable: false},
  {name: 'eps_r', kind: 'relative_permittivity', required: true, default: null, nullable: false},
  {name: 'tan_delta', kind: 'loss_tangent', required: false, default: 0, nullable: false},
  {name: 'thickness', kind: 'length', required: false, default: 0, nullable: false},
  {name: 'box_width', kind: 'length', required: false, default: null, nullable: true},
  {name: 'offset', kind: 'signed_length', required: false, default: 0, nullable: false}]};

test('names and families group every template once', () => {
  assert.equal(humanize('coating_eps_r'), 'Coating εr');
  assert.equal(humanize('lower_tan_delta'), 'Lower tan δ');
  assert.equal(humanize('eps_r'), 'εr'); assert.equal(humanize('tan_delta'), 'tan δ');
  assert.equal(family('asymmetric_coupled_layered_microstrip'), 'Unequal pairs · microstrip');
  assert.equal(family('coupled_unbacked_coplanar'), 'Pairs · unbacked coplanar');
  assert.equal(family('split_gap_broadside_stripline'), 'Pairs · broadside');
  assert.equal(family('offset_stripline'), 'Single lines · between two planes');
  assert.equal(family('layered_grounded_coplanar'), 'Single lines · grounded coplanar');
  const names = ['microstrip', 'coupled_microstrip', 'asymmetric_coupled_stripline', 'grounded_coplanar'];
  const groups = groupTemplates({templates: names.map(template => ({template}))});
  assert.deepEqual(groups.flatMap(([, list]) => list.map(e => e.template)).sort(), [...names].sort());
});

test('starting values: automatic for nullable, defaults in mm, examples otherwise', () => {
  const s = newState(entry);
  assert.deepEqual(s.values, {width: '0.3', eps_r: '4', tan_delta: '0', thickness: '0', box_width: null, offset: '0'});
  assert.equal(s.schema, 'sipi.template-section/2'); assert.equal(s.kind, 'catalog');
  assert.equal(starter({name: 'coating_eps_r', kind: 'relative_permittivity', nullable: false, default: null}), '3.5');
  assert.equal(starter({name: 'unknown_length', kind: 'length', nullable: false, default: null}), '0.1');
});

test('requests convert mm to metres, keep automatic values and refuse missing ones', () => {
  const s = {...newState(entry), values: {width: '0.25', eps_r: '3.9', tan_delta: '', thickness: '0.035', box_width: null, offset: '-0.1'}};
  assert.deepEqual(catalogRequest(s, entry, 'catalog-analyze'), {action: 'catalog-analyze', template: 'coupled_microstrip',
    parameters: {width: 0.25 * 1e-3, eps_r: 3.9, thickness: 0.035 * 1e-3, box_width: null, offset: -0.1 * 1e-3}, schema: 'sipi.template-section/2'});
  assert.throws(() => catalogRequest({...s, values: {...s.values, width: ''}}, entry, 'catalog-analyze'), /Enter width/);
  assert.throws(() => catalogRequest({...s, values: {...s.values, eps_r: 'x'}}, entry, 'catalog-analyze'), /must be a number/);
  assert.throws(() => catalogRequest({...s, values: {...s.values, width: null}}, entry, 'catalog-analyze'), /needs a value/);
  assert.deepEqual(catalogRequest({...s, mesh: {edge_size: 1e-6}}, entry, 'catalog-document').mesh, {edge_size: 1e-6});
});

test('opened replies become states with exact values shown in mm and their version', () => {
  const reply = {template: 'coupled_microstrip', schema: 'sipi.template-section/1', document: {mesh: {edge_size: 2e-6}},
    parameters: {width: 0.000123456789, eps_r: 4.1, tan_delta: 0, thickness: 3.5e-5, box_width: 0.016, offset: 0}};
  const s = stateFromReply(reply, entry, 'a.json');
  assert.deepEqual(s.values, {width: '0.123456789', eps_r: '4.1', tan_delta: '0', thickness: '0.035', box_width: '16', offset: '0'});
  assert.equal(s.schema, 'sipi.template-section/1'); assert.deepEqual(s.mesh, {edge_size: 2e-6});
  // Unedited values are sent back as the exact saved SI numbers; edited ones come from the field.
  const back = catalogRequest(s, entry, 'catalog-document');
  assert.deepEqual(back.parameters, reply.parameters);
  const edited = catalogRequest({...s, values: {...s.values, width: '0.2'}, changed: ['width']}, entry, 'catalog-document');
  assert.equal(edited.parameters.width, 0.2 * 1e-3); assert.equal(edited.parameters.box_width, 0.016);
  assert.equal(back.schema, 'sipi.template-section/1');
  assert.equal(quantityLabel('z_diff_forward'), 'Forward differential impedance (Ic = 0)');
});

test('section drawings distinguish signal arrangement, reference planes, and coatings', () => {
  function shapes(id, role) {
    return sectionIllustration(describeSection(id)).split('class="xs-' + role + '"').length - 1;
  }
  assert.equal(describeSection('coupled_layered_coplanar_stripline').family, 'coplanar_stripline');
  assert.equal(describeSection('split_gap_broadside_stripline').arrangement, 'Independent widths');
  assert.equal(shapes('coupled_dual_stripline', 'trace'), 2);
  assert.equal(shapes('dual_stripline', 'trace'), 1);
  assert.equal(shapes('unbacked_coplanar', 'ground'), 2);
  assert.equal(shapes('grounded_coplanar', 'ground'), 3);
  assert.equal(shapes('one_sided_grounded_coplanar', 'ground'), 2);
  assert.equal(shapes('cutout_reference_microstrip', 'ground'), 3);
  assert.equal(shapes('coated_microstrip', 'mask'), 1);
  assert.equal(shapes('coupled_conformal_coated_microstrip', 'mask'), 3);
  assert.equal(shapes('split_gap_broadside_stripline', 'trace'), 2);
  assert.equal(sectionIllustration(describeSection('future_topology')), '');
});

test('point-limit feedback keeps stage-specific width verification separate from calculation failures', () => {
  const detail = 'more than 300000 points; check sizes / min_angle. SIPI: far_size 0.0004167 m';
  const search = meshLimitSummary('mesh point limit during refinement: ' + detail, true);
  assert.equal(search, 'The mesh exceeded 300,000 points. No width was verified for this target.');
  assert.equal(meshLimitSummary(detail), 'The mesh exceeded 300,000 points. No impedance result is available.');
  assert.equal(meshLimitSummary('target is not bracketed by the endpoint impedances', true), null);
});

test('dimensions use copper edges, layer interfaces and the correct gap orientation', () => {
  function guides(id, names) {
    return dimensionDrawing(describeSection(id), names.split(' ').map(name => ({name}))).guides;
  }
  const plane = guides('coupled_layered_grounded_coplanar', 'width gap ground_gap ground_width lower_height upper_height lower_eps_r upper_tan_delta');
  assert.equal(plane.get('ground_gap').mark.a, plane.get('ground_width').mark.b);
  assert.equal(plane.get('ground_gap').mark.b, plane.get('width').mark.a);
  assert.equal(plane.get('gap').mark.a, plane.get('width').mark.b);
  assert.equal(plane.get('upper_height').mark.b, plane.get('lower_height').mark.a);
  assert.equal(plane.get('lower_eps_r').mark.layer, 'lower');
  assert.equal(plane.get('upper_tan_delta').mark.layer, 'upper');
  const stacked = guides('split_gap_broadside_stripline', 'lower_width upper_width upper_thickness gap gap_lower_height upper_eps_r lower_height');
  assert.equal(stacked.get('gap').mark.axis, 'v');
  assert.equal(stacked.get('gap').mark.a, stacked.get('upper_thickness').mark.b);
  assert.equal(stacked.get('gap').mark.b, stacked.get('gap_lower_height').mark.b);
  const single = guides('one_sided_grounded_coplanar', 'gap width ground_width');
  assert.equal(single.get('gap').symbol, 'G');
  assert.equal(single.get('gap').mark.a, single.get('width').mark.b);
  assert.equal(single.get('gap').mark.b, single.get('ground_width').mark.a);
});
