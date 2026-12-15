# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""sipi.plane_thermal: PowerPlane with Joule heating and conductivity(T) feedback.

Closed forms on a strip of length L and width w with a source edge at x = 0 and a
sink edge drawing I at x = L. The current density J = I / (w t) does not depend on
the temperature (sigma varies along x only), so with theta = T - T_a,
a = alpha rho0 J^2 t and c = rho0 J^2 t (1 + alpha (T_a - T0)):

    -k t theta'' + (h - a) theta = c.

G1  both contacts held at T_a: cosh (h > a) or cos (h < a) profile; meshes
    edge_size = far_size = 0.5, 0.25, 0.125 mm. On the finest mesh the largest nodal
    error is at most 1e-3 of the peak rise and the drop error at most 1e-4; the
    observed order between neighbouring meshes is at least 1.5.
G2  insulated contacts: uniform theta = c / (h - a) for q = a / h = 0.1, 0.5,
    nodes within 1e-8 of the rise, drop within 1e-8. (q = 0.9 was also planned; its
    steady temperature is above the accepted range, see the post hoc tests.)
G3  fixed-point rate: uniform case (q = 0.5) 1 - omega (1 - q) within 1e-6 (iterations 1-3);
    fixed-contact case of G1 (b) within 1 % of 1 - (1 - q1), q1 = a / (h + k t pi^2 / L^2)
    (iterations 4-6).
G4  q = 1.2: PlaneThermalConvergenceError and no result.
G5  alpha = 0: the electric solution of thermal=None within 1e-12; the temperature
    of one linear heat solve within 1e-12.
G6  thermal=None: SHA-256 of the result arrays equal to sipi main before this
    change (defined only with SIPI_PLANE_THERMAL_BASELINE=1, in the recorded
    environment); G6' in every run: no thermal argument and thermal=None agree bit for bit.
G7  energy: Joule heat = area cooling + fixed-contact heat within 1e-9; the
    terminal power sum(V I) equals the Joule loss within 1e-9.
G8  the result's nodal temperature feeds plane_electromigration bit for bit.
G9  refused inputs.
"""

import hashlib
import math
import os

import numpy as np
import pytest
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

from galerkin.kernels import assemble_load, assemble_mass, assemble_stiffness
from sipi import COPPER_CONDUCTIVITY, PowerPlane, Sink, Source, circle, edge, rectangle_outline
from sipi.electromigration import BlackParameters, ReferenceCondition, plane_electromigration, relative_mttf
from sipi.plane_thermal import PlaneThermal, PlaneThermalConvergenceError

MM = 1e-3
T_CU = 35e-6
W = 2 * MM
SIGMA0 = COPPER_CONDUCTIVITY
RHO0 = 1.0 / SIGMA0
ALPHA = 3.93e-3
T0 = 293.15
K_CU = 390.0
T_AMB = 298.15


def _strip(length, current, thermal):
    return PowerPlane(rectangle_outline(0, 0, length, W), T_CU,
                      sources=[Source("in", edge((0, 0), (0, W)), 0.0)],
                      sinks=[Sink("out", edge((length, 0), (length, W)), current)], thermal=thermal)


def _l_plate(thermal=None):
    vertices = np.array([[0, 0], [20, 0], [20, 10], [10, 10], [10, 20], [0, 20]]) * MM
    return PowerPlane(vertices, T_CU, sources=[Source("in", edge((20 * MM, 0), (20 * MM, 10 * MM)), 1.0)],
                      sinks=[Sink("out", edge((10 * MM, 20 * MM), (0, 20 * MM)), 5.0)], thermal=thermal)


L_MESH = dict(edge_size=20 * MM / 30, far_size=20 * MM / 30, grade=0.2)


def _strip_constants(current, h):
    j = current / (W * T_CU)
    a = ALPHA * RHO0 * j * j * T_CU
    c = RHO0 * j * j * T_CU * (1 + ALPHA * (T_AMB - T0))
    return j, a, c


def _fixed_ends(length, current, h):
    """theta(x) and the drop for both contacts at T_a."""
    j, a, c = _strip_constants(current, h)
    kt = K_CU * T_CU
    m2 = (h - a) / kt
    half = length / 2
    if m2 > 0:
        m = math.sqrt(m2)
        theta = lambda x: c / (h - a) * (1 - np.cosh(m * (x - half)) / math.cosh(m * half))  # noqa: E731
        integral = c / (h - a) * (length - 2 * math.sinh(m * half) / (m * math.cosh(m * half)))
    else:
        mu = math.sqrt(-m2)
        assert mu * length < math.pi
        theta = lambda x: c / (a - h) * (np.cos(mu * (x - half)) / math.cos(mu * half) - 1)  # noqa: E731
        integral = c / (a - h) * (2 * math.sin(mu * half) / (mu * math.cos(mu * half)) - length)
    drop = j * RHO0 * ((1 + ALPHA * (T_AMB - T0)) * length + ALPHA * integral)
    return theta, drop, a


def _model(h, **options):
    return PlaneThermal(h, T_AMB, K_CU, temperature_coefficient=options.pop("alpha", ALPHA),
                        reference_temperature=T0, **options)


# --- G1 ---------------------------------------------------------------------------------------------

G1_CASES = {"a_cosh": (60 * MM, 3.0, 15.0), "b_cos": (60 * MM, 6.0, 0.0)}
G1_SIZES = (0.5 * MM, 0.25 * MM, 0.125 * MM)


def _g1_errors(case, size):
    length, current, h = G1_CASES[case]
    theta, drop, _ = _fixed_ends(length, current, h)
    model = _model(h, terminal_temperatures={"in": T_AMB, "out": T_AMB}, tolerance=1e-10)
    r = _strip(length, current, model).solve(edge_size=size, far_size=size, grade=0.0)
    exact = T_AMB + theta(r.mesh.nodes[:, 0])
    peak = float(theta(np.array([length / 2]))[0])
    return (float(np.max(np.abs(r.temperature - exact))) / peak, abs(r.drop("out") - drop) / drop,
            r.thermal.iterations)


@pytest.mark.parametrize("case", sorted(G1_CASES))
def test_g1_strip_closed_form_and_order(case):
    errors = [_g1_errors(case, size) for size in G1_SIZES]
    temperature = [e[0] for e in errors]
    assert temperature[-1] <= 1e-3
    assert errors[-1][1] <= 1e-4
    for coarse, fine, hc, hf in zip(temperature, temperature[1:], G1_SIZES, G1_SIZES[1:]):
        assert math.log(coarse / fine) / math.log(hc / hf) >= 1.5


# --- G2, G3 (i) -------------------------------------------------------------------------------------

def _uniform(q, **options):
    length, current = 20 * MM, 3.0
    j, a, c = _strip_constants(current, 0.0)
    h = a / q
    r = _strip(length, current, _model(h, **options)).solve()
    rise = c / (h - a)
    drop = j * RHO0 * (1 + ALPHA * (T_AMB + rise - T0)) * length
    return r, rise, drop


@pytest.mark.parametrize("q", [0.1, 0.5])
def test_g2_uniform_plate(q):
    r, rise, drop = _uniform(q, tolerance=1e-10)
    assert np.max(np.abs(r.temperature - T_AMB - rise)) <= 1e-8 * rise
    assert abs(r.drop("out") - drop) <= 1e-8 * drop


@pytest.mark.parametrize("q, omega", [(0.5, 1.0), (0.5, 0.5)])
def test_g3_uniform_rate(q, omega):
    r, _, _ = _uniform(q, tolerance=1e-10, relaxation=omega)
    history = r.thermal.history
    expected = 1 - omega * (1 - q)
    for k in range(3):
        assert history[k + 1] / history[k] == pytest.approx(expected, rel=1e-6)


# Post hoc (written after the registered q = 0.9 rows of G2 and G3 failed). The uniform rise is
# theta = q / (1 - q) (1 / alpha + T_a - T0) whatever the current: 2335 K at q = 0.9, above the
# accepted 1000 K, so the plane is refused there, and q <= 0.73 stays inside the range. Those
# registered rows are not decidable (input outside the accepted range); these two, the refusal
# and q = 0.7, were added after the results and are not part of the registered verdict.
def test_post_hoc_uniform_q09_is_refused_above_range():
    _, a, c = _strip_constants(3.0, 0.0)
    assert T_AMB + c / (a / 0.9 - a) > 1000.0
    with pytest.raises(PlaneThermalConvergenceError, match="above that range"):
        _strip(20 * MM, 3.0, _model(a / 0.9, tolerance=1e-10)).solve()


@pytest.mark.parametrize("omega", [1.0, 0.5])
def test_post_hoc_uniform_q07(omega):
    r, rise, drop = _uniform(0.7, tolerance=1e-10, relaxation=omega, iteration_limit=300)
    assert np.max(np.abs(r.temperature - T_AMB - rise)) <= 1e-8 * rise
    assert abs(r.drop("out") - drop) <= 1e-8 * drop
    history = r.thermal.history
    for k in range(3):
        assert history[k + 1] / history[k] == pytest.approx(1 - omega * (1 - 0.7), rel=1e-6)


def test_g3_fixed_contact_rate():
    length, current, h = G1_CASES["b_cos"]
    _, _, a = _fixed_ends(length, current, h)
    q1 = a / (h + K_CU * T_CU * math.pi ** 2 / length ** 2)
    model = _model(h, terminal_temperatures={"in": T_AMB, "out": T_AMB}, tolerance=1e-10)
    history = _strip(length, current, model).solve(edge_size=0.5 * MM, far_size=0.5 * MM,
                                                   grade=0.0).thermal.history
    for k in (4, 5, 6):  # iteration k+1 against iteration k, 1-based
        assert history[k] / history[k - 1] == pytest.approx(q1, rel=1e-2)


# --- G4 ---------------------------------------------------------------------------------------------

def test_g4_runaway_raises():
    _, a, _ = _strip_constants(3.0, 0.0)
    plane = _strip(20 * MM, 3.0, _model(a / 1.2))
    with pytest.raises(PlaneThermalConvergenceError, match="runaway") as caught:
        plane.solve()
    assert caught.value.history
    assert not caught.value.last_temperature.flags.writeable


# --- G5 ---------------------------------------------------------------------------------------------

def _linear_heat(mesh, source, h):
    n = mesh.num_nodes
    cooling = assemble_mass(mesh, h)
    matrix = sp.csc_array(assemble_stiffness(mesh, K_CU * T_CU) + cooling)
    return spsolve(matrix, assemble_load(mesh, source) + cooling @ np.full(n, T_AMB))


@pytest.mark.parametrize("plate", ["strip", "l_plate"])
def test_g5_alpha_zero_matches_plain_solve(plate):
    if plate == "strip":
        hot, cold, options = _strip(20 * MM, 3.0, _model(15.0, alpha=0.0)), _strip(20 * MM, 3.0, None), {}
    else:
        hot, cold, options = _l_plate(_model(15.0, alpha=0.0)), _l_plate(), L_MESH
    r, base = hot.solve(**options), cold.solve(**options)
    assert np.max(np.abs(r.potential - base.potential)) <= 1e-12 * np.max(np.abs(base.potential))
    assert np.max(np.abs(r.current_density - base.current_density)) <= 1e-12 * np.max(
        np.abs(base.current_density))
    assert r.thermal.iterations <= 2
    source = np.sum(base.current_density ** 2, axis=1) / SIGMA0 * T_CU
    reference = _linear_heat(base.mesh, source, 15.0)
    assert np.max(np.abs(r.temperature - reference)) <= 1e-12 * np.max(np.abs(reference))


# --- G6 ---------------------------------------------------------------------------------------------

def _doc_plane(thermal_given, **kw):
    return PowerPlane(rectangle_outline(0, 0, 60e-3, 40e-3), thickness=35e-6,
                      holes=[rectangle_outline(25e-3, 10e-3, 32e-3, 32e-3)],
                      sources=[Source("vrm", circle((6e-3, 6e-3), 2e-3), voltage=1.0)],
                      sinks=[Sink("cpu", circle((48e-3, 26e-3), 3e-3), current=10.0),
                             Sink("mem", circle((50e-3, 8e-3), 1.5e-3), current=3.0)], **kw)


def _digest(a):
    a = np.ascontiguousarray(a)
    return hashlib.sha256(a.tobytes()).hexdigest() + f" {a.dtype.str} {a.shape}"


def _g6_planes(**kw):
    return {"strip": (PowerPlane(rectangle_outline(0, 0, 20 * MM, W), T_CU,
                                 sources=[Source("in", edge((0, 0), (0, W)), 0.0)],
                                 sinks=[Sink("out", edge((20 * MM, 0), (20 * MM, W)), 3.0)], **kw), {}),
            "l_plate": (_l_plate(**kw), L_MESH), "doc_example": (_doc_plane(True, **kw), {})}


def test_g6_prime_thermal_none_is_the_plain_solve():
    plain, explicit = _g6_planes(), _g6_planes(thermal=None)
    for name in plain:
        a = plain[name][0].solve(**plain[name][1])
        b = explicit[name][0].solve(**explicit[name][1])
        for field in ("potential", "current_density", "sheet_current"):
            assert _digest(getattr(a, field)) == _digest(getattr(b, field))
        assert repr(a.power_loss) == repr(b.power_loss) and repr(a.terminals) == repr(b.terminals)
        assert b.temperature is None and b.element_conductivity is None and b.thermal is None


# SHA-256 of PowerPlane.solve() arrays with thermal=None on sipi main before the thermal model was
# added (Linux x86_64, Python 3.13.18, NumPy 2.5.5, SciPy 1.18.1, OpenPhysics 4155d576). Other
# library versions or platforms may round differently, so this check is defined only on request.
G6_BASELINE = {
    'strip': {
        'potential': 'cfa6451a2dadc9edc8944157143323d32d1179ed64271cd5694ed954ea7e6fc5 <f8 (340,)',
        'current_density': '9c9433608de088ad16dbb466c8d3cf6a317f240a2e60a1961b04ce75da4b874f <f8 (556, 2)',
        'sheet_current': 'a549ffb6c0a8c079f430af468fcc9fc63b0af770c0e16665bcaa2f5d4c4c590d <f8 (556, 2)',
        'power_loss': '0.04433497536945083',
        'terminals': "[('in', {'kind': 'source', 'mean': 0.0, 'min': 0.0, 'max': 0.0, 'current': 2.999999999999688}), ('out', {'kind': 'sink', 'mean': -0.014778325123151493, 'min': -0.014778325123151515, 'max': -0.014778325123151477, 'current': -3.0})]",
    },
    'l_plate': {
        'potential': 'e8c5eb37e5f9c2da48cf036ce3f4141e1e7b2789cd0b5428443dbfb1062b23f1 <f8 (1601,)',
        'current_density': 'cf04f595fd0e52c8866b02e80bfba2f4c624a38b33787a4cc20e79f694268d35 <f8 (3072, 2)',
        'sheet_current': '8a4be80c76e262a49cbe8e18b050effd94fad9aabc78b8574e05836f2bc35034 <f8 (3072, 2)',
        'power_loss': '0.03144750576751288',
        'terminals': "[('in', {'kind': 'source', 'mean': 1.0, 'min': 1.0, 'max': 1.0, 'current': 5.000000000000101}), ('out', {'kind': 'sink', 'mean': 0.9937104988464973, 'min': 0.9936822873296148, 'max': 0.993739479188681, 'current': -5.0})]",
    },
    'doc_example': {
        'potential': '9772a683427a34b75d06a9f809e1327267c1cf345c00b46e80c473bc10a24da4 <f8 (3293,)',
        'current_density': '32a39f8ed6fe5e07e4d601a2af39cb3180e6cd4c467e3c0f0d8970fe8dac0b56 <f8 (6170, 2)',
        'sheet_current': 'b581a7403b7cd4e811a80d3707ebcd60e56c09f46eb6a4830c1e800e60f29918 <f8 (6170, 2)',
        'power_loss': '0.16862187827097566',
        'terminals': "[('cpu', {'kind': 'sink', 'mean': 0.9868042683042548, 'min': 0.9863717908661909, 'max': 0.9872426931296604, 'current': -10.0}), ('mem', {'kind': 'sink', 'mean': 0.9877784795621662, 'min': 0.9875163154032192, 'max': 0.9880674900989598, 'current': -3.0}), ('vrm', {'kind': 'source', 'mean': 1.0, 'min': 1.0, 'max': 1.0, 'current': 13.00000000000176})]",
    },
}

if os.environ.get("SIPI_PLANE_THERMAL_BASELINE") == "1":
    @pytest.mark.parametrize("name", sorted(G6_BASELINE))
    def test_g6_thermal_none_bytes_unchanged(name):
        plane, options = _g6_planes(thermal=None)[name]
        r = plane.solve(**options)
        expected = G6_BASELINE[name]
        for field in ("potential", "current_density", "sheet_current"):
            assert _digest(getattr(r, field)) == expected[field]
        assert repr(r.power_loss) == expected["power_loss"]
        assert repr(sorted(r.terminals.items())) == expected["terminals"]


# --- G7 ---------------------------------------------------------------------------------------------

def _balance_cases():
    yield "g1a", _strip(60 * MM, 3.0, _model(15.0, terminal_temperatures={"in": T_AMB, "out": T_AMB})), \
        dict(edge_size=0.5 * MM, far_size=0.5 * MM, grade=0.0)
    yield "g1b", _strip(60 * MM, 6.0, _model(0.0, terminal_temperatures={"in": T_AMB, "out": T_AMB})), \
        dict(edge_size=0.5 * MM, far_size=0.5 * MM, grade=0.0)
    _, a, _ = _strip_constants(3.0, 0.0)
    yield "g2", _strip(20 * MM, 3.0, _model(a / 0.5)), {}
    yield "l_plate", _l_plate(_model(15.0, terminal_temperatures={"in": T_AMB})), L_MESH


@pytest.mark.parametrize("case", ["g1a", "g1b", "g2", "l_plate"])
def test_g7_energy_balance(case):
    plane, options = dict((n, (p, o)) for n, p, o in _balance_cases())[case]
    r = plane.solve(**options)
    model, mesh = plane.thermal, r.mesh
    # Recomputed here from the returned fields, not taken from the solver's report.
    source = np.hypot(*r.current_density.T) ** 2 / r.element_conductivity * T_CU
    cooling = assemble_mass(mesh, model.heat_transfer_coefficient)
    matrix = assemble_stiffness(mesh, K_CU * T_CU) + cooling
    reaction = matrix @ r.temperature - assemble_load(mesh, source) - cooling @ np.full(mesh.num_nodes, T_AMB)
    fixed = np.unique(np.concatenate([mesh.boundary_edges[n].ravel() for n in model.terminal_temperatures]
                                     or [np.zeros(0, dtype=int)]))
    p = mesh.nodes[mesh.triangles]
    area = 0.5 * np.abs((p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1])
                        - (p[:, 2, 0] - p[:, 0, 0]) * (p[:, 1, 1] - p[:, 0, 1]))
    joule = float(np.sum(source * area))
    out = float(np.sum(cooling @ (r.temperature - T_AMB))) - float(np.sum(reaction[fixed]))  # A T - b = -heat out
    assert abs(joule - out) <= 1e-9 * joule
    assert joule == pytest.approx(r.power_loss, rel=1e-9)
    delivered = sum(t["mean"] * t["current"] for t in r.terminals.values())
    assert abs(delivered - r.power_loss) <= 1e-9 * r.power_loss
    report = r.thermal
    assert report.joule_power == pytest.approx(joule, rel=1e-9)
    assert report.cooling_power + sum(report.terminal_heat.values()) == pytest.approx(out, rel=1e-9)


# --- G8 ---------------------------------------------------------------------------------------------

def test_g8_temperature_feeds_electromigration():
    r = _l_plate(_model(15.0)).solve(**L_MESH)
    parameters = BlackParameters(2.0, 0.9, "test values")
    reference = ReferenceCondition(5.0 / (10 * MM * T_CU), 358.15)
    indicator = plane_electromigration(r, parameters, reference, temperature=r.temperature)
    element = r.temperature[r.mesh.triangles].mean(axis=1)
    direct = relative_mttf(np.hypot(*r.current_density.T), element, parameters, reference)
    assert indicator.relative_mttf.tobytes() == np.asarray(direct).tobytes()


# --- G9 ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("arguments, message", [
    (dict(heat_transfer_coefficient=-1.0), ">= 0"),
    (dict(heat_transfer_coefficient=0.0), "no heat path"),
    (dict(thermal_conductivity=0.0), "> 0"),
    (dict(ambient_temperature=25.0), "Celsius"),
    (dict(reference_temperature=20.0), "Celsius"),
    (dict(terminal_temperatures={"in": 40.0}), "Celsius"),
    (dict(temperature_coefficient=float("nan")), "finite"),
    (dict(relaxation=0.0), "relaxation"),
    (dict(relaxation=1.5), "relaxation"),
    (dict(tolerance=0.0), "tolerance"),
    (dict(iteration_limit=0), "iteration_limit"),
])
def test_g9_refused_inputs(arguments, message):
    values = dict(heat_transfer_coefficient=15.0, ambient_temperature=T_AMB, thermal_conductivity=K_CU)
    values.update(arguments)
    with pytest.raises(ValueError, match=message):
        PlaneThermal(**values)


def test_g9_unknown_terminal_and_wrong_type():
    with pytest.raises(ValueError, match="no terminal"):
        _strip(20 * MM, 3.0, _model(15.0, terminal_temperatures={"vrm": T_AMB}))
    with pytest.raises(TypeError, match="PlaneThermal"):
        _strip(20 * MM, 3.0, {"heat_transfer_coefficient": 15.0})
    with pytest.raises(TypeError, match="text"):
        PlaneThermal("15", T_AMB, K_CU)
