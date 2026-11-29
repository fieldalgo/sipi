# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Grounded coplanar line with one side ground: geometry, limits and mirror check."""
import json

import numpy as np
import pytest

from sipi import CrossSection, CrossSectionDocument, ImpedanceDesignDocument, one_sided_grounded_coplanar
from sipi.crosssection import Trace
from sipi.execution import normalize_saved
from sipi.study import ImpedanceStudyDocument
from sipi.template_document import TemplateSectionDocument
from sipi.templates import box_rule, grounded_coplanar, microstrip

H = .2e-3
BOX = dict(box_width=80*H, air_height=40*H)
PARAMS = dict(width=.35e-3, gap=.2e-3, ground_width=1.5e-3, substrate_height=H, eps_r=4.3,
              thickness=35e-6, tan_delta=.02, top_width=.3e-3)
MESH = dict(edge_size=4e-6, far_size=.4e-3, grade=.2)
NAME = 'one_sided_grounded_coplanar'


def section(**changes):
    return one_sided_grounded_coplanar(**dict(PARAMS, **changes))


def test_geometry_box_and_json_roundtrip():
    s = section()
    signal, ground = s.traces
    two = grounded_coplanar(**PARAMS)
    assert (signal, ground) == (two.traces[0], two.traces[2])
    assert ground.name == 'ground_right' and ground.ground and not signal.ground
    assert ground.x0 - signal.x1 == pytest.approx(.2e-3, rel=1e-12)
    assert ground.thickness == signal.thickness and ground.top_width is None
    assert s.layers == two.layers and s.width == two.width
    assert s.bottom == 'ground' and s.top == s.sides == 'open'
    for rule in ('v1', 'v2'):
        with box_rule(rule):
            assert section().width == grounded_coplanar(**PARAMS).width
    doc = CrossSectionDocument(s, mesh=MESH)
    assert CrossSectionDocument.loads(doc.dumps()).dumps() == doc.dumps()


@pytest.mark.parametrize('change', [dict(gap=0), dict(ground_width=-1e-3), dict(substrate_height=0),
    dict(eps_r=.5), dict(thickness=-1), dict(top_width=0), dict(box_width=1e-3), dict(gap=float('nan'))],
    ids=lambda change: next(iter(change)))
def test_invalid_inputs_rejected(change):
    with pytest.raises((ValueError, TypeError)):
        section(**change)


def test_template_documents_studies_and_goals(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('preparation meshed'))
    for schema in ('sipi.template-section/1', 'sipi.template-section/2'):
        doc = TemplateSectionDocument(NAME, PARAMS, mesh=MESH, schema=schema)
        assert normalize_saved(doc.dumps()) == doc.dumps()
        assert TemplateSectionDocument.loads(doc.dumps()).dumps() == doc.dumps()
    sampling = dict(kind='corners', variables=[dict(name='gap', lower=.15e-3, upper=.25e-3)])
    study = ImpedanceStudyDocument(NAME, PARAMS, quantity='z0', mesh=MESH, sampling=sampling)
    assert ImpedanceStudyDocument.loads(study.dumps()).dumps() == study.dumps()
    goal = ImpedanceDesignDocument(NAME, PARAMS, mesh=MESH, variable='gap', bounds=[.1e-3, .5e-3], target=50.)
    assert ImpedanceDesignDocument.loads(goal.dumps()).dumps() == goal.dumps()


@pytest.fixture(scope='module')
def lines():
    common = dict(PARAMS, thickness=0., top_width=None, tan_delta=0., **BOX)
    reference = microstrip(width=common['width'], substrate_height=H, eps_r=4.3, **BOX).analyze(**MESH)
    rows = {}
    for gap in (.1e-3, .2e-3, 5e-3):
        rows[gap] = (one_sided_grounded_coplanar(**dict(common, gap=gap)).analyze(**MESH),
                     grounded_coplanar(**dict(common, gap=gap)).analyze(**MESH))
    return reference, rows


def test_one_ground_adds_half_the_two_ground_capacitance(lines, record_property):
    # A coplanar ground far from the other adds its own capacitance increment
    # over the microstrip; with the signal between them, one ground adds half.
    reference, rows = lines
    ratios = {gap: float((one.C[0, 0]-reference.C[0, 0])/(two.C[0, 0]-reference.C[0, 0]))
              for gap, (one, two) in rows.items() if gap < 1e-3}
    z = {gap: [one.z0, two.z0] for gap, (one, two) in rows.items()}
    record_property('increment_ratio', json.dumps(dict(ratios=ratios, z0_one_two=z, microstrip=reference.z0)))
    for gap, ratio in ratios.items():
        assert .45 <= ratio <= .55
        one, two = rows[gap]
        assert two.z0 < one.z0 < reference.z0


def test_wide_gap_approaches_microstrip(lines, record_property):
    reference, rows = lines
    change = abs(rows[5e-3][0].z0/reference.z0-1)
    record_property('wide_gap_change', change)
    assert change <= 1e-3


def test_mirror_image_gives_the_same_line(record_property):
    s = section(**BOX)
    mirrored = CrossSection(s.layers, [Trace(t.name, -t.x, t.width, t.y, t.thickness, t.ground, t.top_width)
                                       for t in s.traces], s.width)
    a, b = s.analyze(**MESH), mirrored.analyze(**MESH)
    errors = {k: float(np.max(abs(getattr(a, k)-getattr(b, k)))/np.max(abs(getattr(a, k))))
              for k in ('C', 'C0', 'C_loss')}
    record_property('mirror', json.dumps(errors))
    assert max(errors.values()) <= 1e-3
