"""The point-limit fallback of the automatic search mesh (no field solve).

coupled_coated_unbacked_coplanar searches on its earlier (finer) automatic mesh and runs
the search once more on the coarser mesh ("far x2, edge x2") only when the refined check
stopped at the mesh point limit. seek_impedance is replaced by a stand-in that records the
mesh of each call and fails or succeeds as each case needs.
"""
from pathlib import Path
import sys

import pytest
import sipi
from sipi.design import DesignEvaluation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
import engine  # noqa: E402
from engine import execute, document, design_inputs, COARSER_ON_POINT_LIMIT, COARSER_SEARCH_MESH  # noqa: E402

PAIR = dict(lower_height=.2e-3, upper_height=.3e-3, lower_eps_r=4., upper_eps_r=4.,
            width=.3e-3, gap=.2e-3, ground_gap=.2e-3, ground_width=1e-3, substrate_height=.2e-3, thickness=35e-6,
            eps_r=4., coating_height=.05e-3, coating_eps_r=3.5)


def parameters(template):
    names = {p['name'] for p in next(r for r in engine.catalog()['templates'] if r['template'] == template)['parameters']}
    return {k: v for k, v in PAIR.items() if k in names}


def request(template='coupled_coated_unbacked_coplanar', **extra):
    return dict(action='design', template=template, parameters=parameters(template),
                design=dict(bounds=[.1e-3, .6e-3], target=100., tolerance=.5), **extra)


class Seek:
    """seek_impedance stand-in: one outcome per call, every mesh kept."""
    def __init__(self, *outcomes):
        self.outcomes, self.meshes = list(outcomes), []

    def __call__(self, make, bounds, target, *, mesh, **kw):
        self.meshes.append(dict(mesh))
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        section = make(4e-4)
        result = sipi.ImpedanceDesign(parameter=4e-4, target=target, impedance=100.1, refined_impedance=100.2, quantity='z_diff',
                                      document=sipi.CrossSectionDocument(section, mesh=section.mesh_settings(**mesh)),
                                      history=(DesignEvaluation(4e-4, 100.1, 'search'), DesignEvaluation(4e-4, 100.2, 'refinement')))
        return result, object()   # the line is only serialized, which the fixture replaces


def point_limit(stage, evaluations=7):
    history = [DesignEvaluation(1e-4 * k, 100., 'search') for k in range(1, evaluations + 1)]
    return sipi.GoalMeshSizeLimitError(f'mesh point limit during {stage}: 312000 points above 300000', history,
                                       parameter=5.9e-4, stage=stage, cause_type='MeshSizeLimitError', input_json='{}')


@pytest.fixture
def lines(monkeypatch):
    monkeypatch.setattr(engine, 'serialize_line', lambda line, forward_pair=False: {'z0': 0., 'z_diff': 100.2, 'z_common': 25.})


def automatic_mesh(req):
    return design_inputs(req, document(req))[-2]


def test_only_the_layered_grounded_pair_uses_both_policies():
    assert COARSER_ON_POINT_LIMIT == {'coupled_coated_unbacked_coplanar', 'coupled_layered_grounded_coplanar'}
    assert COARSER_ON_POINT_LIMIT & COARSER_SEARCH_MESH == {'coupled_layered_grounded_coplanar'}


@pytest.mark.parametrize('template', sorted(COARSER_ON_POINT_LIMIT))
def test_a_refined_check_at_the_point_limit_runs_once_more_on_the_coarser_mesh(monkeypatch, lines, template):
    req = request(template)
    fine = automatic_mesh(req)
    seek = Seek(point_limit('refinement'), 'ok')
    monkeypatch.setattr(sipi, 'seek_impedance', seek)
    design = execute(req)['design']
    coarse = dict(fine, edge_size=2 * fine['edge_size'], far_size=2 * fine['far_size'])
    assert seek.meshes == [fine, coarse]
    assert design['search_mesh'] == coarse
    retry = design['mesh_retry']
    assert retry['first_mesh'] == fine and retry['first_stage'] == 'refinement' and retry['first_parameter'] == 5.9e-4
    assert retry['first_evaluations'] == 7 and retry['first_error'].startswith('mesh point limit during refinement')
    # The mesh actually used, given back as the request mesh, reproduces the coarser search.
    assert automatic_mesh(request(template, mesh=design['search_mesh'])) == coarse


def test_a_search_that_passes_keeps_the_finer_mesh_and_reports_no_retry(monkeypatch, lines):
    req = request()
    seek = Seek('ok')
    monkeypatch.setattr(sipi, 'seek_impedance', seek)
    design = execute(req)['design']
    assert seek.meshes == [automatic_mesh(req)] and design['search_mesh'] == automatic_mesh(req) and 'mesh_retry' not in design


@pytest.mark.parametrize('failure', [
    point_limit('search'),                                                         # the search mesh itself
    sipi.GoalSeekError('refined mesh misses target; tighten mesh settings and rerun', []),
    sipi.GoalSeekError('evaluation limit reached before target convergence', []),
    ValueError('target is not bracketed by the bounds'),
], ids=['search-point-limit', 'refined-miss', 'budget', 'bounds'])
def test_no_retry_for_any_other_failure(monkeypatch, lines, failure):
    seek = Seek(failure, 'ok')
    monkeypatch.setattr(sipi, 'seek_impedance', seek)
    with pytest.raises(type(failure)) as caught:
        execute(request())
    assert caught.value is failure and len(seek.meshes) == 1


@pytest.mark.parametrize('template', sorted(COARSER_ON_POINT_LIMIT))
def test_no_retry_with_an_explicit_mesh(monkeypatch, lines, template):
    req = request(template)
    req['mesh'] = dict(automatic_mesh(req))
    failure = point_limit('refinement')
    seek = Seek(failure, 'ok')
    monkeypatch.setattr(sipi, 'seek_impedance', seek)
    with pytest.raises(sipi.GoalMeshSizeLimitError) as caught:
        execute(req)
    assert caught.value is failure and len(seek.meshes) == 1


def test_second_point_limit_is_reported_without_accepting_the_search_candidate(monkeypatch, lines):
    failure = point_limit('refinement')
    seek = Seek(point_limit('refinement'), failure)
    monkeypatch.setattr(sipi, 'seek_impedance', seek)
    with pytest.raises(sipi.GoalMeshSizeLimitError) as caught:
        execute(request('coupled_layered_grounded_coplanar'))
    assert caught.value is failure and len(seek.meshes) == 2


def test_no_retry_for_a_template_outside_the_fallback(monkeypatch, lines):
    failure = point_limit('refinement')
    seek = Seek(failure, 'ok')
    monkeypatch.setattr(sipi, 'seek_impedance', seek)
    with pytest.raises(sipi.GoalMeshSizeLimitError):
        execute(request('coated_unbacked_coplanar'))
    assert len(seek.meshes) == 1


def test_every_search_reports_its_mesh(monkeypatch, lines):
    req = request('coated_unbacked_coplanar')
    monkeypatch.setattr(sipi, 'seek_impedance', Seek('ok'))
    assert execute(req)['design']['search_mesh'] == automatic_mesh(req)
