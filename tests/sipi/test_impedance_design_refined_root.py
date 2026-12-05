# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.impedance-design/5: an optional refined-mesh root after a missed check."""
import json

import pytest

import sipi
from sipi.corner_goal_document import CornerImpedanceDesignDocument
from sipi.design import GoalMeshSizeLimitError, GoalSeekError, seek_impedance
from sipi.design_document import ImpedanceDesignDocument
from sipi.execution import execute_saved, normalize_saved
from sipi.templates import stripline

# A coarse explicit mesh on which the refined check moves the stripline by about 0.8 ohm.
P = dict(width=.5e-3, plane_spacing=1e-3, eps_r=4., box_width=6e-3)
MESH = dict(edge_size=20e-6, far_size=.4e-3, grade=.4)


def design(**changes):
    options = dict(variable='width', bounds=[.3e-3, .7e-3], target=50., tolerance=.1,
                   max_evaluations=20, mesh=MESH)
    options.update(changes)
    return ImpedanceDesignDocument('stripline', P, **options)


def history(rows):
    return [(row.parameter, row.impedance, row.stage) for row in rows]


@pytest.mark.parametrize('given, written', [
    (dict(policy='check'), dict(policy='check')),
    (dict(policy='root'), dict(policy='root', max_refined_evaluations=3)),
    (dict(policy='root', max_refined_evaluations=8), dict(policy='root', max_refined_evaluations=8)),
])
def test_version_5_writes_its_refinement(given, written):
    doc = design(refinement=given)
    assert doc.to_dict()['schema'] == 'sipi.impedance-design/5'
    assert doc.to_dict()['refinement'] == written
    assert normalize_saved(doc.dumps()) == doc.dumps()
    raw = doc.to_dict()
    if given == dict(policy='check'):
        raw.pop('refinement')  # optional on input
        assert ImpedanceDesignDocument.from_dict(raw).dumps() == doc.dumps()


@pytest.mark.parametrize('bad', [
    dict(policy='refine'), dict(policy='root', max_refined_evaluations=0),
    dict(policy='root', max_refined_evaluations=9), dict(policy='root', max_refined_evaluations=True),
    dict(policy='root', max_refined_evaluations=2.0), dict(policy='check', max_refined_evaluations=3),
    dict(policy='root', extra=1), 'root', [],
])
def test_bad_refinement_is_refused_without_solving(bad, monkeypatch):
    monkeypatch.setattr(sipi.CrossSection, 'mesh', lambda *a, **k: pytest.fail('meshed'))
    raw = design(refinement=dict(policy='check')).to_dict()
    raw['refinement'] = bad
    with pytest.raises(ValueError):
        ImpedanceDesignDocument.from_dict(raw)


def test_versions_1_to_4_are_unchanged_and_refuse_the_field():
    old = design()
    assert old.to_dict()['schema'] == 'sipi.impedance-design/1' and 'refinement' not in old.to_dict()
    for schema_doc in (design(), design(search_tolerance=.05)):
        raw = schema_doc.to_dict()
        raw['refinement'] = dict(policy='check')
        with pytest.raises(ValueError):
            ImpedanceDesignDocument.from_dict(raw)


def test_check_policy_is_version_4_exactly():
    v4 = design(search_tolerance=.1)
    v5 = design(search_tolerance=.1, refinement=dict(policy='check'))
    with pytest.raises(GoalSeekError) as four:
        v4.solve()
    with pytest.raises(GoalSeekError) as five:
        v5.solve()
    assert str(four.value) == str(five.value)
    assert history(four.value.history) == history(five.value.history)
    f4, f5 = execute_saved(v4.dumps()), execute_saved(v5.dumps())
    assert f4['error'] == f5['error'] and f4['status'] == f5['status'] == 'failed'


def test_root_policy_corrects_the_width_on_the_refined_mesh():
    with pytest.raises(GoalSeekError) as missed:
        design().solve()
    result = design(refinement=dict(policy='root')).solve()
    rows = history(result.history)
    # The search and the missed check are the same as without the policy.
    assert rows[:len(missed.value.history)] == history(missed.value.history)
    stages = [row[2] for row in rows[len(missed.value.history):]]
    assert stages[:-1] == ['root'] * (len(stages) - 1) and stages[-1] == 'root-search'
    assert result.basis == 'refined'
    assert result.search_parameter == missed.value.history[-1].parameter
    assert abs(result.refined_impedance - 50.) <= .1
    assert result.parameter == rows[-1][0] and result.impedance == rows[-1][1]
    assert result.refined_impedance == rows[-2][1]
    # The requested-mesh document is at the corrected width.
    assert result.document.section.traces[0].width == pytest.approx(result.parameter)


def test_root_policy_in_saved_execution():
    receipt = execute_saved(design(refinement=dict(policy='root')).dumps())
    assert receipt['status'] == 'complete'
    out = receipt['result']
    assert out['basis'] == 'refined' and out['search_parameter'] < out['parameter']
    assert [row['stage'] for row in out['history']][-2:] == ['root', 'root-search']
    assert abs(out['refined_value'] - 50.) <= .1
    # A passing check adds no keys.
    passing = execute_saved(design(tolerance=2.).dumps())['result']
    assert 'basis' not in passing and 'search_parameter' not in passing


def test_root_refusals_name_the_reason():
    factory = lambda w: stripline(**dict(P, width=w))
    common = dict(quantity='z0', tolerance=.02, mesh=MESH, max_evaluations=20)
    # Put the coarse root at the first bisection point. The first correction then
    # uses a slope across half the interval, away from the local refined slope.
    bounds = (.3e-3, .7e-3)
    midpoint = bounds[0] + (bounds[1] - bounds[0]) / 2
    target = factory(midpoint).analyze(**MESH).z0
    with pytest.raises(GoalSeekError, match='within 1 refined evaluations') as exhausted:
        seek_impedance(factory, bounds, target, refinement=dict(policy='root', max_refined_evaluations=1),
                       **common)
    assert [row.stage for row in exhausted.value.history][-2:] == ['refinement', 'root']
    assert abs(exhausted.value.history[-1].impedance - target) > common['tolerance']
    with pytest.raises(GoalSeekError, match='left the search bounds'):
        seek_impedance(factory, (.3e-3, .49e-3), 50.3, refinement=dict(policy='root'),
                       **dict(common, tolerance=.1))
    with pytest.raises(GoalSeekError, match='evaluation limit reached during refined-mesh root'):
        seek_impedance(factory, (.3e-3, .7e-3), 50., refinement=dict(policy='root'),
                       **dict(common, tolerance=.1, max_evaluations=9))


def test_refined_mesh_past_the_point_limit_is_refused_with_the_reason(monkeypatch):
    from meshine import MeshSizeLimitError
    original = sipi.CrossSection.analyze

    def limited(self, **options):
        if options.get('edge_size', 1) < MESH['edge_size']:
            raise MeshSizeLimitError('more than 300000 points')
        return original(self, **options)
    monkeypatch.setattr(sipi.CrossSection, 'analyze', limited)
    with pytest.raises(GoalMeshSizeLimitError, match='root correction needs the refined mesh') as caught:
        design(refinement=dict(policy='root')).solve()
    assert caught.value.stage == 'refinement'
    with pytest.raises(GoalMeshSizeLimitError) as plain:
        design().solve()
    assert 'root correction' not in str(plain.value)


def test_corner_design_version_1_refuses_a_nested_version_5():
    raw = CornerImpedanceDesignDocument(design(), 5e-6).to_dict()
    raw['design'] = design(refinement=dict(policy='root')).to_dict()
    with pytest.raises(ValueError, match='versions 1 to 4'):
        CornerImpedanceDesignDocument.from_dict(raw)
