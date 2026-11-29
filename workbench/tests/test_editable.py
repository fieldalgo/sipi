"""Editable forms reuse canonical engine inputs without a geometry inference."""
import json
from pathlib import Path
import sys

import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute, TEMPLATES
from sipi import CrossSection
from sipi.template_document import TemplateSectionDocument


def parameters(name):
    from engine import EXTENDED_TEMPLATES, LAYERED_SURFACE_TEMPLATES
    if name in LAYERED_SURFACE_TEMPLATES:
        data=json.loads((Path(__file__).resolve().parents[2]/'tests/sipi/reference_data/layered_microstrip/inputs.json').read_text())
        data['cases'].extend(json.loads((Path(__file__).resolve().parents[2]/'tests/sipi/reference_data/asymmetric_layered_microstrip/inputs.json').read_text())['cases'])
        data['cases'].extend(json.loads((Path(__file__).resolve().parents[2]/'tests/sipi/reference_data/layered_grounded_coplanar/inputs.json').read_text())['cases'])
        return next(row['resolved_parameters'] for row in data['cases'] if row['template']==name)
    if name in EXTENDED_TEMPLATES:
        data=json.loads((Path(__file__).resolve().parents[2]/'tests/sipi/reference_data/template_section/reference.json').read_text())
        data['cases'].extend(json.loads((Path(__file__).resolve().parents[2]/'tests/sipi/reference_data/layered_grounded_coplanar/inputs.json').read_text())['cases'])
        return next(row['resolved_parameters'] for row in data['cases'] if row['template']==name)
    if name in ('asymmetric_coupled_microstrip', 'asymmetric_coupled_stripline'):
        from asymmetric_pair_cases import parameters as unequal_parameters
        return unequal_parameters(name)
    p = dict(width=.5e-3, thickness=.035e-3, eps_r=4.1, tan_delta=.01,
             box_width=.03, top_width=None)
    p['plane_spacing' if name in ('stripline', 'coupled_stripline', 'offset_stripline') else 'substrate_height'] = 1e-3
    if name not in ('stripline', 'coupled_stripline', 'offset_stripline'): p['air_height'] = .0067
    if name in ('coated_unbacked_coplanar', 'coupled_coated_unbacked_coplanar', 'coupled_unbacked_coplanar', 'unbacked_coplanar', 'coupled_microstrip', 'coupled_stripline', 'grounded_coplanar', 'coupled_grounded_coplanar', 'coupled_coated_microstrip', 'coated_grounded_coplanar', 'coupled_coated_grounded_coplanar'): p['gap'] = .2e-3
    if name in ('coupled_stripline', 'offset_stripline'): p['trace_height'] = .0003
    if name in ('coated_unbacked_coplanar', 'coupled_coated_unbacked_coplanar', 'coupled_unbacked_coplanar', 'unbacked_coplanar', 'grounded_coplanar', 'coupled_grounded_coplanar', 'coated_grounded_coplanar', 'coupled_coated_grounded_coplanar'): p.update(ground_width=.003)
    if name in ('coupled_coated_unbacked_coplanar', 'coupled_unbacked_coplanar', 'coupled_grounded_coplanar', 'coupled_coated_grounded_coplanar'): p['ground_gap'] = .0002500000000123456
    if name in ('coated_unbacked_coplanar', 'coupled_coated_unbacked_coplanar', 'coated_microstrip', 'coupled_coated_microstrip', 'coated_grounded_coplanar', 'coupled_coated_grounded_coplanar'): p.update(coating_height=.2e-3, coating_eps_r=3, coating_tan_delta=.02, top_width=.4e-3)
    if name in ('unbacked_coplanar', 'coupled_unbacked_coplanar', 'coated_unbacked_coplanar', 'coupled_coated_unbacked_coplanar'): p['lower_air_height'] = .006700000000123456
    if name in ('conformal_coated_microstrip', 'coupled_conformal_coated_microstrip'):
        p.update(coating_thickness=.000020000000000123456, coating_eps_r=3.5, coating_tan_delta=.02, top_width=.4e-3)
        if name.startswith('coupled_'): p['gap'] = .3e-3
    if name in ('conformal_coated_grounded_coplanar', 'coupled_conformal_coated_grounded_coplanar'):
        p.update(gap=.3e-3 if name.startswith('coupled_') else .2e-3, ground_width=.003,
                 coating_thickness=.000020000000000123456, coating_eps_r=3.5, coating_tan_delta=.02, top_width=.4e-3)
        if name.startswith('coupled_'): p['ground_gap'] = .0002500000000123456
    if name in ('conformal_coated_unbacked_coplanar', 'coupled_conformal_coated_unbacked_coplanar'):
        p.update(gap=.3e-3 if name.startswith('coupled_') else .2e-3, ground_width=.003,
                 lower_air_height=.006700000000123456, coating_thickness=.000020000000000123456,
                 coating_eps_r=3.5, coating_tan_delta=.02, top_width=.4e-3)
        if name.startswith('coupled_'): p['ground_gap'] = .0002500000000123456
    if name in ('coplanar_stripline', 'coupled_coplanar_stripline'):
        p.pop('substrate_height', None); p.pop('air_height', None)
        p.update(plane_spacing=.001, trace_height=.0003000000000123456,
                 gap=.0002, ground_width=.003)
        if name.startswith('coupled_'): p['ground_gap'] = .0002500000000123456
    if name == 'broadside_stripline':
        p.pop('substrate_height', None); p.pop('air_height', None); p.pop('top_width', None)
        p.update(plane_spacing=.001, gap=.0002, offset=-.0001000000000123456)
    if name in ('layered_stripline', 'coupled_layered_stripline'):
        p.pop('substrate_height', None); p.pop('air_height', None)
        p.pop('eps_r'); p.pop('tan_delta')
        p.update(lower_height=.0004000000000123456, upper_height=.0006000000000123456,
                 lower_eps_r=3.8, upper_eps_r=4.5, lower_tan_delta=.01, upper_tan_delta=.02)
        if name.startswith('coupled_'): p['gap'] = .0002
    if name in ('layered_coplanar_stripline', 'coupled_layered_coplanar_stripline'):
        p.pop('substrate_height', None); p.pop('air_height', None)
        p.pop('eps_r'); p.pop('tan_delta')
        p.update(lower_height=.0004000000000123456, upper_height=.0006000000000123456,
                 lower_eps_r=3.8, upper_eps_r=4.5, lower_tan_delta=.01, upper_tan_delta=.02,
                 gap=.0002, ground_width=.001)
        if name.startswith('coupled_'): p['ground_gap'] = .0002
    return p


@pytest.mark.parametrize('name', TEMPLATES)
def test_editable_roundtrip_preserves_direct_geometry_and_hidden_arguments(name, monkeypatch):
    def no_mesh(*a, **k): raise AssertionError('Saving/opening must not solve fields')
    monkeypatch.setattr(CrossSection, 'mesh', no_mesh)
    p = parameters(name)
    mesh = dict(edge_size=1e-5, far_size=.001, grade=.2, min_angle=28)
    direct = TemplateSectionDocument(name, p, mesh=mesh, schema='sipi.template-section/1')
    saved = execute(dict(action='template-document', template=name, parameters=p, mesh=mesh))
    opened = execute(dict(action='template-open', text=saved['document_text']))
    assert opened == saved
    assert saved['document_text'] == direct.dumps()
    assert saved['document'] == direct.cross_section.to_dict()
    assert saved['parameters'] == direct.parameters
    assert execute(dict(action='document', template=name, parameters=opened['parameters'], mesh=opened['document']['mesh']))['document'] == saved['document']


@pytest.mark.parametrize('bad', [None, 1, True, '{}', '{"schema":1,"schema":2}', '{"a":NaN}', ' '*204801],
                         ids=['null', 'number', 'boolean', 'empty-object', 'duplicate-key', 'nonfinite', 'oversized'])
def test_open_rejects_bad_or_oversized_text(bad):
    with pytest.raises((ValueError, TypeError)):
        execute(dict(action='template-open', text=bad))


def test_open_rejects_mismatch_and_unknown_options():
    doc = TemplateSectionDocument('stripline', parameters('stripline'), schema='sipi.template-section/1').to_dict()
    doc['parameters']['width'] *= 2
    with pytest.raises(ValueError, match='do not match'):
        execute(dict(action='template-open', text=json.dumps(doc)))
    for request in [dict(action='template-open', text='{}', path='a'), dict(action='template-document'),
                    dict(action='template-document', template='stripline', parameters=parameters('stripline'), ignored=True)]:
        with pytest.raises(ValueError): execute(request)


@pytest.mark.parametrize('name', ['coupled_microstrip', 'coupled_stripline', 'microstrip'])
def test_version_two_editable_roundtrip_keeps_its_schema(name):
    p = parameters(name)
    direct = TemplateSectionDocument(name, p, schema='sipi.template-section/2')
    saved = execute(dict(action='template-document', template=name, parameters=p, schema='sipi.template-section/2'))
    assert saved['schema'] == 'sipi.template-section/2'
    assert saved['document_text'] == direct.dumps()
    opened = execute(dict(action='template-open', text=saved['document_text']))
    assert opened == saved
    # Version 2 writes its resolved boxes, so the v1-pinned form rebuilds the same section.
    assert execute(dict(action='document', template=name, parameters=opened['parameters'],
                        mesh=opened['document']['mesh']))['document'] == saved['document']
    # Without a schema the adapter keeps writing version 1.
    assert execute(dict(action='template-document', template=name, parameters=p))['schema'] == 'sipi.template-section/1'


def test_editable_schema_must_be_a_template_section_version():
    for schema in ('sipi.template-section/3', 'sipi.cross-section/1', None, 2):
        with pytest.raises(ValueError, match='template-section/1 or /2'):
            execute(dict(action='template-document', template='stripline', parameters=parameters('stripline'), schema=schema))


def test_no_form_for_valid_disabled_template(monkeypatch):
    # Keep the capability gate test even when every registered template has a form.
    monkeypatch.delitem(TEMPLATES, 'layered_broadside_stripline')
    doc = TemplateSectionDocument('layered_broadside_stripline', dict(width=.0005, thickness=.000035, gap=.0002, lower_height=.0004, upper_height=.0006, lower_eps_r=4, gap_eps_r=3, upper_eps_r=4), schema='sipi.template-section/1')
    with pytest.raises(ValueError, match='no editable form'):
        execute(dict(action='template-open', text=doc.dumps()))


def test_reopened_analysis_exact_and_edited_parameters_change_geometry():
    p = dict(width=.0005, plane_spacing=.001, eps_r=4)
    saved = execute(dict(action='template-document', template='stripline', parameters=p,
                         mesh=dict(edge_size=8e-6, far_size=.00025, grade=.3)))
    opened = execute(dict(action='template-open', text=saved['document_text']))
    common = dict(template=opened['template'], parameters=opened['parameters'], mesh=opened['document']['mesh'])
    result = execute(dict(action='analyze', **common))
    direct = execute(dict(action='analyze', document=opened['document']))
    assert result['line'] == direct['line'] and result['document'] == direct['document']
    common['parameters']['width'] = .0006
    edited = execute(dict(action='template-document', **common))
    assert edited['document']['traces'][0]['width'] == .0006
    assert edited['document']['mesh'] == opened['document']['mesh']
    assert json.loads(saved['document_text'])['parameters']['width'] == .0005
