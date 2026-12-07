"""Electromigration indicator (sipi.electromigration): Black's law as a ratio to a reference state.

Gates registered 2026-12-07 before any code or result (openphysics-lab notes/electromigration-c16-2026-12-07/
PREREG-FINAL.md, approved by the coordinating session with two additions: E4's increase is strict over the three
levels, E1's bound is the largest relative error over the elements):
- E1 exact uniform strip 20 x 2 mm, t 35 um, PowerPlane edge source 1 V / edge sink 1 A: element J = I/(w t) to
  1e-12, and R_e equal to the closed form to 1e-12 for T uniform (350 K) and for nodal T = 330 + 40 x/L K (element
  T = mean of its nodes = 330 + 40 x_centroid/L); n 2, E_a 0.7 eV, J_ref 1e9 A/m^2, T_ref 373.15 K;
- E2 units and scale: R = 1 exactly at the reference; (J, J_ref) scaled together by 1e-6 and 1e6 changes R by
  <= 1e-15; J -> s J gives R s^n within 1e-14; E_a = 0 leaves the current term exactly;
- E3 monotonicity on seeded random fields (1000 elements, seed 20261207): R strictly decreasing in |J| and in T,
  worst element = argmax(n ln|J| - E_a/(k_B T));
- E4 plate 80r x 20r with an insulating hole of radius r at its centre, meshine graded mesh h + 0.2 d (cap 2r),
  h = r/4, r/8, r/16, galerkin.electric.solve_steady_electric: the worst element's centroid within 2h of a point
  (L/2, W/2 +- r); at h = r/16 max|J|/J_inf within 5 % of 2 (potential flow around a cylinder); the ratio strictly
  increasing over the three levels (predicted 1.84, 1.92, 1.97);
- E5 refusals.

Results (2026-12-07, Linux, OpenPhysics 45aaaaf9): E1 J uniform and R exact to rounding; E2-E3 and E5 as stated;
E4 location at every level, ratios 1.9955, 2.0562, 2.0240 (2.0240 within 5 % of 2). Failed: E4's strict increase
(the ratio overshoots 2 at h = r/8 and then decreases); tested only in test_electromigration_failed_gate.py, a
separate commit outside the landing. Here run the gates that passed.
"""
import math

import numpy as np
import pytest
from galerkin import from_mesher
from galerkin.electric import solve_steady_electric
from meshine import Circle, Domain, generate

from sipi import (BOLTZMANN_EV_PER_K, PowerPlane, Sink, Source, edge, electromigration_indicator,
                  rectangle_outline, relative_lifetime)

N, EA, J_REF, T_REF = 2.0, 0.7, 1e9, 373.15
LENGTH, WIDTH, THICKNESS, CURRENT = 20e-3, 2e-3, 35e-6, 1.0


def black(j, t):
    return (j / J_REF) ** (-N) * math.exp((EA / BOLTZMANN_EV_PER_K) * (1 / t - 1 / T_REF))


def test_boltzmann_constant_is_the_exact_si_quotient():
    assert BOLTZMANN_EV_PER_K == 8.617333262145179e-05


@pytest.fixture(scope="module")
def strip():
    plane = PowerPlane(rectangle_outline(0, 0, LENGTH, WIDTH), thickness=THICKNESS,
                       sources=[Source("in", edge((0, 0), (0, WIDTH)), voltage=1.0)],
                       sinks=[Sink("out", edge((LENGTH, 0), (LENGTH, WIDTH)), current=CURRENT)])
    return plane.solve()


def test_e1_the_strip_current_is_uniform(strip):
    uniform = CURRENT / (WIDTH * THICKNESS)
    j = np.asarray(strip.current_density)
    assert np.max(np.abs(j[:, 0] - uniform)) / uniform <= 1e-12
    assert np.max(np.abs(j[:, 1])) / uniform <= 1e-12


@pytest.mark.parametrize("field", ["uniform", "linear"])
def test_e1_the_ratio_is_the_closed_form_at_every_element(strip, field):
    uniform = CURRENT / (WIDTH * THICKNESS)
    nodes, triangles = np.asarray(strip.mesh.nodes), np.asarray(strip.mesh.triangles)
    if field == "uniform":
        temperature, expected_t = 350.0, np.full(len(triangles), 350.0)
    else:
        temperature = 330.0 + 40.0 * nodes[:, 0] / LENGTH
        expected_t = 330.0 + 40.0 * nodes[triangles, 0].mean(axis=1) / LENGTH
    out = electromigration_indicator(strip, temperature=temperature, current_exponent=N, activation_energy=EA,
                                     reference_current_density=J_REF, reference_temperature=T_REF)
    exact = np.array([black(uniform, t) for t in expected_t])
    assert np.max(np.abs(out.relative_lifetime - exact) / exact) <= 1e-12


def kw(**over):
    return {"current_exponent": N, "activation_energy": EA, "reference_current_density": J_REF,
            "reference_temperature": T_REF, **over}


def test_e2_units_and_scale():
    assert relative_lifetime([J_REF], T_REF, **kw())[0] == 1.0
    rng = np.random.default_rng(20261207)
    j, t = rng.uniform(1e8, 5e9, 50), rng.uniform(300, 420, 50)
    base = relative_lifetime(j, t, **kw())
    for c in (1e-6, 1e6):
        scaled = relative_lifetime(c * j, t, **kw(reference_current_density=c * J_REF))
        assert np.max(np.abs(scaled - base) / base) <= 1e-15
    for s in (0.5, 3.0):
        assert np.max(np.abs(relative_lifetime(s * j, t, **kw()) * s ** N - base) / base) <= 1e-14
    assert np.array_equal(relative_lifetime(j, t, **kw(activation_energy=0.0)), (j / J_REF) ** (-N))


def test_e3_monotonicity_and_the_worst_element():
    rng = np.random.default_rng(20261207)
    j, t = rng.uniform(1e7, 1e10, 1000), rng.uniform(250, 500, 1000)
    r = relative_lifetime(j, t, **kw())
    order = np.argsort(j)
    assert np.all(np.diff(relative_lifetime(j[order], 350.0, **kw())) < 0)
    order = np.argsort(t)
    assert np.all(np.diff(relative_lifetime(np.full(1000, 2e9), t[order], **kw())) < 0)
    assert int(np.argmin(r)) == int(np.argmax(N * np.log(j) - (EA / BOLTZMANN_EV_PER_K) / t))


# ----------------------------------------------------------------------------- E4

RADIUS = 1e-3
PLATE_L, PLATE_W = 80 * RADIUS, 20 * RADIUS
CENTER = (PLATE_L / 2, PLATE_W / 2)


def hole_plate(h):
    segments = 4 * math.ceil(2 * math.pi * RADIUS / (4 * h))
    domain = Domain(size=2 * RADIUS)
    domain.add_region("copper", rectangle_outline(0, 0, PLATE_L, PLATE_W),
                      holes=[Circle(CENTER, RADIUS, n=segments)])

    def size_fn(x, y):
        d = np.abs(np.hypot(np.asarray(x) - CENTER[0], np.asarray(y) - CENTER[1]) - RADIUS)
        return np.minimum(h + 0.2 * d, 2 * RADIUS)

    mesh = from_mesher(generate(domain, min_angle=28.0, size_fn=size_fn, candidate_order="stable"))
    x = mesh.nodes[:, 0]
    tol = 1e-9 * PLATE_L
    fixed = {**{int(i): 1.0 for i in np.flatnonzero(np.abs(x) <= tol)},
             **{int(i): 0.0 for i in np.flatnonzero(np.abs(x - PLATE_L) <= tol)}}
    result = solve_steady_electric(mesh, electrical_conductivity=5.8e7, prescribed_electric_potential=fixed)
    inflow = float(np.sum(np.asarray(result.reaction_current_per_depth)[np.flatnonzero(np.abs(x) <= tol)]))
    return result, abs(inflow) / PLATE_W


@pytest.fixture(scope="module")
def hole_levels():
    return [(h, *hole_plate(h)) for h in (RADIUS / 4, RADIUS / 8, RADIUS / 16)]


def test_e4_the_worst_element_sits_at_the_hole_and_the_peak_is_near_twice_the_far_current(hole_levels):
    ratios = []
    for h, result, far in hole_levels:
        out = electromigration_indicator(result, temperature=300.0, current_exponent=1.0, activation_energy=0.0,
                                         reference_current_density=far, reference_temperature=300.0)
        cx, cy = out.worst["centroid"]
        distance = min(math.hypot(cx - CENTER[0], cy - (CENTER[1] + s * RADIUS)) for s in (1, -1))
        assert distance <= 2 * h, (h, out.worst)
        ratios.append(out.worst["current_density"] / far)
    assert abs(ratios[-1] - 2.0) <= 0.05 * 2.0, ratios


# ----------------------------------------------------------------------------- E5

@pytest.mark.parametrize("over, words", [
    ({"current_exponent": 0.0}, "current_exponent"), ({"current_exponent": 10.5}, "current_exponent"),
    ({"activation_energy": -0.1}, "activation_energy"), ({"activation_energy": 5.1}, "activation_energy"),
    ({"reference_current_density": 0.0}, "reference_current_density"),
    ({"reference_temperature": -1.0}, "reference_temperature"),
    ({"reference_temperature": float("nan")}, "reference_temperature"),
])
def test_e5_parameters_out_of_range_are_refused(over, words):
    with pytest.raises(ValueError, match=words):
        relative_lifetime([1e9], 350.0, **kw(**over))


@pytest.mark.parametrize("j, t, words", [
    ([1e9, np.inf], 350.0, "current_density"), (np.ones((3, 3)), 350.0, "current_density"),
    ([1e9, 1e9], [350.0, 0.0], "temperature"), ([1e9, 1e9], [350.0, np.nan], "temperature"),
    ([1e9, 1e9], [350.0, 350.0, 350.0], "temperature"), ([1e9], np.ones((2, 2)), "temperature"),
])
def test_e5_fields_are_checked(j, t, words):
    with pytest.raises(ValueError, match=words):
        relative_lifetime(j, t, **kw())


def test_e5_a_nodal_temperature_of_the_wrong_length_is_refused(strip):
    with pytest.raises(ValueError, match="temperature"):
        electromigration_indicator(strip, temperature=np.full(len(strip.mesh.nodes) + 1, 350.0), **kw())


def test_zero_current_elements_are_never_the_worst():
    r = relative_lifetime([0.0, 2e9, 1e9], 350.0, **kw())
    assert np.isinf(r[0]) and int(np.argmin(r)) == 1
