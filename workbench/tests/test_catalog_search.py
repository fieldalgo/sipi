"""Find a value and studies for catalog templates without a form (CATALOG_TOOLS.md).

The validation itself (automatic mesh, two inputs, studies) is recorded in
CATALOG_TOOLS.md; these checks are short: the list, the routing to the analogue's
automatic mesh policy, and one coarse-mesh search through the adapter per template.
"""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import CATALOG_TOOLS, TEMPLATES, execute, search_variables  # noqa: E402

VALIDATED = {
    'layered_conformal_coated_microstrip': 'conformal_coated_microstrip',
    'layered_coated_grounded_coplanar': 'coated_grounded_coplanar',
    'layered_unbacked_coplanar': 'unbacked_coplanar',
    'coupled_layered_coated_microstrip': 'coupled_coated_microstrip',
    'coupled_layered_conformal_coated_grounded_coplanar': 'coupled_conformal_coated_grounded_coplanar',
    'asymmetric_coupled_layered_coated_microstrip': 'asymmetric_coupled_coated_microstrip',
    'asymmetric_coupled_layered_conformal_coated_microstrip': 'asymmetric_coupled_conformal_coated_microstrip',
    'asymmetric_layered_broadside_stripline': 'layered_broadside_stripline',
    'tapered_layered_broadside_stripline': 'layered_broadside_stripline',
}

# Input A of the validation (SI units); only the template's own arguments are used.
INPUT = dict(lower_height=.1e-3, upper_height=.1e-3, lower_eps_r=3.6, upper_eps_r=4.2, thickness=35e-6,
             left_thickness=35e-6, right_thickness=35e-6, coating_height=60e-6, coating_thickness=25e-6,
             coating_eps_r=3.5, gap=.2e-3, ground_width=1e-3, ground_gap=.25e-3, width=.2e-3,
             left_width=.2e-3, right_width=.25e-3, lower_width=.2e-3, upper_width=.25e-3,
             lower_top_width=.17e-3, upper_top_width=.22e-3, lower_thickness=18e-6, upper_thickness=18e-6,
             gap_eps_r=4.0, offset=0.)
BROADSIDE = dict(gap=.15e-3, lower_height=.2e-3, upper_height=.2e-3)
# Width found on the validation's automatic mesh and its target (input A).
FOUND = {
    'layered_conformal_coated_microstrip': (.36125e-3, 50.),
    'layered_coated_grounded_coplanar': (.288125e-3, 50.),
    'layered_unbacked_coplanar': (.3021875e-3, 81.),
    'coupled_layered_coated_microstrip': (.209375e-3, 100.),
    'coupled_layered_conformal_coated_grounded_coplanar': (.21640625e-3, 100.),
    'asymmetric_coupled_layered_coated_microstrip': (.176328125e-3, 100.),
    'asymmetric_coupled_layered_conformal_coated_microstrip': (.20796875e-3, 100.),
    'asymmetric_layered_broadside_stripline': (.2965625e-3, 52.),
    'tapered_layered_broadside_stripline': (.305e-3, 54.),
}


def _resolved(name):
    from inspect import signature
    from sipi._template_registry import _TEMPLATES as registry
    params = signature(registry[name]).parameters
    values = {**INPUT, **(BROADSIDE if 'broadside' in name else {})}
    raw = {k: v for k, v in values.items() if k in params}
    return execute(dict(action='catalog-document', template=name, parameters=raw))['parameters']


def test_validated_list_is_the_recorded_one_and_has_no_form_templates():
    assert CATALOG_TOOLS == VALIDATED
    assert not set(CATALOG_TOOLS) & set(TEMPLATES)
    assert set(CATALOG_TOOLS.values()) <= set(TEMPLATES)
    rows = {row['template']: row for row in execute({'action': 'catalog'})['templates']}
    for name in CATALOG_TOOLS:
        assert rows[name]['search_variables'] == search_variables(name) and rows[name]['study_variables']


@pytest.mark.parametrize('name', sorted(VALIDATED))
def test_automatic_search_mesh_follows_the_form_analogue(name):
    from sipi.design_document import ImpedanceDesignDocument
    parameters = _resolved(name)
    choices = search_variables(name)
    design = dict(bounds=[.08e-3, .8e-3], target=FOUND[name][1], **({} if choices == ['width'] else {'variable': choices[0]}))
    text = execute(dict(action='design-document', template=name, parameters=parameters, design=design))['document_text']
    mesh = ImpedanceDesignDocument.loads(text).to_dict()['mesh']
    doc = execute(dict(action='catalog-document', template=name, parameters=parameters))
    assert doc['parameters'] == parameters
    # Every reviewed policy quarters far_size of the template's own default mesh.
    from sipi._template_registry import _TEMPLATES as registry
    default = registry[name](**parameters).mesh_settings()
    assert mesh['far_size'] == pytest.approx(default['far_size'] / 4)


# Explicit coarse meshes for the short check; two templates need a finer edge or growth
# for their refined result to stay within 0.5 ohm of the coarse search.
COARSE = dict(edge_size=5e-6, far_size=.25e-3, grade=.2)
MESH = {'coupled_layered_coated_microstrip': dict(COARSE, grade=.1),
        'coupled_layered_conformal_coated_grounded_coplanar': dict(COARSE, edge_size=2.5e-6)}


@pytest.mark.parametrize('name', sorted(VALIDATED))
def test_coarse_search_through_the_adapter_reaches_the_refined_check(name):
    width, target = FOUND[name]
    choices = search_variables(name)
    design = dict(bounds=[.85 * width, 1.2 * width], target=target, tolerance=.5,
                  **({} if choices == ['width'] else {'variable': choices[0]}))
    reply = execute(dict(action='design', template=name, parameters=_resolved(name),
                         mesh=MESH.get(name, COARSE), design=design))['design']
    assert reply['history'][-1]['stage'] == 'refinement'
    assert abs(reply['residual']) <= .5 and abs(reply['refined_residual']) <= .5
    assert design['bounds'][0] <= reply.get('parameter', reply.get('width')) <= design['bounds'][1]


@pytest.mark.parametrize('name, variable', [('asymmetric_coupled_layered_coated_microstrip', 'right_width'),
                                            ('asymmetric_layered_broadside_stripline', 'upper_width'),
                                            ('asymmetric_layered_broadside_stripline', 'width')])
def test_unvalidated_search_variables_are_refused(name, variable):
    with pytest.raises(ValueError, match='Select'):
        execute(dict(action='design-document', template=name, parameters=_resolved(name),
                     design=dict(bounds=[.1e-3, .5e-3], target=100., variable=variable)))
