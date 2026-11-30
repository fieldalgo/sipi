# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Impedance-design /6, pair-impedance-design /3 and sampled-impedance-design /2 use v2 boxes."""
import pytest

from sipi import CrossSection, CrossSectionDocument, templates
from sipi.dielectric import ConstantDielectric
from sipi.execution import normalize_saved, saved_schemas
import sipi.design_document as design_module
import sipi.pair_design_document as pair_module
import sipi.sampled_design_document as sampled_module
from sipi.corner_goal_document import CornerImpedanceDesignDocument
from sipi.design_document import ImpedanceDesignDocument
from sipi.pair_design_document import PairImpedanceDesignDocument
from sipi.sampled_design_document import SampledImpedanceDesignDocument

MESH = dict(edge_size=20e-6, far_size=.4e-3, grade=.3)
MICRO = dict(width=.4e-3, substrate_height=.5e-3, eps_r=4., thickness=35e-6)
PAIR = dict(width=.4e-3, gap=.2e-3, substrate_height=.5e-3, eps_r=4.)
SUBSTRATE = {'substrate': ConstantDielectric(4., .02)}
DK = {'dk': dict(region='substrate', path=['eps_r'])}


def design(**options):
    args = dict(variable='width', bounds=[.2e-3, 1e-3], target=50., mesh=MESH)
    args.update(options)
    return ImpedanceDesignDocument('microstrip', MICRO, **args)


def pair(**options):
    return PairImpedanceDesignDocument('coupled_microstrip', PAIR, variables=['width', 'gap'],
        bounds=[[.3e-3, .5e-3], [.1e-3, .3e-3]], targets={'z_diff': 100., 'z_common': 30.},
        tolerances={'z_diff': 1., 'z_common': 1.}, mesh=MESH, **options)


def sampled(**options):
    return SampledImpedanceDesignDocument('coupled_microstrip', PAIR, variables=['width', 'dk'],
        bounds=[[.3e-3, .5e-3], [3.8, 4.4]], frequencies=[1e8, 1e9], targets=[100., 98.],
        tolerances=[1., 1.], quantity='z_diff', mesh=MESH, materials=SUBSTRATE,
        material_variables=DK, **options)


def direct(template, parameters, rule):
    with templates.box_rule(rule):
        return CrossSectionDocument(getattr(templates, template)(**parameters)).dumps()


ROOT = dict(policy='root', max_refined_evaluations=2)
# Impedance design /6 is /5 plus box_rule: it always writes refinement ('check' when not given).
CASES = [
    (design, {}, 'sipi.impedance-design/6', {'sipi.impedance-design/1'}, {'refinement'}),
    (design, dict(frequency=1e9, materials={'substrate': ConstantDielectric(4.)}), 'sipi.impedance-design/6',
     {'sipi.impedance-design/2'}, {'refinement'}),
    (design, dict(search_tolerance=.05), 'sipi.impedance-design/6', {'sipi.impedance-design/4'}, {'refinement'}),
    (design, dict(search_tolerance=.05, refinement=ROOT), 'sipi.impedance-design/6', {'sipi.impedance-design/5'},
     set()),
    (design, dict(refinement=dict(policy='check')), 'sipi.impedance-design/6', {'sipi.impedance-design/5'}, set()),
    (pair, {}, 'sipi.pair-impedance-design/3', {'sipi.pair-impedance-design/1'}, set()),
    (pair, dict(frequency=1e9, materials=SUBSTRATE), 'sipi.pair-impedance-design/3', {'sipi.pair-impedance-design/1'},
     set()),
    (sampled, {}, 'sipi.sampled-impedance-design/2', {'sipi.sampled-impedance-design/1'}, set()),
]


@pytest.mark.parametrize('build,options,schema,legacy,added', CASES)
def test_versions_round_trip_and_default_is_unchanged(build, options, schema, legacy, added, monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('normalization meshed'))
    default, explicit, new = build(**options), build(box_rule='v1', **options), build(box_rule='v2', **options)
    assert default.dumps() == explicit.dumps()
    assert default.to_dict()['schema'] in legacy and 'box_rule' not in default.to_dict()
    data = new.to_dict()
    assert data['schema'] == schema and data['box_rule'] == 'v2'
    assert set(data) - {'schema', 'box_rule'} == (set(default.to_dict()) | added) - {'schema'}
    assert {k: v for k, v in data.items() if k not in {'schema', 'box_rule', *added}} \
        == {k: v for k, v in default.to_dict().items() if k not in {'schema', 'mesh'}} | {'mesh': data['mesh']}
    assert type(new).loads(new.dumps()).dumps() == new.dumps() == normalize_saved(new.dumps())
    assert schema in saved_schemas()
    # The caller's box-rule context never changes a saved document.
    with templates.box_rule('v1'):
        assert type(new).loads(new.dumps()).dumps() == new.dumps()
    with pytest.raises(ValueError, match='box_rule'):
        build(box_rule='v3', **options)


@pytest.mark.parametrize('build', [design, pair, sampled])
def test_strict_rule_field(build):
    data = build(box_rule='v2').to_dict()
    for value in ('v1', None):
        with pytest.raises(ValueError):
            type(build()).from_dict({**data, 'box_rule': value})
    with pytest.raises(ValueError):
        type(build()).from_dict({k: v for k, v in data.items() if k != 'box_rule'})
    with pytest.raises(ValueError):
        type(build()).from_dict({**build().to_dict(), 'box_rule': 'v2'})


def test_material_bindings_are_kept_in_new_versions():
    single = design(variable='dk', bounds=[3., 5.], frequency=1e9, materials=SUBSTRATE,
                    material_variables=DK, box_rule='v2')
    assert single.to_dict()['material_variables'] == DK
    two = PairImpedanceDesignDocument('coupled_microstrip', PAIR, variables=['width', 'dk'],
        bounds=[[.3e-3, .5e-3], [3.8, 4.4]], targets={'z_diff': 100., 'z_common': 30.},
        tolerances={'z_diff': 1., 'z_common': 1.}, mesh=MESH, frequency=1e9, materials=SUBSTRATE,
        material_variables=DK, box_rule='v2')
    assert two.to_dict()['material_variables'] == DK
    assert PairImpedanceDesignDocument.loads(two.dumps()).dumps() == two.dumps()
    data = two.to_dict(); data['material_evaluation'] = None
    with pytest.raises(ValueError):
        PairImpedanceDesignDocument.from_dict(data)


class _Captured(Exception):
    pass


def captured(module, name, monkeypatch, document):
    calls = []
    def seek(factory, bounds, *args, **kwargs):
        calls.append((factory, bounds))
        raise _Captured
    monkeypatch.setattr(module, name, seek)
    with pytest.raises(_Captured):
        document.solve()
    return calls[0]


def test_single_designs_search_v2_sections(monkeypatch):
    for document in (design(box_rule='v2'), design(box_rule='v2', search_tolerance=.05, refinement=ROOT)):
        calls = []
        def seek(factory, bounds, *args, **kwargs):
            calls.append((factory, bounds, kwargs))
            raise _Captured
        monkeypatch.setattr(design_module, 'seek_impedance', seek)
        with pytest.raises(_Captured):
            document.solve()
        factory, bounds, kwargs = calls[0]
        # The /5 options reach the search unchanged.
        assert kwargs['refinement'] == document.to_dict()['refinement']
        assert kwargs.get('search_tolerance') == document.to_dict().get('search_tolerance_ohm')
        for width in bounds:
            parameters = dict(MICRO, width=width)
            assert CrossSectionDocument(factory(width)).dumps() == direct('microstrip', parameters, 'v2') \
                != direct('microstrip', parameters, 'v1')
    factory, bounds = captured(design_module, 'seek_impedance', monkeypatch, design())
    assert CrossSectionDocument(factory(bounds[0])).dumps() == direct('microstrip', dict(MICRO, width=bounds[0]), 'v1')


def test_corner_design_version_1_refuses_a_nested_version_6():
    # As for /5: corner design /1 nests versions 1 to 4; the constructor writes
    # corner design /2 for a nested /6 (tests/sipi/test_corner_goal_document_v2.py).
    assert CornerImpedanceDesignDocument(design(box_rule='v2'), 5e-6).to_dict()['schema'] == \
        'sipi.corner-impedance-design/2'
    raw = CornerImpedanceDesignDocument(design(), 5e-6).to_dict()
    raw['design'] = design(box_rule='v2').to_dict()
    with pytest.raises(ValueError, match='versions 1 to 4'):
        CornerImpedanceDesignDocument.from_dict(raw)


def test_two_variable_designs_search_v2_sections(monkeypatch):
    factory, _ = captured(pair_module, 'seek_pair_impedances', monkeypatch, pair(box_rule='v2'))
    parameters = dict(PAIR, width=.35e-3, gap=.25e-3)
    assert CrossSectionDocument(factory(.35e-3, .25e-3)).dumps() == direct('coupled_microstrip', parameters, 'v2') \
        != direct('coupled_microstrip', parameters, 'v1')
    factory, _ = captured(sampled_module, 'seek_sampled_impedance', monkeypatch, sampled(box_rule='v2'))
    parameters = dict(PAIR, width=.35e-3)
    assert CrossSectionDocument(factory(.35e-3, 4.)).dumps() == direct('coupled_microstrip', parameters, 'v2')
    factory, _ = captured(pair_module, 'seek_pair_impedances', monkeypatch, pair())
    assert CrossSectionDocument(factory(.35e-3, .25e-3)).dumps() == direct('coupled_microstrip',
                                                                           dict(PAIR, width=.35e-3, gap=.25e-3), 'v1')


def test_nominal_mesh_is_resolved_on_the_v2_section():
    with templates.box_rule('v2'):
        expected = templates.microstrip(**MICRO).mesh_settings()
    assert design(box_rule='v2', mesh=None).to_dict()['mesh'] == expected
    with templates.box_rule('v1'):
        legacy = templates.microstrip(**MICRO).mesh_settings()
    assert design(mesh=None).to_dict()['mesh'] == legacy != expected
