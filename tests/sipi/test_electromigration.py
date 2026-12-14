# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""sipi.electromigration: Black-equation relative indicator.

G1 the ratio of two conditions against an independent 50-digit decimal evaluation.
G2 unit, sign and monotonicity invariants.
G3 closed-form trace and via current densities.
G4 uniform strip plane: element J and r against I / (W t).
G5 nodal temperature mapped to elements: a linear field is exact at centroids.
G6 the smallest r of an L-shaped plane sits at the re-entrant corner.
G7 mesh convergence of the area-weighted quantities on the L-shaped plane: meshes
   (edge_size, far_size) = (h, h), h = 0.667, 0.333, 0.167 mm. The relative change of the
   area-mean rate from h/2 to h/4 is at most 1 %, of the 10 % area quantile at most 2 %,
   each no larger than the change from h to h/2. Both are relative to the finer mesh.
G8 refused inputs (degrees Celsius, joules, negative exponent, ...).
Area weighting of mean_relative_rate and area_quantile on an uneven mesh.
"""

from decimal import Decimal, getcontext
import itertools
from types import SimpleNamespace

import numpy as np
import pytest

from sipi import PowerPlane, Sink, Source, edge, rectangle_outline
from sipi.electromigration import (BOLTZMANN_EV, BlackParameters, ReferenceCondition,
                                   plane_electromigration, relative_mttf, trace_current_density,
                                   via_barrel_current_density)

T_CU = 35e-6
SOURCE = "test values"


def _decimal_ratio(j1, j2, t1, t2, n, ea):
    """(J1/J2)^(-n) exp(Ea/k (1/T1 - 1/T2)) in 50-digit decimal arithmetic."""
    getcontext().prec = 50
    D = lambda x: Decimal(repr(float(x)))  # noqa: E731
    k = Decimal("1.380649e-23") / Decimal("1.602176634e-19")  # eV/K, exact SI definitions
    log_ratio = -D(n) * (D(j1) / D(j2)).ln() + D(ea) / k * (1 / D(t1) - 1 / D(t2))
    return float(log_ratio.exp())


def test_boltzmann_constant():
    getcontext().prec = 50
    exact = Decimal("1.380649e-23") / Decimal("1.602176634e-19")
    assert abs(Decimal(BOLTZMANN_EV) - exact) / exact <= Decimal("1e-15")


G1_GRID = list(itertools.product((1.0, 2.0, 3.5), (0.5, 0.9, 1.2), (0.1, 1.0, 3.0, 1e3),
                                 (250.0, 300.0, 358.15, 450.0), (300.0, 373.15)))


def test_g1_ratio_against_decimal():
    worst = 0.0
    j_ref = 2.0e9
    for n, ea, jr, t, t_ref in G1_GRID:
        p = BlackParameters(n, ea, SOURCE)
        ref = ReferenceCondition(j_ref, t_ref)
        got = relative_mttf(jr * j_ref, t, p, ref)
        want = _decimal_ratio(jr * j_ref, j_ref, t, t_ref, n, ea)
        worst = max(worst, abs(got - want) / want)
    assert worst <= 1e-12, worst


def test_g2_units_sign_monotonic():
    p = BlackParameters(2.0, 0.9, SOURCE)
    ref = ReferenceCondition(1.0e9, 330.0)
    j = np.array([1e7, 3e8, 1e9, 4e9, 2e10])
    t = np.array([260.0, 300.0, 330.0, 360.0, 420.0])
    r_si = relative_mttf(j, t[2], p, ref)
    # A/cm^2: both J and J_ref divided by 1e4
    r_cm = relative_mttf(j / 1e4, t[2], p, ReferenceCondition(1.0e9 / 1e4, 330.0))
    np.testing.assert_allclose(r_cm, r_si, rtol=1e-14, atol=0)
    np.testing.assert_array_equal(relative_mttf(-j, t[2], p, ref), r_si)
    assert np.all(np.diff(r_si) < 0)  # more current, shorter life
    assert np.all(np.diff(relative_mttf(1e9, t, p, ref)) < 0)  # hotter, shorter life
    assert relative_mttf(1.0e9, 330.0, p, ref) == 1.0
    assert relative_mttf(0.0, 330.0, p, ref) == np.inf


def test_g3_closed_form_current_densities():
    i = 1.7
    assert trace_current_density(i, 0.2e-3, 35e-6) == pytest.approx(i / (0.2e-3 * 35e-6), rel=1e-14)
    assert trace_current_density(-i, 0.2e-3, 35e-6) == trace_current_density(i, 0.2e-3, 35e-6)
    drill, plating = 0.3e-3, 25e-6
    r_out, r_in = drill / 2, drill / 2 - plating
    want = i / (np.pi * (r_out ** 2 - r_in ** 2))
    assert via_barrel_current_density(i, drill, plating) == pytest.approx(want, rel=1e-14)
    filled = i / (np.pi * r_out ** 2)
    assert via_barrel_current_density(i, drill, drill) == pytest.approx(filled, rel=1e-14)
    assert via_barrel_current_density(i, drill, drill / 2) == pytest.approx(filled, rel=1e-14)


def _strip(current=2.0, length=10e-3, width=2e-3):
    plane = PowerPlane(rectangle_outline(0, 0, length, width), T_CU,
                       sources=[Source("vrm", edge((0, 0), (0, width)), 1.0)],
                       sinks=[Sink("load", edge((length, 0), (length, width)), current)])
    return plane.solve(), current / (width * T_CU)


def test_g4_uniform_strip():
    result, j_theory = _strip()
    p = BlackParameters(2.0, 0.9, SOURCE)
    ref = ReferenceCondition(1.0e9, 300.0)
    em = plane_electromigration(result, p, ref, temperature=358.15)
    np.testing.assert_allclose(em.current_density, j_theory, rtol=1e-9, atol=0)
    want = _decimal_ratio(j_theory, 1.0e9, 358.15, 300.0, 2.0, 0.9)
    np.testing.assert_allclose(em.relative_mttf, want, rtol=1e-9, atol=0)
    np.testing.assert_allclose(em.relative_rate * em.relative_mttf, 1.0, rtol=1e-15)
    assert em.area.sum() == pytest.approx(10e-3 * 2e-3, rel=1e-12)


def test_g5_nodal_temperature_mapping():
    result, _ = _strip()
    p = BlackParameters(2.0, 0.9, SOURCE)
    ref = ReferenceCondition(1.0e9, 300.0)
    nodes = result.mesh.nodes
    t_nodes = 300.0 + 2000.0 * nodes[:, 0]
    em = plane_electromigration(result, p, ref, temperature=t_nodes)
    centroid_t = 300.0 + 2000.0 * em.centroid[:, 0]
    np.testing.assert_allclose(em.temperature, centroid_t, rtol=1e-12, atol=0)
    want = np.array([_decimal_ratio(j, 1.0e9, t, 300.0, 2.0, 0.9)
                     for j, t in zip(em.current_density, centroid_t)])
    np.testing.assert_allclose(em.relative_mttf, want, rtol=1e-12, atol=0)
    scalar = plane_electromigration(result, p, ref, temperature=330.0)
    constant = plane_electromigration(result, p, ref, temperature=np.full(len(nodes), 330.0))
    np.testing.assert_array_equal(scalar.relative_mttf, constant.relative_mttf)
    per_element = plane_electromigration(result, p, ref, temperature=em.temperature,
                                         temperature_at="elements")
    np.testing.assert_array_equal(per_element.relative_mttf, em.relative_mttf)


MM = 1e-3
L_CURRENT = 5.0
L_OUTLINE = [(0, 0), (20 * MM, 0), (20 * MM, 10 * MM), (10 * MM, 10 * MM), (10 * MM, 20 * MM), (0, 20 * MM)]
L_CORNER = (10 * MM, 10 * MM)
H0 = 20 * MM / 30  # the plane's default far_size for this outline


def _l_plane(h):
    plane = PowerPlane(L_OUTLINE, T_CU,
                       sources=[Source("vrm", edge((20 * MM, 0), (20 * MM, 10 * MM)), 1.0)],
                       sinks=[Sink("load", edge((10 * MM, 20 * MM), (0, 20 * MM)), L_CURRENT)])
    return plane.solve(edge_size=h, far_size=h, grade=0.2)


def _l_indicator(h):
    black = BlackParameters(2.0, 0.9, SOURCE)
    reference = ReferenceCondition(L_CURRENT / (10 * MM * T_CU), 358.15)
    result = _l_plane(h)
    return result, plane_electromigration(result, black, reference, temperature=358.15)


def test_g6_worst_at_reentrant_corner():
    result, em = _l_indicator(H0)
    k = em.worst[0]
    corner = np.flatnonzero(np.all(np.isclose(result.mesh.nodes, L_CORNER, rtol=0, atol=1e-12), axis=1))
    assert len(corner) == 1
    assert corner[0] in result.mesh.triangles[k]


@pytest.mark.slow
def test_g7_area_quantities_converge():
    m, q10 = [], []
    for h in (H0, H0 / 2, H0 / 4):
        _, em = _l_indicator(h)
        m.append(em.mean_relative_rate)
        q10.append(em.area_quantile(0.10))
    for values, limit in ((m, 0.01), (q10, 0.02)):
        coarse = abs(values[1] - values[0]) / abs(values[1])
        fine = abs(values[2] - values[1]) / abs(values[2])
        assert fine <= limit, (values, coarse, fine)
        assert fine <= coarse, (values, coarse, fine)


def _fake_result(nodes, triangles, density):
    mesh = SimpleNamespace(nodes=np.asarray(nodes, float), triangles=np.asarray(triangles, int))
    return SimpleNamespace(mesh=mesh, current_density=np.asarray(density, float))


def test_area_weighting():
    # one large and three small triangles: the area-weighted and the element-count means differ
    nodes = [(0, 0), (4, 0), (0, 4), (4, 4), (5, 4), (4, 5), (5, 5)]
    triangles = [(0, 1, 2), (3, 4, 5), (4, 6, 5), (3, 4, 6)]
    density = [(1e9, 0), (3e9, 0), (0, 2e9), (1.5e9, 0)]
    p = BlackParameters(2.0, 0.9, SOURCE)
    ref = ReferenceCondition(1e9, 300.0)
    em = plane_electromigration(_fake_result(nodes, triangles, density), p, ref, temperature=300.0)
    area = np.array([8.0, 0.5, 0.5, 0.5])
    np.testing.assert_allclose(em.area, area, rtol=1e-15)
    s = (np.hypot(*np.asarray(density, float).T) / 1e9) ** 2
    want = float(np.sum(s * area) / np.sum(area))
    assert em.mean_relative_rate == pytest.approx(want, rel=1e-14)
    assert abs(em.mean_relative_rate - s.mean()) > 0.1 * s.mean()
    # r sorted: 1/9 (0.5), 1/4 (0.5), 1/2.25 (0.5), 1 (8); cumulative area 0.5, 1, 1.5, 9.5
    assert em.area_quantile(0.05) == pytest.approx(1 / 9)
    assert em.area_quantile(0.10) == pytest.approx(1 / 4)
    assert em.area_quantile(0.15) == pytest.approx(1 / 2.25)
    assert em.area_quantile(0.5) == pytest.approx(1.0)
    assert em.worst[0] == 1 and em.worst[2] == pytest.approx(1 / 9)
    assert [k for k, _, _ in em.ranking(2)] == [1, 2]


@pytest.mark.parametrize("n, ea, src, match", [
    (-2.0, 0.9, SOURCE, "current_exponent"),
    (0.0, 0.9, SOURCE, "current_exponent"),
    (11.0, 0.9, SOURCE, "current_exponent"),
    (float("nan"), 0.9, SOURCE, "finite"),
    (2.0, 1.44e-19, SOURCE, "joules"),
    (2.0, 900.0, SOURCE, "eV"),
    (2.0, 0.01, SOURCE, "eV"),
    (2.0, 0.9, "", "source"),
    (2.0, 0.9, "   ", "source"),
], ids=["n-negative", "n-zero", "n-large", "n-nan", "ea-joule", "ea-mev", "ea-small",
        "source-empty", "source-blank"])
def test_g8_refused_parameters(n, ea, src, match):
    with pytest.raises(ValueError, match=match):
        BlackParameters(n, ea, src)


@pytest.mark.parametrize("j_ref, t_ref, match", [
    (1e9, 85.0, "Celsius"), (1e9, 25.0, "kelvin"), (1e9, 1500.0, "kelvin"),
    (0.0, 300.0, "> 0"), (-1e9, 300.0, "> 0"), (float("inf"), 300.0, "finite"),
], ids=["tref-85C", "tref-25C", "tref-hot", "jref-zero", "jref-negative", "jref-inf"])
def test_g8_refused_reference(j_ref, t_ref, match):
    with pytest.raises(ValueError, match=match):
        ReferenceCondition(j_ref, t_ref)


def test_g8_refused_fields():
    p = BlackParameters(2.0, 0.9, SOURCE)
    ref = ReferenceCondition(1e9, 300.0)
    with pytest.raises(ValueError, match="Celsius"):
        relative_mttf(1e9, 85.0, p, ref)
    with pytest.raises(ValueError, match="Celsius"):
        relative_mttf(1e9, np.array([300.0, 105.0]), p, ref)
    with pytest.raises(ValueError, match="finite"):
        relative_mttf(np.nan, 300.0, p, ref)
    with pytest.raises(TypeError):
        relative_mttf(1e9, 300.0, (2.0, 0.9), ref)
    result, _ = _strip()
    with pytest.raises(ValueError, match="Celsius"):
        plane_electromigration(result, p, ref, temperature=85.0)
    with pytest.raises(ValueError, match="Celsius"):
        plane_electromigration(result, p, ref, temperature=np.full(len(result.mesh.nodes), 85.0))
    with pytest.raises(ValueError, match="values"):
        plane_electromigration(result, p, ref, temperature=np.full(7, 300.0))
    with pytest.raises(ValueError, match="temperature_at"):
        plane_electromigration(result, p, ref, temperature=300.0, temperature_at="faces")
    with pytest.raises(ValueError, match="> 0"):
        trace_current_density(1.0, 0.0, 35e-6)
    with pytest.raises(ValueError, match="> 0"):
        via_barrel_current_density(1.0, 0.3e-3, -25e-6)
    with pytest.raises(ValueError, match="finite"):
        via_barrel_current_density(np.inf, 0.3e-3, 25e-6)
    with pytest.raises(ValueError, match="q"):
        plane_electromigration(result, p, ref, temperature=300.0).area_quantile(0.0)


def test_ambiguous_temperature_placement():
    # 4 nodes, 4 triangles: the length alone cannot say where the values belong
    nodes = [(0, 0), (1, 0), (0, 1), (1, 1)]
    triangles = [(0, 1, 2), (1, 3, 2), (0, 1, 3), (0, 3, 2)]
    fake = _fake_result(nodes, triangles, [(1e9, 0)] * 4)
    p = BlackParameters(2.0, 0.9, SOURCE)
    ref = ReferenceCondition(1e9, 300.0)
    t = np.array([300.0, 310.0, 320.0, 330.0])
    with pytest.raises(ValueError, match="temperature_at"):
        plane_electromigration(fake, p, ref, temperature=t)
    nodal = plane_electromigration(fake, p, ref, temperature=t, temperature_at="nodes")
    np.testing.assert_allclose(nodal.temperature, t[np.asarray(triangles)].mean(axis=1))
    elem = plane_electromigration(fake, p, ref, temperature=t, temperature_at="elements")
    np.testing.assert_array_equal(elem.temperature, t)
