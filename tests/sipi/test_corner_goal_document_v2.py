# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.corner-impedance-design/2: nested impedance-design 5 and 6 with the check policy."""
import pytest
from sipi import (CrossSection, ImpedanceDesignDocument, CornerImpedanceDesignDocument as Document,
                  CornerCrossSectionDocument)
from sipi.accuracy import BOX_TRUNCATION_BOUNDS
from sipi.document import CrossSectionDocument
from sipi._template_registry import _factory
from sipi.execution import execute_saved, normalize_saved
from sipi.execution_request import SavedExecutionRequest
from meshine import MeshSizeLimitError
from test_corner_goal import fake_analysis
from test_corner_goal_document import document as version_1_document

# A microstrip with its default box, so the v1 and v2 box rules give different sections.
P = dict(width=.00038, substrate_height=.0002, eps_r=4.3, thickness=3.5e-5)
MESH = dict(edge_size=1e-5, far_size=.0002, grade=.15)
CORNER = 2.5e-6


def design(**changes):
    options = dict(variable='width', bounds=[.0003, .00046], target=50., tolerance=.1,
                   search_tolerance=.025, max_evaluations=12, mesh=MESH)
    options.update(changes)
    return ImpedanceDesignDocument('microstrip', P, **options)


def check(**changes):
    return design(refinement=dict(policy='check'), **changes)


def rows(history):
    return [(row.parameter, row.impedance, row.stage) for row in history]


def nested(saved):
    return saved.to_dict()['design']['schema']


def test_constructor_writes_version_2_only_for_nested_versions_5_and_6():
    assert Document(design(), CORNER).to_dict()['schema'] == 'sipi.corner-impedance-design/1'
    assert Document(design(search_tolerance=None), CORNER).to_dict()['schema'] == 'sipi.corner-impedance-design/1'
    five, six = Document(check(), CORNER), Document(check(box_rule='v2'), CORNER)
    assert (five.to_dict()['schema'], nested(five)) == ('sipi.corner-impedance-design/2', 'sipi.impedance-design/5')
    assert (six.to_dict()['schema'], nested(six)) == ('sipi.corner-impedance-design/2', 'sipi.impedance-design/6')
    assert six.to_dict()['design']['box_rule'] == 'v2'
    assert six.to_dict()['design']['search_tolerance_ohm'] == .025


def test_version_1_text_is_unchanged(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('unexpected mesh'))
    saved = version_1_document()
    raw = saved.to_dict()
    assert raw['schema'] == 'sipi.corner-impedance-design/1'
    assert Document.from_dict(raw).dumps() == saved.dumps() == normalize_saved(saved.dumps())


@pytest.mark.parametrize('box_rule', ['v1', 'v2'])
def test_version_2_round_trips_without_meshing(box_rule, monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('unexpected mesh'))
    saved = Document(check(box_rule=box_rule), CORNER)
    text = saved.dumps()
    assert normalize_saved(text) == text and Document.loads(text).dumps() == text
    raw = saved.to_dict()
    raw['design'].pop('refinement')   # optional on input, written on normalization
    assert Document.from_dict(raw).dumps() == text


@pytest.mark.parametrize('refinement', [dict(policy='root'), dict(policy='root', max_refined_evaluations=8)])
def test_root_policy_is_refused_with_the_reason(refinement, monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('unexpected mesh'))
    message = 'root along the corner snapshot .* is not defined'
    with pytest.raises(ValueError, match=message):
        Document(design(refinement=refinement), CORNER)
    raw = Document(check(), CORNER).to_dict()
    raw['design'] = design(refinement=refinement, box_rule='v2').to_dict()
    with pytest.raises(ValueError, match=message):
        Document.from_dict(raw)


def test_each_version_refuses_the_other_nested_versions(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('unexpected mesh'))
    one = Document(design(), CORNER).to_dict()
    two = Document(check(), CORNER).to_dict()
    one['design'] = two['design']
    with pytest.raises(ValueError, match='versions 1 to 4.*corner-impedance-design/2'):
        Document.from_dict(one)
    two['design'] = Document(design(), CORNER).to_dict()['design']
    with pytest.raises(ValueError, match='versions 5 and 6 only'):
        Document.from_dict(two)
    for schema in ('sipi.corner-impedance-design/3', 'sipi.corner-impedance-design/0'):
        bad = Document(check(), CORNER).to_dict()
        bad['schema'] = schema
        with pytest.raises(ValueError, match='unsupported'):
            Document.from_dict(bad)


def _receipt(saved):
    return SavedExecutionRequest(saved.dumps(), max_evaluations=12).run()['execution']


@pytest.mark.parametrize('failure', ['none', 'budget', 'bracket', 'refinement', 'mesh-search', 'mesh-refinement'])
def test_check_policy_repeats_version_1_receipts(failure, monkeypatch):
    # The stand-in impedance is 0.02658/width ohm, 58 to 89 ohm across the bounds.
    changes = dict(target=70., **(dict(max_evaluations=3) if failure == 'budget' else {}))
    def analyze(self, **options):
        refined = options['corner_size'] == CORNER / 2
        if failure == 'mesh-search' or failure == 'mesh-refinement' and refined:
            raise MeshSizeLimitError('registered corner mesh budget')
        line = fake_analysis(self, **options)
        if failure == 'bracket':
            line.z0 = 50.
        elif failure == 'refinement' and refined:
            line.z0 += 1
        return line
    monkeypatch.setattr(CrossSection, 'analyze', analyze)
    one = Document(design(**changes), CORNER)
    two = Document(check(**changes), CORNER)
    assert one.to_dict()['schema'] != two.to_dict()['schema']
    first, second = _receipt(one), _receipt(two)
    # The receipts echo their own input; that differs only by the versions and the policy.
    a, b = first.pop('input'), second.pop('input')
    assert b['design'].pop('refinement') == dict(policy='check')
    assert (a.pop('schema'), b.pop('schema')) == ('sipi.corner-impedance-design/1', 'sipi.corner-impedance-design/2')
    assert (a['design'].pop('schema'), b['design'].pop('schema')) == ('sipi.impedance-design/4', 'sipi.impedance-design/5')
    assert a == b
    assert first == second
    assert first['status'] == ('complete' if failure == 'none' else 'failed')


def test_actual_check_policy_matches_version_1_and_v2_boxes_move_the_width(monkeypatch):
    one, two = Document(design(), CORNER).solve(), Document(check(), CORNER).solve()
    assert rows(one.history) == rows(two.history)
    assert one.document.dumps() == two.document.dumps()
    for name in ('parameter', 'impedance', 'refined_impedance'):
        assert getattr(one, name) == getattr(two, name)
    six = Document(check(box_rule='v2'), CORNER)
    v2 = six.solve()
    assert abs(v2.residual) <= .025 and abs(v2.refined_residual) <= .1
    assert v2.history[-1].stage == 'refinement'
    # The corner snapshot is the v2 default-box section at the selected width.
    expected = CrossSectionDocument(_factory(dict(template='microstrip', box_rule='v2'))(**dict(P, width=v2.parameter)))
    assert isinstance(v2.document, CornerCrossSectionDocument) and v2.document.corner_size == CORNER
    assert v2.document.dumps() != one.document.dumps()
    assert CrossSectionDocument(v2.document.section).dumps() == expected.dumps()
    # Same widths are searched first; the larger v2 box lowers Z0 by less than the
    # recorded v1 open-wall bound for microstrip (template box study), so the
    # selected width moves down.
    bound = BOX_TRUNCATION_BOUNDS['microstrip']['v1']['z0'] / 100
    for old, new in zip(one.history[:2], v2.history[:2]):
        assert old.parameter == new.parameter
        assert 0 < (old.impedance - new.impedance) / old.impedance < bound
    assert v2.parameter < one.parameter
    receipt = execute_saved(six.dumps(), max_evaluations=12)
    assert receipt['status'] == 'complete' and receipt['result']['parameter'] == v2.parameter
