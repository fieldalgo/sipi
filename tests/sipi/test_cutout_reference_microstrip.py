# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Microstrip over a cut-out inner plane: geometry, limits and a closed form."""
import json

import numpy as np
import pytest

from sipi import CrossSection, CrossSectionDocument, ImpedanceDesignDocument, cutout_reference_microstrip
from sipi.execution import normalize_saved
from sipi.study import ImpedanceStudyDocument
from sipi.template_document import TemplateSectionDocument
from sipi.templates import box_rule, layered_microstrip, microstrip

PARAMS = dict(width=.3e-3, cutout_width=.6e-3, plane_width=1e-3, lower_height=.1e-3,
              upper_height=.1e-3, lower_eps_r=3.6, upper_eps_r=3.9, thickness=18e-6,
              plane_thickness=18e-6, lower_tan_delta=.01, upper_tan_delta=.02)
MESH = dict(edge_size=4e-6, far_size=.4e-3, grade=.2)
H = .1e-3
# Explicit open box shared by every section compared below: 320 h wide, 160 h of air.
BOX = dict(box_width=320*H, air_height=160*H)


def section(**changes):
    return cutout_reference_microstrip(**dict(PARAMS, **changes))


def hammerstad_jensen(w, h, er):
    """Zero-thickness microstrip Z0 and eps_eff (Hammerstad and Jensen, 1980)."""
    u = w/h
    f = 6+(2*np.pi-6)*np.exp(-(30.666/u)**.7528)
    z01 = 60*np.log(f/u+np.sqrt(1+(2/u)**2))
    a = 1+np.log((u**4+(u/52)**2)/(u**4+.432))/49+np.log(1+(u/18.1)**3)/18.7
    b = .564*((er-.9)/(er+3))**.053
    eps = (er+1)/2+(er-1)/2*(1+10/u)**(-a*b)
    return z01/np.sqrt(eps), eps


def test_geometry_materials_and_json_roundtrip():
    s = section()
    signal, left, right = s.traces
    assert [l.name for l in s.layers] == ['lower', 'upper', 'air']
    assert [(l.thickness, l.eps_r, l.tan_delta) for l in s.layers[:2]] == [(.1e-3, 3.6, .01), (.1e-3, 3.9, .02)]
    assert (signal.name, signal.ground, signal.x, signal.y) == ('signal', False, 0., .2e-3)
    for strip, sign in ((left, -1), (right, 1)):
        assert strip.ground and strip.y == .1e-3 and strip.thickness == 18e-6 and strip.width == 1e-3
        assert strip.x == pytest.approx(sign*.8e-3, rel=1e-15)
    assert right.x0 - left.x1 == pytest.approx(.6e-3, rel=1e-12)
    assert (left.name, right.name) == ('plane_left', 'plane_right')
    assert s.bottom == 'ground' and s.top == s.sides == 'open'
    doc = CrossSectionDocument(s, mesh=MESH)
    assert CrossSectionDocument.loads(doc.dumps()).dumps() == doc.dumps()


def test_default_box_covers_the_cutout_and_scales_with_the_rule():
    wide = dict(cutout_width=3e-3, plane_width=2e-3)
    with box_rule('v1'):
        v1 = section(**wide)
        narrow = section()
    with box_rule('v2'):
        v2 = section(**wide)
    assert v1.width == pytest.approx(3e-3+4e-3+4*.2e-3, rel=1e-15)
    assert narrow.width == pytest.approx(20*.2e-3, rel=1e-15)
    assert v2.width == pytest.approx(4*v1.width, rel=1e-15)
    assert v2.layers[-1].thickness == pytest.approx(4*v1.layers[-1].thickness, rel=1e-15)
    assert section(box_width=.02).width == .02


@pytest.mark.parametrize('change', [
    dict(cutout_width=0), dict(cutout_width=-1e-3), dict(plane_width=0),
    dict(plane_thickness=-1e-6), dict(plane_thickness=.1e-3), dict(plane_thickness=.2e-3),
    dict(cutout_width=float('nan')), dict(plane_width=True), dict(lower_height=0),
    dict(upper_eps_r=.5), dict(box_width=2e-3), dict(cutout_width=.3e-3, plane_width=1.5e-3),
    dict(width=.35e-3, top_width=.3e-3, cutout_width=.3e-3, plane_width=1.5e-3),
], ids=lambda change: '-'.join(f'{k}={v}' for k, v in change.items()))
def test_invalid_inputs_rejected(change):
    with pytest.raises((ValueError, TypeError)):
        section(**change)


@pytest.mark.parametrize('change, edge', [
    # Inner edge cutout_width/2 at the trace half-width (existing rule).
    (dict(cutout_width=.3e-3, plane_width=1.5e-3), 'inner'),
    # Outer edge cutout_width/2 + plane_width at the trace half-width 0.15 mm:
    # the catalog's generic starting values (cutout and plane 0.1 mm, width 0.3 mm).
    (dict(cutout_width=.1e-3, plane_width=.1e-3), 'outer'),
    (dict(cutout_width=.2e-3, plane_width=.05e-3), 'outer'),
    # A tapered trace: the outer edge at the top half-width.
    (dict(width=.35e-3, top_width=.3e-3, cutout_width=.1e-3, plane_width=.1e-3), 'outer'),
])
def test_strip_edge_at_a_trace_face_is_refused_before_meshing(change, edge, monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('meshed'))
    with pytest.raises(ValueError, match=f'{edge} edge of the inner-plane strips.*change'):
        section(**change)


def test_strip_edges_clear_of_the_trace_faces_are_accepted():
    # The same widths shifted by a resolvable amount (1 nm builds; meshing that
    # sliver is the user's cost), and an outer edge outside the trace, which meshes.
    for change in (dict(cutout_width=.1e-3, plane_width=.1e-3+1e-9),
                   dict(cutout_width=.1e-3, plane_width=.2e-3)):
        s = section(**change)
        xs = sorted({x for t in s.traces for x in (t.xmin, t.xmax)})
        assert min(b - a for a, b in zip(xs, xs[1:])) > 1e-12
    assert s.analyze().z0 > 0


def test_cutout_close_to_but_not_at_the_trace_width_is_accepted():
    s = section(cutout_width=.3e-3+1e-9)
    assert s.traces[2].x0 - s.traces[1].x1 == pytest.approx(.3e-3+1e-9, rel=1e-9)


def test_template_documents_studies_and_goals(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('preparation meshed'))
    name = 'cutout_reference_microstrip'
    for schema in ('sipi.template-section/1', 'sipi.template-section/2'):
        doc = TemplateSectionDocument(name, PARAMS, mesh=MESH, schema=schema)
        assert normalize_saved(doc.dumps()) == doc.dumps()
        assert TemplateSectionDocument.loads(doc.dumps()).dumps() == doc.dumps()
    v2 = TemplateSectionDocument(name, PARAMS, mesh=MESH)
    assert v2.parameters['box_width'] == v2.cross_section.section.width
    assert isinstance(v2.parameters['air_height'], float)
    sampling = dict(kind='sweep', count=2, variables=[dict(name='cutout_width', lower=.5e-3, upper=.7e-3)])
    study = ImpedanceStudyDocument(name, PARAMS, quantity='z0', mesh=MESH, sampling=sampling)
    assert ImpedanceStudyDocument.loads(study.dumps()).dumps() == study.dumps()
    assert [r['cutout_width'] for r in study.sample_parameters()] == [.5e-3, .7e-3]
    goal = ImpedanceDesignDocument(name, PARAMS, mesh=MESH, variable='cutout_width',
                                   bounds=[.4e-3, 2e-3], target=50.)
    assert ImpedanceDesignDocument.loads(goal.dumps()).dumps() == goal.dumps()


@pytest.fixture(scope='module')
def homogeneous():
    common = dict(width=.3e-3, lower_height=H, upper_height=H, lower_eps_r=3.6, upper_eps_r=3.6, **BOX)
    wide = cutout_reference_microstrip(cutout_width=12e-3, plane_width=4e-3, **common).analyze(**MESH)
    layered = layered_microstrip(**common).analyze(**MESH)
    narrow = cutout_reference_microstrip(cutout_width=.02e-3, plane_width=15e-3, **common).analyze(**MESH)
    upper = microstrip(width=.3e-3, substrate_height=H, eps_r=3.6, box_width=BOX['box_width'],
                       air_height=BOX['air_height']+H).analyze(**MESH)
    return wide, layered, narrow, upper


def test_wide_cutout_matches_layered_microstrip_and_hammerstad_jensen(homogeneous, record_property):
    wide, layered, _, _ = homogeneous
    z, eps = hammerstad_jensen(.3e-3, 2*H, 3.6)
    errors = dict(layered_z0=abs(wide.z0/layered.z0-1), layered_eps_eff=abs(wide.eps_eff/layered.eps_eff-1),
                  closed_z0=abs(wide.z0/z-1), closed_eps_eff=abs(wide.eps_eff/eps-1))
    record_property('wide_cutout', json.dumps(dict(relative=errors, z0=wide.z0, eps_eff=wide.eps_eff,
                                                   hammerstad_jensen=[z, eps])))
    assert errors['layered_z0'] <= 2e-3 and errors['layered_eps_eff'] <= 2e-3
    # The closed form claims about 0.2 % for eps_eff; Z0 also carries the
    # zero-thickness edge discretization of this mesh.
    assert errors['closed_eps_eff'] <= 3e-3 and errors['closed_z0'] <= 1e-2


def test_narrow_cutout_approaches_the_inner_plane_reference(homogeneous, record_property):
    _, _, narrow, upper = homogeneous
    change = abs(narrow.z0/upper.z0-1)
    record_property('narrow_cutout', json.dumps(dict(z0=narrow.z0, inner_plane_z0=upper.z0, change=change)))
    assert change <= 5e-3


def test_impedance_rises_with_cutout_width_between_the_limits(homogeneous, record_property):
    wide, _, narrow, _ = homogeneous
    common = dict(width=.3e-3, lower_height=H, upper_height=H, lower_eps_r=3.6, upper_eps_r=3.6,
                  plane_width=4e-3, **BOX)
    values = [cutout_reference_microstrip(cutout_width=c, **common).analyze(**MESH).z0
              for c in (.5e-3, 1e-3, 2e-3)]
    record_property('cutout_sweep_ohm', json.dumps(values))
    assert narrow.z0 < values[0] < values[1] < values[2] < wide.z0*1.001


def test_lossy_layers_are_assigned_and_matrices_are_physical():
    line = section().analyze(**MESH)
    assert 3.6 > line.eps_eff > 1
    assert .01 < line.loss_tangent() < .02
    assert line.C.shape == (1, 1) and line.z0 > 0


def test_closed_form_z0_difference_falls_with_refinement(homogeneous, record_property):
    wide = homogeneous[0]
    fine = cutout_reference_microstrip(width=.3e-3, cutout_width=12e-3, plane_width=4e-3, lower_height=H,
                                       upper_height=H, lower_eps_r=3.6, upper_eps_r=3.6, **BOX
                                       ).analyze(**{k: v/2 for k, v in MESH.items()})
    z, eps = hammerstad_jensen(.3e-3, 2*H, 3.6)
    errors = [abs(wide.z0/z-1), abs(fine.z0/z-1)]
    record_property('closed_z0_refinement', json.dumps(dict(z0=[wide.z0, fine.z0], relative=errors,
                                                            fine_eps_eff=abs(fine.eps_eff/eps-1))))
    assert errors[1] < errors[0] and errors[1] <= 5e-3 and abs(fine.eps_eff/eps-1) <= 3e-3
