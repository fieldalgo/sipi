# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Dual stripline: three dielectric layers, independent and closed-form checks."""
from dataclasses import replace
import json

import numpy as np
import pytest
from scipy.special import ellipk, ellipkm1

from sipi import (CrossSection, CrossSectionDocument, ImpedanceDesignDocument,
                  coupled_dual_stripline, dual_stripline, layered_stripline)
from sipi.constants import epsilon_0, mu_0
from sipi.execution import normalize_saved
from sipi.study import ImpedanceStudyDocument
from sipi.template_document import TemplateSectionDocument
from sipi.templates import box_rule, coupled_layered_stripline, coupled_stripline, offset_stripline
from crosscheck import require_tool

PARAMS = dict(width=.15e-3, lower_height=.2e-3, middle_height=.15e-3, upper_height=.25e-3,
              lower_eps_r=3.5, middle_eps_r=4.2, upper_eps_r=3.8, thickness=18e-6,
              lower_tan_delta=.005, middle_tan_delta=.02, upper_tan_delta=.01)
PAIR = dict(PARAMS, gap=.15e-3)
MESH = dict(edge_size=5e-6, far_size=.1e-3, grade=.2)


def errors(actual, reference, keys=('C', 'C_loss', 'C0')):
    return {k: float(np.max(abs(getattr(actual, k)-getattr(reference, k))) /
                     np.max(abs(getattr(reference, k)))) for k in keys}


def test_geometry_materials_and_json_roundtrip():
    s = dual_stripline(**PARAMS)
    (trace,) = s.traces
    assert [l.name for l in s.layers] == ['lower', 'middle', 'upper']
    assert [(l.thickness, l.eps_r, l.tan_delta) for l in s.layers] == [
        (.2e-3, 3.5, .005), (.15e-3, 4.2, .02), (.25e-3, 3.8, .01)]
    assert (trace.name, trace.x, trace.width, trace.y, trace.thickness) == ('signal', 0., .15e-3, .2e-3, 18e-6)
    assert s.bottom == s.top == 'ground' and s.sides == 'open'
    assert s.width == pytest.approx(12*.6e-3, rel=1e-15)
    pair = coupled_dual_stripline(**PAIR)
    left, right = pair.traces
    assert (left.name, right.name) == ('positive', 'negative')
    assert right.x0-left.x1 == pytest.approx(.15e-3, rel=1e-12)
    assert left.y == right.y == .2e-3 and pair.layers == s.layers
    assert pair.width == pytest.approx(12*.6e-3, rel=1e-15) == s.width
    for section in (s, pair):
        doc = CrossSectionDocument(section, mesh=MESH)
        assert CrossSectionDocument.loads(doc.dumps()).dumps() == doc.dumps()


def test_stripline_family_box_is_the_same_under_both_rules():
    for factory, p in ((dual_stripline, PARAMS), (coupled_dual_stripline, PAIR)):
        with box_rule('v1'):
            v1 = factory(**p)
        with box_rule('v2'):
            v2 = factory(**p)
        assert CrossSectionDocument(v1).dumps() == CrossSectionDocument(v2).dumps()


@pytest.mark.parametrize('change', [
    dict(middle_height=18e-6), dict(middle_height=10e-6), dict(lower_height=0),
    dict(upper_height=-1), dict(middle_height=float('nan')), dict(middle_eps_r=.5),
    dict(upper_eps_r=True), dict(middle_tan_delta=-1), dict(width=0), dict(thickness=-1),
    dict(box_width=.1e-3), dict(top_width=0),
], ids=lambda change: next(iter(change)))
def test_invalid_heights_materials_and_box_rejected(change):
    with pytest.raises((ValueError, TypeError)):
        dual_stripline(**dict(PARAMS, **change))


@pytest.mark.parametrize('change', [dict(gap=0), dict(gap=-1e-3), dict(gap=float('inf'))],
                         ids=['zero', 'negative', 'inf'])
def test_invalid_pair_gap_rejected(change):
    with pytest.raises(ValueError):
        coupled_dual_stripline(**dict(PAIR, **change))


def test_template_documents_roundtrip_under_both_schemas(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('preparation meshed'))
    for name, p in (('dual_stripline', PARAMS), ('coupled_dual_stripline', PAIR)):
        for schema in ('sipi.template-section/1', 'sipi.template-section/2'):
            doc = TemplateSectionDocument(name, p, mesh=MESH, schema=schema)
            assert normalize_saved(doc.dumps()) == doc.dumps()
            assert TemplateSectionDocument.loads(doc.dumps()).dumps() == doc.dumps()
        v2 = TemplateSectionDocument(name, p, mesh=MESH)
        assert v2.parameters['box_width'] == v2.cross_section.section.width


def test_study_and_goal_documents_accept_the_pair_quantities(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('preparation meshed'))
    sampling = dict(kind='sweep', count=2, variables=[dict(name='middle_height', lower=.14e-3, upper=.16e-3)])
    single = ImpedanceStudyDocument('dual_stripline', PARAMS, quantity='z0', mesh=MESH, sampling=sampling)
    assert ImpedanceStudyDocument.loads(single.dumps()).dumps() == single.dumps()
    rows = single.sample_parameters()
    assert [r['middle_height'] for r in rows] == [.14e-3, .16e-3]
    for quantity in ('z_diff', 'z_diff_forward'):
        pair = ImpedanceStudyDocument('coupled_dual_stripline', PAIR, quantity=quantity,
                                      mesh=MESH, sampling=sampling)
        assert ImpedanceStudyDocument.loads(pair.dumps()).dumps() == pair.dumps()
    with pytest.raises(ValueError, match='quantity'):
        ImpedanceStudyDocument('coupled_dual_stripline', PAIR, quantity='z0', mesh=MESH, sampling=sampling)
    heights = dict(kind='sweep', count=2, variables=[dict(name='lower_height', lower=.19e-3, upper=.21e-3)])
    with pytest.raises(ValueError, match='fixed plane spacing'):
        ImpedanceStudyDocument('dual_stripline', PARAMS, quantity='z0', mesh=MESH, sampling=heights,
                               fixed_plane_spacing_m=.6e-3)
    goal = ImpedanceDesignDocument('dual_stripline', PARAMS, mesh=MESH, variable='width',
                                   bounds=[.1e-3, .25e-3], target=50.)
    assert ImpedanceDesignDocument.loads(goal.dumps()).dumps() == goal.dumps()


def test_homogeneous_centred_strip_matches_cohn_with_refinement(record_property):
    # Independent zero-thickness conformal map (Cohn); the interface inside the
    # upper half must not change the homogeneous result.
    w, b, er = .5e-3, 1e-3, 4.
    k = 1/np.cosh(np.pi*w/(2*b))
    exact = np.sqrt(mu_0/epsilon_0)/(4*np.sqrt(er))*ellipk(k*k)/ellipkm1(k*k)
    values = []
    for s in (1, 2, 4):
        mesh = dict(edge_size=8e-6/s**2, grade=.3/s, far_size=b/(4*s))
        line = dual_stripline(width=w, lower_height=b/2, middle_height=.2e-3, upper_height=.3e-3,
                              lower_eps_r=er, middle_eps_r=er, upper_eps_r=er,
                              box_width=12*b).analyze(**mesh)
        assert line.eps_eff == pytest.approx(er, rel=1e-12)
        values.append(line.z0)
    rel = np.abs(np.asarray(values)/exact-1)
    record_property('cohn', json.dumps(dict(exact_ohm=exact, values_ohm=values, relative_errors=rel.tolist())))
    assert rel[-1] <= .005 and rel[0] > rel[1] > rel[2]


def test_equal_upper_materials_match_the_two_layer_stripline(record_property):
    merged = dict(PARAMS, upper_eps_r=PARAMS['middle_eps_r'], upper_tan_delta=PARAMS['middle_tan_delta'])
    two = dict(width=PARAMS['width'], lower_height=PARAMS['lower_height'],
               upper_height=PARAMS['middle_height']+PARAMS['upper_height'],
               lower_eps_r=PARAMS['lower_eps_r'], upper_eps_r=PARAMS['middle_eps_r'],
               thickness=PARAMS['thickness'], lower_tan_delta=PARAMS['lower_tan_delta'],
               upper_tan_delta=PARAMS['middle_tan_delta'])
    single = errors(dual_stripline(**merged).analyze(**MESH), layered_stripline(**two).analyze(**MESH))
    pair = errors(coupled_dual_stripline(**dict(merged, gap=PAIR['gap'])).analyze(**MESH),
                  coupled_layered_stripline(**dict(two, gap=PAIR['gap'])).analyze(**MESH))
    record_property('two_layer_limit', json.dumps(dict(single=single, pair=pair)))
    assert max(single.values()) <= 1e-3 and max(pair.values()) <= 1e-3


def test_homogeneous_stack_matches_offset_stripline(record_property):
    same = dict(PARAMS, lower_eps_r=4., middle_eps_r=4., upper_eps_r=4.,
                lower_tan_delta=.02, middle_tan_delta=.02, upper_tan_delta=.02)
    plain = dict(width=PARAMS['width'], plane_spacing=.6e-3, trace_height=PARAMS['lower_height'],
                 eps_r=4., thickness=PARAMS['thickness'], tan_delta=.02)
    single = errors(dual_stripline(**same).analyze(**MESH), offset_stripline(**plain).analyze(**MESH))
    pair = errors(coupled_dual_stripline(**dict(same, gap=PAIR['gap'])).analyze(**MESH),
                  coupled_stripline(**dict(plain, gap=PAIR['gap'])).analyze(**MESH))
    record_property('homogeneous_limit', json.dumps(dict(single=single, pair=pair)))
    assert max(single.values()) <= 1e-3 and max(pair.values()) <= 1e-3


@pytest.fixture(scope='module')
def pair_field():
    return coupled_dual_stripline(**PAIR).mesh(**MESH)


def test_independent_three_region_assembly(pair_field, record_property):
    field = pair_field
    line = field.line_parameters()
    sk = require_tool('scikit-fem')
    from skfem.helpers import dot, grad
    basis = sk.Basis(sk.MeshTri(field.mesh.nodes.T, field.mesh.triangles.T), sk.ElementTriP1())

    @sk.BilinearForm(dtype=complex)
    def form(u, v, w):
        return w.eps*dot(grad(u), grad(v))
    y = field.mesh.nodes[field.mesh.triangles].mean(axis=1)[:, 1]
    # Materials from independently prescribed physical heights.
    eps = np.select([y < .2e-3, y < .35e-3], [3.5*(1-.005j), 4.2*(1-.02j)], 3.8*(1-.01j))
    np.testing.assert_array_equal(field.eps_r, eps.real)
    np.testing.assert_allclose(field.tan_delta, -eps.imag/eps.real, rtol=1e-15)
    fixed = np.unique(np.concatenate([field.ground, *field.signals.values()]))
    matrices = []
    for coeff in (eps, np.ones_like(eps)):
        k = sk.asm(form, basis, eps=coeff[:, None])
        columns = []
        for nodes in field.signals.values():
            v = np.zeros(basis.N, complex)
            v[nodes] = 1.
            columns.append(sk.solve(*sk.condense(k, np.zeros(basis.N, complex), x=v, D=fixed)))
        u = np.array(columns).T
        matrices.append(epsilon_0*(u.T@(k@u)))
    rel = [float(np.max(abs(a-b))/np.max(abs(b))) for a, b in (
        (line.C, matrices[0].real), (line.C_loss, -matrices[0].imag), (line.C0, matrices[1].real))]
    record_property('independent_normalized_errors', str(rel))
    assert max(rel) <= 1e-10


def test_pair_symmetry_bounds_and_material_invariants(pair_field):
    line = pair_field.line_parameters()
    for key in ('C', 'C0', 'C_loss', 'L'):
        m = getattr(line, key)
        np.testing.assert_allclose(m, m.T, rtol=1e-12, atol=0)
        assert np.linalg.eigvalsh(m).min() > 0
    modes = line.even_odd()
    for mode in ('even', 'odd'):
        assert 3.5 < modes['eps_eff_'+mode] < 4.2
    assert line.z_diff_forward == pytest.approx(modes['z_diff'], rel=1e-2)
    uniform = replace(pair_field, eps_r=np.full_like(pair_field.eps_r, 4.),
                      tan_delta=np.full_like(pair_field.tan_delta, .02)).line_parameters()
    np.testing.assert_allclose(uniform.C, 4*uniform.C0, rtol=1e-13, atol=0)
    np.testing.assert_allclose(uniform.C_loss, .02*uniform.C, rtol=1e-13, atol=0)
