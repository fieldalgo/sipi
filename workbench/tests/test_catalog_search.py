"""Find a value and studies for catalog templates without a form (CATALOG_TOOLS.md).

The validation itself (automatic mesh, two inputs, studies) is recorded in
CATALOG_TOOLS.md; these checks are short: the list, the routing to the analogue's
automatic mesh policy, and one coarse-mesh search through the adapter per template.
"""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import CATALOG_TOOLS, COARSER_SEARCH_MESH, TEMPLATES, execute, search_variables  # noqa: E402

VALIDATED = {
    'asymmetric_coupled_layered_coated_grounded_coplanar': 'asymmetric_coupled_coated_grounded_coplanar',
    'asymmetric_coupled_layered_coated_microstrip': 'asymmetric_coupled_coated_microstrip',
    'asymmetric_coupled_layered_coated_unbacked_coplanar': 'asymmetric_coupled_coated_unbacked_coplanar',
    'asymmetric_coupled_layered_conformal_coated_grounded_coplanar': 'asymmetric_coupled_conformal_coated_grounded_coplanar',
    'asymmetric_coupled_layered_conformal_coated_microstrip': 'asymmetric_coupled_conformal_coated_microstrip',
    'asymmetric_coupled_layered_conformal_coated_unbacked_coplanar': 'asymmetric_coupled_conformal_coated_unbacked_coplanar',
    'asymmetric_coupled_layered_unbacked_coplanar': 'asymmetric_coupled_unbacked_coplanar',
    'asymmetric_layered_broadside_stripline': 'layered_broadside_stripline',
    'coupled_layered_coated_grounded_coplanar': 'coupled_coated_grounded_coplanar',
    'coupled_layered_coated_microstrip': 'coupled_coated_microstrip',
    'coupled_layered_coated_unbacked_coplanar': 'coupled_coated_unbacked_coplanar',
    'coupled_layered_conformal_coated_grounded_coplanar': 'coupled_conformal_coated_grounded_coplanar',
    'coupled_layered_conformal_coated_microstrip': 'coupled_conformal_coated_microstrip',
    'coupled_layered_conformal_coated_unbacked_coplanar': 'coupled_conformal_coated_unbacked_coplanar',
    'coupled_layered_unbacked_coplanar': 'coupled_unbacked_coplanar',
    'layered_coated_grounded_coplanar': 'coated_grounded_coplanar',
    'layered_coated_microstrip': 'coated_microstrip',
    'layered_coated_unbacked_coplanar': 'coated_unbacked_coplanar',
    'layered_conformal_coated_grounded_coplanar': 'conformal_coated_grounded_coplanar',
    'layered_conformal_coated_microstrip': 'conformal_coated_microstrip',
    'layered_conformal_coated_unbacked_coplanar': 'conformal_coated_unbacked_coplanar',
    'layered_unbacked_coplanar': 'unbacked_coplanar',
    'tapered_layered_broadside_stripline': 'layered_broadside_stripline',
}

# Input A of the validation (SI units); only the template's own arguments are used.
INPUT = dict(lower_height=.1e-3, upper_height=.1e-3, lower_eps_r=3.6, upper_eps_r=4.2, thickness=35e-6,
             left_thickness=35e-6, right_thickness=35e-6, ground_thickness=35e-6, coating_height=60e-6,
             coating_thickness=25e-6, coating_eps_r=3.5, gap=.2e-3, ground_width=1e-3, ground_gap=.25e-3,
             lower_tan_delta=.02, upper_tan_delta=.015, coating_tan_delta=.025, width=.2e-3,
             left_width=.2e-3, right_width=.25e-3, lower_width=.2e-3, upper_width=.25e-3,
             lower_top_width=.17e-3, upper_top_width=.22e-3, lower_thickness=18e-6, upper_thickness=18e-6,
             gap_eps_r=4.0, gap_tan_delta=.02, gap_lower_height=.07e-3, gap_lower_eps_r=3.9,
             gap_upper_eps_r=4.1, offset=0.)
BROADSIDE = dict(gap=.15e-3, lower_height=.2e-3, upper_height=.2e-3)
# Width found on the revalidation's automatic mesh (0.5 ohm) and its target (input A).
FOUND = {
    'asymmetric_coupled_layered_coated_grounded_coplanar': (0.00015875, 100.0),
    'asymmetric_coupled_layered_coated_microstrip': (0.000175625, 100.0),
    'asymmetric_coupled_layered_coated_unbacked_coplanar': (0.00071, 100.0),
    'asymmetric_coupled_layered_conformal_coated_grounded_coplanar': (0.00018687500000000003, 100.0),
    'asymmetric_coupled_layered_conformal_coated_microstrip': (0.00020937500000000003, 100.0),
    'asymmetric_coupled_layered_conformal_coated_unbacked_coplanar': (0.00030500000000000004, 112.0),
    'asymmetric_coupled_layered_unbacked_coplanar': (0.00030500000000000004, 121.0),
    'asymmetric_layered_broadside_stripline': (0.00029375000000000007, 52.0),
    'coupled_layered_coated_grounded_coplanar': (0.000198125, 100.0),
    'coupled_layered_coated_microstrip': (0.00020937500000000003, 100.0),
    'coupled_layered_coated_unbacked_coplanar': (0.00039500000000000006, 100.0),
    'coupled_layered_conformal_coated_grounded_coplanar': (0.00021500000000000002, 100.0),
    'coupled_layered_conformal_coated_microstrip': (0.00022625000000000002, 100.0),
    'coupled_layered_conformal_coated_unbacked_coplanar': (0.00047375, 100.0),
    'coupled_layered_unbacked_coplanar': (0.00065375, 100.0),
    'layered_coated_grounded_coplanar': (0.0002881250000000001, 50.0),
    'layered_coated_microstrip': (0.00035000000000000005, 50.0),
    'layered_coated_unbacked_coplanar': (0.00031625, 72.0),
    'layered_conformal_coated_grounded_coplanar': (0.00030500000000000004, 50.0),
    'layered_conformal_coated_microstrip': (0.00036125, 50.0),
    'layered_conformal_coated_unbacked_coplanar': (0.00030500000000000004, 75.0),
    'layered_unbacked_coplanar': (0.00030500000000000004, 81.0),
    'tapered_layered_broadside_stripline': (0.00030500000000000004, 54.0),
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
    text = execute(dict(action='design-document', template=name, parameters=parameters, design=dict(design, tolerance=.5)))['document_text']
    saved = ImpedanceDesignDocument.loads(text).to_dict()
    mesh = saved['mesh']
    # The web default: the search stops at half the requested tolerance.
    assert saved['tolerance_ohm'] == .5 and saved['search_tolerance_ohm'] == .25
    doc = execute(dict(action='catalog-document', template=name, parameters=parameters))
    assert doc['parameters'] == parameters
    # Every reviewed policy quarters far_size of the template's own default mesh; the
    # coarser search mesh of seven form templates doubles it again.
    from sipi._template_registry import _TEMPLATES as registry
    default = registry[name](**parameters).mesh_settings()
    factor = 2 if VALIDATED[name] in COARSER_SEARCH_MESH else 4
    assert mesh['far_size'] == pytest.approx(default['far_size'] / factor)


# Explicit coarse meshes for the short check; four templates need a finer edge or growth
# for their refined result to stay within 0.5 ohm of the coarse search.
COARSE = dict(edge_size=5e-6, far_size=.25e-3, grade=.2)
MESH = {'coupled_layered_coated_microstrip': dict(COARSE, grade=.1),
        'coupled_layered_conformal_coated_grounded_coplanar': dict(COARSE, edge_size=2.5e-6),
        'asymmetric_coupled_layered_coated_unbacked_coplanar': dict(COARSE, grade=.1),
        'asymmetric_coupled_layered_unbacked_coplanar': dict(COARSE, grade=.1)}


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


@pytest.mark.parametrize('name, variable', [('asymmetric_coupled_layered_coated_microstrip', 'width'),
                                            ('asymmetric_layered_broadside_stripline', 'upper_width'),
                                            ('asymmetric_layered_broadside_stripline', 'width')])
def test_unvalidated_search_variables_are_refused(name, variable):
    with pytest.raises(ValueError, match='Select'):
        execute(dict(action='design-document', template=name, parameters=_resolved(name),
                     design=dict(bounds=[.1e-3, .5e-3], target=100., variable=variable)))
