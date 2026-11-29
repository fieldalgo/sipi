# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.impedance-study/5 rebuilds every section with the v2 default boxes."""
import json

import pytest

from sipi import CrossSection, CrossSectionDocument, templates
from sipi.dielectric import ConstantDielectric
from sipi.execution import normalize_saved, saved_schemas
from sipi.study import ImpedanceStudyDocument, _analyze_study

MESH = dict(edge_size=20e-6, far_size=.4e-3, grade=.3)
MICRO = dict(width=.4e-3, substrate_height=.5e-3, eps_r=4.)
UNBACKED = dict(width=.4e-3, gap=.2e-3, ground_width=.5e-3, substrate_height=.5e-3, eps_r=4.)
STRIP = dict(width=.3e-3, plane_spacing=1e-3, eps_r=4.)
WIDTH = dict(kind='sweep', count=3, variables=[dict(name='width', lower=.3e-3, upper=.5e-3)])
SUBSTRATE = {'substrate': ConstantDielectric(4., .02)}


def study(template='microstrip', parameters=MICRO, **options):
    args = dict(quantity='z0', mesh=MESH, sampling=WIDTH, box_rule='v2')
    args.update(options)
    return ImpedanceStudyDocument(template, parameters, **args)


def direct(template, parameters, rule):
    with templates.box_rule(rule):
        return CrossSectionDocument(getattr(templates, template)(**parameters)).dumps()


class _Stop(Exception):
    pass


def row_sections(doc):
    built = []
    def capture(section, mesh):
        built.append((CrossSectionDocument(section).dumps(), mesh))
        raise _Stop
    _analyze_study(doc, document_factory=capture)
    return built


@pytest.mark.parametrize('template,parameters', [('microstrip', MICRO), ('unbacked_coplanar', UNBACKED)])
def test_rows_use_the_v2_box_of_their_own_dimensions(template, parameters, monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('normalization meshed'))
    doc = study(template, parameters)
    data = doc.to_dict()
    assert data['schema'] == 'sipi.impedance-study/5' and data['box_rule'] == 'v2'
    # Automatic boxes stay automatic: each sample gets the box of its own width.
    assert data['parameters']['box_width'] is None and data['parameters']['air_height'] is None
    monkeypatch.undo()
    rows = row_sections(doc)
    assert len(rows) == 3
    for values, (section, mesh) in zip(doc.sample_parameters(), rows):
        assert section == direct(template, values, 'v2') != direct(template, values, 'v1')
        assert mesh == data['mesh']


def test_nominal_mesh_is_resolved_on_the_v2_section():
    doc = study(mesh={})
    with templates.box_rule('v2'):
        expected = templates.microstrip(**MICRO).mesh_settings()
    with templates.box_rule('v1'):
        legacy = templates.microstrip(**MICRO).mesh_settings()
    assert doc.to_dict()['mesh'] == expected
    assert expected['far_size'] == 4*legacy['far_size']
    assert ImpedanceStudyDocument('microstrip', MICRO, quantity='z0', sampling=WIDTH).to_dict()['mesh'] == legacy


def test_stripline_geometry_is_the_same_under_both_rules():
    doc = study('stripline', STRIP)
    v1 = ImpedanceStudyDocument('stripline', STRIP, quantity='z0', mesh=MESH, sampling=WIDTH)
    assert [s for s, _ in row_sections(doc)] == [s for s, _ in row_sections(v1)]
    drop = ('schema', 'box_rule', 'fixed_plane_spacing_m')
    assert ({k: v for k, v in doc.to_dict().items() if k not in drop}
            == {k: v for k, v in v1.to_dict().items() if k not in drop})


def test_default_and_explicit_v1_keep_versions_one_to_four():
    for options in ({}, dict(fixed_plane_spacing_m=None), dict(frequency=1e9, materials=SUBSTRATE)):
        default = ImpedanceStudyDocument('microstrip', MICRO, quantity='z0', mesh=MESH, sampling=WIDTH, **options)
        explicit = ImpedanceStudyDocument('microstrip', MICRO, quantity='z0', mesh=MESH, sampling=WIDTH,
                                          box_rule='v1', **options)
        assert default.dumps() == explicit.dumps()
        assert 'box_rule' not in default.to_dict()
    with pytest.raises(ValueError, match='box_rule'):
        study(box_rule='v3')


@pytest.mark.parametrize('options,keys', [
    ({}, set()),
    (dict(frequency=1e9, materials=SUBSTRATE), {'material_evaluation'}),
    (dict(frequency=1e9, materials=SUBSTRATE, material_variables={'dk': dict(region='substrate', path=['eps_r'])},
          sampling=dict(kind='corners', variables=[dict(name='width', lower=.3e-3, upper=.5e-3),
                                                   dict(name='dk', lower=3.8, upper=4.4)])),
     {'material_evaluation', 'material_variables'}),
])
def test_optional_fields_round_trip_and_registry(options, keys):
    doc = study(**options)
    data = doc.to_dict()
    assert set(data) == {'schema', 'template', 'parameters', 'sampling', 'quantity', 'mesh', 'fixed_pitch_m',
                         'fixed_plane_spacing_m', 'box_rule'} | keys
    assert data['fixed_plane_spacing_m'] is None
    assert ImpedanceStudyDocument.loads(doc.dumps()).dumps() == doc.dumps() == normalize_saved(doc.dumps())
    assert 'sipi.impedance-study/5' in saved_schemas()
    # The caller's box-rule context never changes a saved document.
    with templates.box_rule('v1'):
        assert ImpedanceStudyDocument.loads(doc.dumps()).dumps() == doc.dumps()
        assert [s for s, _ in row_sections(doc)] == [s for s, _ in row_sections(ImpedanceStudyDocument.loads(doc.dumps()))]


def test_fixed_plane_spacing_is_kept():
    parameters = dict(width=.3e-3, lower_height=.4e-3, upper_height=.6e-3, lower_eps_r=3.5, upper_eps_r=4.2)
    doc = study('layered_stripline', parameters, fixed_plane_spacing_m=1e-3,
                sampling=dict(kind='sweep', count=2, variables=[dict(name='lower_height', lower=.35e-3, upper=.45e-3)]))
    assert doc.to_dict()['fixed_plane_spacing_m'] == 1e-3
    assert [p['upper_height'] for p in doc.sample_parameters()] == pytest.approx([.65e-3, .55e-3], rel=1e-12)


def test_rows_keep_their_sampled_material_only_with_bindings():
    plain = study(frequency=1e9, materials=SUBSTRATE, sampling=dict(kind='sweep', count=2,
        variables=[dict(name='width', lower=.3e-3, upper=.5e-3)]))
    assert all(row.material_evaluation_json is None for row in _analyze_study(
        plain, document_factory=lambda *a: (_ for _ in ()).throw(_Stop)).rows)
    bound = study(frequency=1e9, materials=SUBSTRATE, material_variables={'dk': dict(region='substrate', path=['eps_r'])},
                  sampling=dict(kind='sweep', count=2, variables=[dict(name='dk', lower=3.8, upper=4.4)]))
    rows = _analyze_study(bound, document_factory=lambda *a: (_ for _ in ()).throw(_Stop)).rows
    assert [json.loads(r.material_evaluation_json)['materials']['substrate']['parameters']['eps_r']
            for r in rows] == [3.8, 4.4]


def edited(**changes):
    data = study().to_dict()
    data.update(changes)
    return {k: v for k, v in data.items() if v is not ...}


@pytest.mark.parametrize('data', [
    edited(box_rule='v1'), edited(box_rule=None), edited(box_rule=...), edited(fixed_plane_spacing_m=...),
    edited(material_evaluation=None),
    edited(material_variables={'dk': dict(region='substrate', path=['eps_r'])}),
    {**ImpedanceStudyDocument('microstrip', MICRO, quantity='z0', mesh=MESH, sampling=WIDTH).to_dict(), 'box_rule': 'v2'},
], ids=['v1-rule', 'null-rule', 'no-rule', 'no-spacing', 'null-materials', 'binding-without-materials', 'v1-with-rule'])
def test_strict_fields(data):
    with pytest.raises(ValueError):
        ImpedanceStudyDocument.from_dict(data)


def test_v2_rows_solve_like_the_direct_v2_section():
    doc = study(sampling=dict(kind='sweep', count=2, variables=[dict(name='width', lower=.3e-3, upper=.5e-3)]))
    result = doc.analyze()
    assert result.failed == 0
    for row, values in zip(result.rows, doc.sample_parameters()):
        with templates.box_rule('v2'):
            section = templates.microstrip(**values)
        assert row.impedance == CrossSectionDocument(section, mesh=doc.to_dict()['mesh']).analyze().z0


CONDUCTOR = dict(kind='surface', conductivity=58e6, relative_permeability=1.,
                 roughness=dict(kind='hammerstad', rms_m=.5e-6), ground_thickness=35e-6)


def test_nested_line_and_corner_documents_build_v2_sections(monkeypatch):
    from sipi.line_goal_document import LineQuantityDesignDocument
    from sipi.line_input import _line_from_values
    from sipi.corner_study import CornerImpedanceStudyDocument
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('normalization meshed'))
    thick = dict(MICRO, thickness=35e-6)
    source = study(parameters=thick, frequency=1e9, materials=SUBSTRATE,
                   sampling=dict(kind='sweep', count=2, variables=[dict(name='width', lower=.3e-3, upper=.5e-3)]))
    goal = LineQuantityDesignDocument(source, conductor=CONDUCTOR, quantity='impedance_real',
                                      target=50., tolerance=.5, max_evaluations=24)
    assert LineQuantityDesignDocument.loads(goal.dumps()).dumps() == goal.dumps() == normalize_saved(goal.dumps())
    nested = goal.to_dict()['study']
    assert nested['schema'] == 'sipi.impedance-study/5'
    for values in (None, [.3e-3], [.5e-3]):
        line = _line_from_values(nested, goal.to_dict()['conductor'], values)
        parameters = thick if values is None else dict(thick, width=values[0])
        section = CrossSectionDocument(line.cross_section.section).dumps()
        assert section == direct('microstrip', parameters, 'v2') != direct('microstrip', parameters, 'v1')
    corner = CornerImpedanceStudyDocument(study(parameters=thick), 5e-6)
    assert CornerImpedanceStudyDocument.loads(corner.dumps()).dumps() == corner.dumps()
    assert corner.to_dict()['study']['box_rule'] == 'v2'


def test_line_sources_still_need_a_material_evaluation():
    from sipi.line_goal_document import LineQuantityDesignDocument
    with pytest.raises(ValueError, match='material evaluation'):
        LineQuantityDesignDocument(study(parameters=dict(MICRO, thickness=35e-6),
            sampling=dict(kind='sweep', count=2, variables=[dict(name='width', lower=.3e-3, upper=.5e-3)])),
            conductor=CONDUCTOR, quantity='impedance_real', target=50., tolerance=.5, max_evaluations=24)
