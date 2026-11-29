# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""sipi.pdn and the finite-thickness plane copper of sipi.plane_pair.

P1 finite-thickness surface impedance: both closed limits, the default unchanged,
   and a strip against the open-ended line with the same surface impedance.
P2 decoupling capacitors and a regulator on the planes: the admittance sum against
   the same circuit joined port by port with sipi's network connection.
P3 target impedance and the refinement of frequency samples near peaks, against a
   function with a known peak and against a dense sweep.
P4 the saved document sipi.pdn/1: canonical form, strictness, budgets, execution,
   the command line.

Each tolerance is followed by the value measured when it was set (2026-11-29, Linux,
Python 3.12, pinned engine).
"""

import copy
import json
import warnings

import numpy as np
import pytest

from sipi import cli, connect_networks, lumped_network, rectangle_outline
from sipi.dielectric import ConstantDielectric, WidebandDielectric, dielectric_to_dict
from sipi.execution import execute_saved, normalize_saved, saved_schemas
from sipi.execution_request import SavedExecutionRequest
from sipi.pdn import (Decap, PdnBudgetError, PdnDocument, Vrm, assess_target, connect_shunts,
                      refine_frequencies, target_impedance)
from sipi.plane_pair import EPS0, MU0, PlanePair, PlanePairWarning, PlanePort, _sheet_immittance

FR4 = WidebandDielectric(4.2, 0.02, 1e9)
SIGMA, T = 5.8e7, 35e-6


def square(x, y, w):
    return dict(polygon=[[x - w / 2, y - w / 2], [x + w / 2, y - w / 2],
                         [x + w / 2, y + w / 2], [x - w / 2, y + w / 2]])


def plane(surface="finite", dielectric=FR4, holes=()):
    return dict(outline=dict(polygon=[[0, 0], [0.1, 0], [0.1, 0.08], [0, 0.08]]), holes=list(holes),
                separation_m=1e-4, dielectric=dielectric_to_dict(dielectric),
                conductor=dict(conductivity_s_per_m=SIGMA, thickness_m=T, surface_impedance=surface))


DECAPS = [dict(capacitance_f=100e-9, esr_ohms=0.02, esl_h=0.4e-9, mounting_inductance_h=0.3e-9),
          dict(capacitance_f=10e-9, esr_ohms=0.03, esl_h=0.3e-9, mounting_inductance_h=0.3e-9),
          dict(capacitance_f=1e-6, esr_ohms=0.01, esl_h=0.5e-9, mounting_inductance_h=0.4e-9),
          dict(capacitance_f=1e-9, esr_ohms=0.05, esl_h=0.3e-9, mounting_inductance_h=0.2e-9)]
VRM = dict(resistance_ohms=2e-3, inductance_h=20e-9)


def ports():
    return [dict(name="ic", shape=square(0.02, 0.02, 2e-3), role="load", model=None),
            dict(name="c1", shape=square(0.03, 0.02, 2e-3), role="decap", model=DECAPS[0]),
            dict(name="c2", shape=square(0.02, 0.03, 2e-3), role="decap", model=DECAPS[1]),
            dict(name="c3", shape=square(0.05, 0.06, 2e-3), role="decap", model=DECAPS[2]),
            dict(name="c4", shape=square(0.08, 0.02, 2e-3), role="decap", model=DECAPS[3]),
            dict(name="vrm", shape=square(0.09, 0.07, 2e-3), role="vrm", model=VRM),
            dict(name="probe", shape=square(0.06, 0.03, 2e-3), role="open", model=None)]


def document(frequency=None, **options):
    frequency = np.geomspace(1e4, 2e9, 120) if frequency is None else frequency
    options.setdefault("solver", dict(method="cavity"))
    return PdnDocument(plane(), ports(), frequency, **options)


# -- P1 ---------------------------------------------------------------------------------------

def strip(surface):
    return PlanePair(rectangle_outline(0, 0, 0.1, 2e-3), 1e-4, FR4, thickness=T, surface_impedance=surface,
                     ports=[PlanePort("near", rectangle_outline(0, 0, 2e-3, 2e-3)),
                            PlanePort("far", rectangle_outline(0.098, 0, 0.1, 2e-3))])


def test_p1_finite_thickness_limits():
    skin, finite = strip("skin"), strip("finite")
    crossover = 1 / (np.pi * MU0 * SIGMA * T ** 2)                    # skin depth = thickness, 3.57 MHz
    f = crossover * np.array([1e-6, 1e-4, 1e-2, 1.0, 1e2, 1e4])
    w = 2 * np.pi * f
    surface_skin = (_sheet_immittance(skin, f)[0] - 1j * w * MU0 * 1e-4) / 2
    surface_finite = (_sheet_immittance(finite, f)[0] - 1j * w * MU0 * 1e-4) / 2
    np.testing.assert_allclose(surface_skin, (1 + 1j) * np.sqrt(w * MU0 / (2 * SIGMA)), rtol=1e-12)
    # Thin limit: the sheet resistance 1 / (sigma t), with the internal inductance mu0 t / 3.
    thin = 1 / (SIGMA * T) + 1j * w * MU0 * T / 3
    # The next term is of relative size (t / delta)^4 / 45 * 4: 100 times larger per step in f^2.
    assert abs(surface_finite[0] / thin[0] - 1) < 1e-11                # 8.9e-14
    assert abs(surface_finite[1] / thin[1] - 1) < 3e-9                 # 8.9e-10
    assert abs(surface_finite[2] / thin[2] - 1) < 3e-5                 # 8.9e-6
    # Thick limit: the sqrt(f) law, the difference falling as exp(-2 t / delta).
    assert abs(surface_finite[4] / surface_skin[4] - 1) < 2e-8         # 4.1e-9 = 2 exp(-20)
    assert abs(surface_finite[5] / surface_skin[5] - 1) < 1e-14        # 0
    # At the crossover the two differ visibly: this is where the default warns.
    assert 0.15 < abs(surface_finite[3] / surface_skin[3] - 1) < 0.35  # 0.255
    # The default is the sqrt(f) law, as before.
    assert PlanePair(rectangle_outline(0, 0, 0.1, 2e-3), 1e-4, FR4,
                     ports=[PlanePort("p", rectangle_outline(0, 0, 2e-3, 2e-3))]).surface_impedance == "skin"
    with pytest.raises(ValueError, match='"skin" or "finite"'):
        strip("thick")


@pytest.mark.parametrize("surface", ["skin", "finite"])
def test_p1_strip_with_finite_copper_is_the_open_line(surface):
    pair = strip(surface)
    length, width, patch = 0.1, 2e-3, 2e-3
    f = np.geomspace(1e4, 1e9, 40)
    w = 2 * np.pi * f
    zc = (1 + 1j) * np.sqrt(w * MU0 / (2 * SIGMA))
    if surface == "finite":
        zc = zc / np.tanh((1 + 1j) * T * np.sqrt(w * MU0 * SIGMA / 2))
    zs = 1j * w * MU0 * 1e-4 + 2 * zc
    ys = 1j * w * EPS0 * FR4.permittivity(f) / 1e-4
    g, z0 = np.sqrt(zs * ys), np.sqrt(zs / ys) / width
    z21 = z0 / np.sinh(g * length) * (np.sinh(g * patch) / (g * patch)) ** 2
    with warnings.catch_warnings():
        warnings.simplefilter("ignore" if surface == "skin" else "error", PlanePairWarning)
        result = pair.impedance(f, far_size=0.25e-3, edge_size=0.25e-3)
    assert np.max(np.abs(result.z[:, 1, 0] / z21 - 1)) < 3e-5          # 6.5e-6 (both)
    assert result.diagnostics["skin_depth"]["model"] == surface
    assert (result.diagnostics["warnings"] == []) == (surface == "finite")


def test_p1_finite_copper_raises_the_low_frequency_plane_resistance():
    # A regulator across the far end of a strip: at low frequency the load sees the regulator
    # resistance plus the two planes' DC resistance along the strip, 2 L / (sigma t w).
    f = np.array([10.0, 100.0])
    resistance = {}
    for surface in ("skin", "finite"):
        pair = strip(surface)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", PlanePairWarning)
            z = pair.impedance(f, far_size=0.5e-3, edge_size=0.5e-3).z
        loaded = connect_shunts(z, {1: Vrm(1e-3).impedance(f)})
        resistance[surface] = loaded[:, 0, 0].real
    # Uniform injection over a patch of length p and its averaged voltage shorten the strip
    # by 2 p / 3 at each end: 100 - 2 (2 - 2/3) mm.
    expected = 1e-3 + 2 * (0.1 - 4e-3 + 4e-3 / 3) / (SIGMA * T * 2e-3)             # 48.95 mohm
    assert resistance["finite"] == pytest.approx([expected, expected], rel=1e-3)   # -1.2e-4
    assert resistance["skin"][0] < 1.1e-3                                          # 1.08 mohm at 10 Hz


# -- P2 ---------------------------------------------------------------------------------------

def test_p2_shunts_match_closed_forms():
    f = np.geomspace(1e3, 1e9, 13)
    cap = Decap(100e-9, 0.02, 0.4e-9, 0.3e-9)
    w = 2 * np.pi * f
    np.testing.assert_allclose(cap.impedance(f), 0.02 + 1j * w * 0.7e-9 + 1 / (1j * w * 100e-9), rtol=1e-14)
    np.testing.assert_allclose(Vrm(2e-3, 20e-9).impedance(f), 2e-3 + 1j * w * 20e-9, rtol=1e-14)
    # One port: the parallel combination.
    z = (0.3 + 1j * np.linspace(-2, 2, 13)).reshape(13, 1, 1)
    loaded = connect_shunts(z, {0: cap.impedance(f)})
    np.testing.assert_allclose(loaded[:, 0, 0], 1 / (1 / z[:, 0, 0] + 1 / cap.impedance(f)), rtol=1e-13)
    # No shunt changes nothing; a shunt on port 1 leaves Z00 - Z01 Z10 / (Z11 + z).
    rng = np.random.default_rng(7)
    a = rng.normal(size=(13, 3, 3)) + 1j * rng.normal(size=(13, 3, 3))
    z3 = a + a.swapaxes(1, 2)
    np.testing.assert_array_equal(connect_shunts(z3, {}), z3)
    shunt = cap.impedance(f)
    expected = z3[:, 0, 0] - z3[:, 0, 1] * z3[:, 1, 0] / (z3[:, 1, 1] + shunt)
    np.testing.assert_allclose(connect_shunts(z3, {1: shunt})[:, 0, 0], expected, rtol=1e-12)
    for bad in ({0: np.zeros(13)}, {0: np.full(13, np.nan)}, {0: np.ones(5)}):
        with pytest.raises(ValueError, match="finite nonzero impedance"):
            connect_shunts(z3, bad)
    for call in (lambda: Decap(0.0), lambda: Decap(1e-9, esr=-1), lambda: Vrm(0.0, 0.0), lambda: Vrm(-1.0)):
        with pytest.raises(ValueError):
            call()


def test_p2_document_matches_port_by_port_network_connection():
    doc = document(np.geomspace(1e4, 2e9, 60), refinement=dict(max_added_frequencies=0))
    result = doc.analyze()
    f = result.frequency
    assert result.refinement["added_frequencies"] == 0 and len(f) == 60
    # The same circuit from scattering networks: each component is a two-port with its branch
    # from the through node to ground, joined to its plane port; its other port stays open.
    reference = 1.0
    network = result.plane.network(reference)
    names = list(network.port_names)
    for port in ports():
        if port["role"] in ("decap", "vrm"):
            model = port["model"]
            if port["role"] == "decap":
                branch = lumped_network(f, resistance=model["esr_ohms"], capacitance=model["capacitance_f"],
                                        inductance=model["esl_h"] + model["mounting_inductance_h"],
                                        placement="shunt", z_ref=reference, port_names=("a", "b"))
            else:
                branch = lumped_network(f, resistance=model["resistance_ohms"], inductance=model["inductance_h"],
                                        placement="shunt", z_ref=reference, port_names=("a", "b"))
            kept = [n for n in network.port_names if n != port["name"]] + [port["name"]]
            network = connect_networks(network, branch, [(port["name"], "a")], port_names=kept)
    order = [network.port_names.index(n) for n in names]
    s = network.s[:, order][:, :, order]
    eye = np.eye(len(names))
    z = np.array([reference * (eye + x) @ np.linalg.inv(eye - x) for x in s])
    difference = np.max(np.abs(z - result.z_loaded)) / np.max(np.abs(result.z_loaded))
    assert difference < 1e-10                                    # 1.8e-12
    assert np.max(np.abs(z - result.z_loaded) / np.abs(result.z_loaded)) < 1e-7   # 1.1e-9, entry by entry
    assert result.load_names == ("ic",) and result.z_load.shape == (60, 1, 1)
    np.testing.assert_array_equal(result.z_load[:, 0, 0], result.z_loaded[:, 0, 0])
    assert result.port_roles == ("load", "decap", "decap", "decap", "decap", "vrm", "open")
    # The components lower the load impedance below the bare planes' at low frequency.
    assert abs(result.z_loaded[0, 0, 0]) < 1e-3 * abs(result.plane.z[0, 0, 0])


# -- P3 ---------------------------------------------------------------------------------------

def test_p3_target_impedance_and_assessment():
    assert target_impedance(1.0, 0.05, 2.0) == pytest.approx(0.025)
    assert target_impedance(3.3, 0.03, 0.5) == pytest.approx(0.198)
    for bad in ((0, 0.05, 1), (1, 0, 1), (1, 1.5, 1), (1, 0.05, 0), (True, 0.05, 1)):
        with pytest.raises(ValueError):
            target_impedance(*bad)
    f = np.array([1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0])
    m = np.array([0.1, 0.3, 0.3, 0.1, 0.25, 0.1, 0.4])
    check = assess_target(f, m, 0.2, port="ic")
    assert not check.passed and check.violations == ((2.0, 4.0), (16.0, 16.0), (64.0, 64.0))
    assert (check.maximum, check.frequency_at_maximum) == (0.4, 64.0)
    inside = assess_target(f, m, 0.2, band=(6.0, 40.0))
    assert inside.violations == ((16.0, 16.0),) and inside.maximum == 0.25
    assert assess_target(f, m, 0.4).passed                      # equal to the target passes
    assert assess_target(f, m, 0.4).to_dict()["margin_ohms"] == 0.0
    with pytest.raises(ValueError, match="no frequency sample"):
        assess_target(f, m, 0.2, band=(100.0, 200.0))


def test_p3_refinement_finds_a_known_peak():
    # |Z| of a parallel R-L-C: peak R at f0, half width f0 / (2 Q); the samples straddle it.
    f0, q, r = 1.2345e8, 200.0, 3.0

    def magnitude(f):
        return r / np.sqrt(1 + q ** 2 * (f / f0 - f0 / f) ** 2)

    f = np.geomspace(1e6, 1e10, 81)
    assert np.max(magnitude(f)) < 0.2 * r                       # the coarse grid misses it: 0.127
    passes = 0
    while True:
        new, priority = refine_frequencies(f, magnitude(f), tolerance=0.01)
        if not len(new):
            break
        assert np.all(np.diff(new) > 0) and not np.intersect1d(new, f).size and len(priority) == len(new)
        f = np.sort(np.concatenate([f, new]))
        passes += 1
    assert passes <= 12 and len(f) - 81 <= 24                   # 9 passes, 18 samples
    # Both neighbours within 1 % of the largest sample bounds what a parabola could hide to 1/8 of it.
    assert 0 >= np.max(magnitude(f)) / r - 1 > -0.01 / 8        # -7.0e-5
    assert abs(f[np.argmax(magnitude(f))] / f0 - 1) < 1 / (2 * q) * 0.1   # 3.0e-5
    # A crossing of the target is located to 1e-3.
    g = np.geomspace(1e6, 1e10, 9)
    rising = lambda x: 1e-9 * x
    for _ in range(40):
        new, _ = refine_frequencies(g, rising(g), tolerance=0.01, target=1.0)
        if not len(new):
            break
        g = np.sort(np.concatenate([g, new]))
    above = g[rising(g) > 1.0][0]
    below = g[rising(g) <= 1.0][-1]
    assert below == 1e9 and above / below - 1 <= 1e-3           # a sample equal to the target passes
    assert 10 <= len(g) - 9 <= 12                               # 11 halvings of a 3.16 : 1 interval
    # Outside the band nothing is asked for.
    assert not len(refine_frequencies(np.geomspace(1e6, 1e10, 9), rising(np.geomspace(1e6, 1e10, 9)),
                                      target=1.0, band=(1e6, 1e7))[0])


def test_p3_document_refinement_against_a_dense_sweep():
    target = dict(kind="ripple", voltage_v=1.0, ripple=0.05, current_step_a=1.0, frequency_hz=[1e4, 1e9])
    coarse = np.geomspace(1e4, 2e9, 60)
    off = document(coarse, target=target, refinement=dict(max_added_frequencies=0)).analyze()
    refined = document(coarse, target=target).analyze()
    again = document(coarse, target=target).analyze()
    np.testing.assert_array_equal(refined.frequency, again.frequency)             # deterministic
    np.testing.assert_array_equal(refined.z_loaded, again.z_loaded)
    dense = document(np.geomspace(1e4, 2e9, 4990), target=target,
                     refinement=dict(max_added_frequencies=0)).analyze()
    band = (dense.frequency >= 1e4) & (dense.frequency <= 1e9)
    truth = np.max(np.abs(dense.z_load[band, 0, 0]))
    assert refined.refinement["complete"] and 0 < refined.refinement["added_frequencies"] <= 400   # 165, 8 passes
    assert refined.target == pytest.approx(0.05) and refined.band == (1e4, 1e9)
    assert abs(refined.checks[0].maximum / truth - 1) < 2e-3     # +3.5e-4: 2.039 ohm at 1.04 MHz
    assert off.checks[0].maximum < 0.7 * refined.checks[0].maximum                # the 61 samples alone: -40 %
    assert set(coarse) <= set(refined.frequency) and np.all(np.diff(refined.frequency) > 0)
    assert refined.passed is False and len(refined.checks) == 1
    a, b = np.array(refined.checks[0].violations), np.array(dense.checks[0].violations)
    # Every violation band of the dense sweep lies inside one of the refined bands, with matching
    # outer edges. The refined result has one band where the dense sweep has two: between two
    # samples above the target it does not search for a narrow dip below it (here 180.5 to
    # 183.2 MHz), so its bands can be too wide but do not lose a violation.
    assert len(a) == 5 and len(b) == 6
    for low, high in b:
        assert np.any((a[:, 0] <= low * (1 + 4e-3)) & (a[:, 1] >= high * (1 - 4e-3)))
    assert np.max(np.abs(a[:, 0] / b[[0, 1, 2, 3, 5], 0] - 1)) < 4e-3              # crossing 1e-3, dense step 2.4e-3
    assert np.max(np.abs(a[:, 1] / b[[0, 1, 2, 4, 5], 1] - 1)) < 4e-3
    # A budget of 10 added samples: stops, says so, and keeps the highest peaks.
    short = document(coarse, target=target, refinement=dict(max_added_frequencies=10)).analyze()
    assert short.refinement == dict(added_frequencies=10, passes=1, complete=False, tolerance=0.01,
                                    base_frequencies=60, band_edges_added=1)
    total = document(coarse, target=target, budgets=dict(max_frequencies=64)).analyze()
    assert len(total.frequency) == 64 and not total.refinement["complete"]
    assert 1e9 in total.frequency and 1e9 not in coarse              # the band end became a sample


# -- P4 ---------------------------------------------------------------------------------------

def test_p4_canonical_roundtrip_and_no_mesh(monkeypatch):
    monkeypatch.setattr(PlanePair, "mesh", lambda *a, **k: pytest.fail("loading meshed"))
    doc = document(solver=dict(method="modal"))
    text = doc.dumps()
    assert PdnDocument.loads(text).dumps() == text == normalize_saved(text)
    assert PdnDocument.from_dict(doc.to_dict()).to_dict() == doc.to_dict()
    data = doc.to_dict()
    assert data["schema"] == "sipi.pdn/1" in saved_schemas()
    assert data["solver"] == dict(method="modal", mode_ratio=3.0, cells_per_wavelength=20.0, cavity_lobes=8.0,
                                  mesh=dict(edge_size_m=None, far_size_m=None, grade=0.15))
    assert data["budgets"] == dict(max_nodes=30000, max_modes=400, max_ports=100, max_frequencies=5000)
    assert data["refinement"] == dict(max_added_frequencies=1000, tolerance=0.01)
    assert data["target"] is None and data["reference_ohms"] == 50.0
    assert doc.target_ohms is None and doc.field_solves() == 0
    assert isinstance(doc.plane_pair, PlanePair) and doc.plane_pair.surface_impedance == "finite"
    # Integers and formatting normalize to one text.
    loose = copy.deepcopy(data)
    loose["plane_pair"]["outline"] = dict(polygon=[[0, 0], [0.1, 0], [0.1, 0.08], [0, 0.08]])
    loose["reference_ohms"] = 50
    assert PdnDocument.loads(json.dumps(loose, separators=(",", ":"))).dumps() == text
    ripple = document(target=dict(kind="ripple", voltage_v=1, ripple=0.05, current_step_a=2, frequency_hz=None))
    assert ripple.target_ohms == pytest.approx(0.025)
    assert ripple.to_dict()["target"] == dict(kind="ripple", voltage_v=1.0, ripple=0.05, current_step_a=2.0,
                                              frequency_hz=None)
    direct = document(np.geomspace(1e6, 1e9, 20), solver=dict(method="direct"),
                      refinement=dict(max_added_frequencies=30))
    assert direct.field_solves() == 50


def mutated(change):
    data = document().to_dict()
    change(data)
    return data


@pytest.mark.parametrize("change, message", [
    (lambda d: d.update(schema="sipi.pdn/2"), "unsupported pdn schema"),
    (lambda d: d.update(extra=1), "missing or unknown"),
    (lambda d: d.pop("budgets"), "missing or unknown"),
    (lambda d: d["plane_pair"].update(units="mm"), "missing or unknown"),
    (lambda d: d["plane_pair"].update(separation_m=0), "separation_m must be > 0"),
    (lambda d: d["plane_pair"].update(separation_m=True), "finite real number"),
    (lambda d: d["plane_pair"]["outline"].update(circle={}), "exactly one of polygon, circle"),
    (lambda d: d["plane_pair"].update(outline=dict(polygon=[[0, 0], [1, 0]])), "at least three"),
    (lambda d: d["plane_pair"].update(holes=[dict(circle=dict(center=[0.05, 0.04], radius_m=1e-3, segments=4))]),
     "segments must be an integer >= 8"),
    (lambda d: d["plane_pair"].update(holes=[square(0.02, 0.02, 4e-3)]), "touches or overlaps"),
    (lambda d: d["plane_pair"]["conductor"].update(surface_impedance="rough"), '"skin" or "finite"'),
    (lambda d: d["plane_pair"]["conductor"].update(thickness_m=None), "finite real number"),
    (lambda d: d["plane_pair"]["dielectric"].update(kind="plasma"), "unsupported dielectric"),
    (lambda d: d["ports"][0].update(role="source"), "role among"),
    (lambda d: d["ports"][0].update(model={}), "takes model null"),
    (lambda d: d["ports"][1].update(model=None), "must be an object"),
    (lambda d: d["ports"][1]["model"].update(capacitance_f=0), "capacitance must be > 0"),
    (lambda d: d["ports"][5]["model"].update(resistance_ohms=0, inductance_h=0), "needs resistance or inductance"),
    (lambda d: d["ports"][1].update(name="ic"), "unique"),
    (lambda d: d.update(ports=[]), "ports must hold"),
    (lambda d: d.update(frequency_hz=[0.0, 1e6]), "frequency must be > 0"),
    (lambda d: d.update(frequency_hz=[1e6, 1e5]), "increasing"),
    (lambda d: d.update(target=dict(kind="impedance", impedance_ohms=-1, frequency_hz=None)), "must be > 0"),
    (lambda d: d.update(target=dict(kind="ripple", voltage_v=1, ripple=2, current_step_a=1, frequency_hz=None)),
     "at most 1"),
    (lambda d: d.update(target=dict(kind="impedance", impedance_ohms=1, frequency_hz=[1e12, 1e13])),
     "no frequency sample"),
    (lambda d: d.update(target=dict(kind="mask", impedance_ohms=1, frequency_hz=None)), "kind"),
    (lambda d: d["solver"].update(method="fdtd"), "solver method"),
    (lambda d: d["solver"].update(mode_ratio=0.5), ">= 1"),
    (lambda d: d["solver"]["mesh"].update(grade=0), "grade must be > 0"),
    (lambda d: d["refinement"].update(tolerance=1.5), "below 1"),
    (lambda d: d["refinement"].update(max_added_frequencies=-1), "integer >= 0"),
    (lambda d: d["budgets"].update(max_nodes=50001), "<= 50000"),
    (lambda d: d["budgets"].update(max_modes=401), "<= 400"),
    (lambda d: d["budgets"].update(max_ports=3), r"1\.\.3 entries"),
    (lambda d: d["budgets"].update(max_frequencies=100), "more than 100 frequencies"),
    (lambda d: d.update(reference_ohms=0), "z_ref"),
])
def test_p4_strict_input(change, message):
    with pytest.raises(ValueError, match=message):
        PdnDocument.from_dict(mutated(change))


def test_p4_strict_json_and_role_rules():
    text = document().dumps()
    with pytest.raises(ValueError, match="duplicate JSON field"):
        PdnDocument.loads(text.replace('"schema"', '"reference_ohms": 50, "reference_ohms": 75, "schema"', 1))
    with pytest.raises(ValueError, match="nonfinite"):
        PdnDocument.loads(text.replace('"reference_ohms": 50.0', '"reference_ohms": NaN'))
    with pytest.raises(ValueError, match="target needs at least one load"):
        PdnDocument(plane(), [dict(name="p", shape=square(0.02, 0.02, 2e-3), role="open", model=None)],
                    [1e6, 1e7], target=dict(kind="impedance", impedance_ohms=1, frequency_hz=None))
    # The cavity method is refused at load time for a shape it cannot take.
    hole = dict(circle=dict(center=[0.075, 0.05], radius_m=5e-3, segments=32))
    with pytest.raises(ValueError, match='"cavity" needs'):
        PdnDocument(plane(holes=[hole]), ports(), [1e6, 1e7], solver=dict(method="cavity"))
    # A constant loss tangent loads, and the run reports its Kramers-Kronig mismatch.
    lossy = PdnDocument(plane(dielectric=ConstantDielectric(4.2, 0.02)), ports(), np.geomspace(1e4, 1e9, 30),
                        solver=dict(method="cavity"), refinement=dict(max_added_frequencies=0))
    info = lossy.analyze().plane.diagnostics
    assert info["dielectric_kk"]["mismatch"] == pytest.approx((2 / np.pi) * np.log(1e5) * 0.02, rel=1e-2)
    assert any("Kramers-Kronig" in text for text in info["warnings"])


def test_p4_budgets_stop_before_the_mode_solve(monkeypatch):
    import sipi.plane_pair as plane_pair
    monkeypatch.setattr(plane_pair.spla, "eigsh", lambda *a, **k: pytest.fail("modes solved over budget"))
    f = np.geomspace(1e6, 2e9, 20)
    small = PdnDocument(plane(), ports(), f, budgets=dict(max_nodes=2000))
    with pytest.raises(PdnBudgetError, match="nodes, above budgets max_nodes = 2000"):
        small.analyze()
    few = PdnDocument(plane(), ports(), f, budgets=dict(max_modes=10))
    with pytest.raises(PdnBudgetError, match=r"modes, above the limit of 10.*budgets max_modes"):
        few.analyze()


def test_p4_execution_modal_with_holes_and_direct_agree():
    hole = dict(circle=dict(center=[0.075, 0.05], radius_m=5e-3, segments=32))
    target = dict(kind="impedance", impedance_ohms=0.05, frequency_hz=[1e5, 1e8])
    f = np.geomspace(1e5, 1e9, 40).tolist()
    mesh = dict(edge_size_m=0.5e-3)
    modal = PdnDocument(plane(holes=[hole]), ports(), f, target=target, solver=dict(method="modal", mesh=mesh),
                        refinement=dict(max_added_frequencies=0))
    out = execute_saved(modal.dumps())
    assert out["schema"] == "sipi.execution/1" and out["status"] == "complete" and out["error"] is None
    result = out["result"]
    assert set(result) == {"model", "method", "frequency_hz", "port_names", "port_roles", "plane_network",
                           "load_ports", "load_impedance_ohms", "target", "refinement", "modes", "mesh",
                           "diagnostics"}
    assert result["model"] == "plane-pair-pdn" and result["method"] == "modal"
    assert result["load_ports"] == ["ic"] and result["target"]["impedance_ohms"] == 0.05
    assert result["target"]["coverage"] == "frequency-samples-only"
    assert np.shape(result["plane_network"]["s"]["real"]) == (41, 7, 7)       # 40 and the band end 1e8
    assert np.shape(result["load_impedance_ohms"]["imag"]) == (41, 1, 1)
    assert result["refinement"]["band_edges_added"] == 1
    assert result["mesh"]["nodes"] <= 30000 and result["modes"]["count"] <= 400
    assert result["diagnostics"]["passivity"]["passive"] and result["diagnostics"]["warnings"] == []
    direct = PdnDocument(plane(holes=[hole]), ports(), f, target=target, solver=dict(method="direct", mesh=mesh),
                         refinement=dict(max_added_frequencies=0))
    with pytest.raises(ValueError, match="exceeds max_evaluations"):
        execute_saved(direct.dumps(), max_evaluations=40)
    other = execute_saved(direct.dumps(), max_evaluations=41)["result"]
    a = np.array(result["load_impedance_ohms"]["real"]) + 1j * np.array(result["load_impedance_ohms"]["imag"])
    b = np.array(other["load_impedance_ohms"]["real"]) + 1j * np.array(other["load_impedance_ohms"]["imag"])
    assert np.max(np.abs(a / b - 1)) < 1e-3                      # 2.3e-4, 14 modes on 4990 nodes
    assert other["modes"] is None and other["target"]["checks"][0]["passed"] == result["target"]["checks"][0]["passed"]


def test_p4_command_line_validate_and_run(tmp_path, capsys):
    doc = document(np.geomspace(1e5, 1e9, 30),
                   target=dict(kind="impedance", impedance_ohms=10.0, frequency_hz=None))
    source = tmp_path / "pdn.json"
    source.write_text(json.dumps(doc.to_dict()), encoding="utf-8")
    assert cli.main(["validate", str(source)]) == 0
    captured = capsys.readouterr()
    assert captured.out == doc.dumps() + "\n" and captured.err == ""
    output = tmp_path / "receipt.json"
    assert cli.main(["run", str(source), "--output", str(output)]) == 0
    receipt = json.loads(output.read_text(encoding="utf-8"))
    assert receipt["schema"] == "sipi.execution-receipt/1"
    assert receipt["request"]["input"] == doc.to_dict()
    assert receipt["execution"]["status"] == "complete"
    assert receipt["execution"]["result"]["target"]["passed"] is True
    request = SavedExecutionRequest(doc.dumps())
    assert receipt["request"]["request_id"] == request.request_id
    assert request.run() == receipt
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(mutated(lambda d: d["ports"][0].update(role="source"))), encoding="utf-8")
    assert cli.main(["validate", str(bad)]) == 2
    assert "role among" in capsys.readouterr().err


# -- hardening: seeds, minima and details, output selection, limits ---------------------------
#
# H1 resonance seeds on a grid that skips the peaks, against a dense refined sweep.
# H2 minima refinement and per-band details on the case whose dip P3 leaves unsearched.
# H3 output selection and the size limits, refused before any mesh.
# H4 documents without the optional fields: the same bytes, request and result form as before.

LOW_LOSS = WidebandDielectric(4.2, 0.002, 1e9)
RIPPLE = dict(kind="ripple", voltage_v=1.0, ripple=0.05, current_step_a=1.0, frequency_hz=[1e4, 1e9])


def sparse(count, method="cavity", **refinement):
    """A load and an open port on low-loss planes: sharp resonance peaks, few samples."""
    target = dict(kind="impedance", impedance_ohms=5.0, frequency_hz=[2e8, 3e9])
    return PdnDocument(plane(dielectric=LOW_LOSS), [ports()[0], ports()[6]], np.geomspace(1e6, 3e9, count),
                       target=target, solver=dict(method=method), refinement=refinement)


def test_h1_resonance_seeds_find_peaks_a_sparse_grid_skips():
    truth = sparse(4000, seed_resonances=True).analyze().checks[0]
    assert truth.maximum == pytest.approx(3.773, rel=1e-3) and truth.frequency_at_maximum == pytest.approx(7.212e8, rel=1e-3)
    none = sparse(8, max_added_frequencies=0).analyze()
    plain = sparse(8).analyze()
    seeded = sparse(8, seed_resonances=True).analyze()
    # Eight samples over 3.5 decades show no local maximum in the band: nothing to refine.
    assert plain.refinement["added_frequencies"] == 0 and plain.refinement["complete"]
    assert none.checks[0].maximum / truth.maximum - 1 == pytest.approx(-0.692, abs=2e-3)
    assert plain.checks[0].maximum == none.checks[0].maximum
    assert abs(seeded.checks[0].maximum / truth.maximum - 1) < 2e-3               # +4.0e-4
    assert abs(seeded.checks[0].frequency_at_maximum / truth.frequency_at_maximum - 1) < 2e-3
    # The seeds are the bare planes' resonances inside the sweep, here all 14 below 3 GHz.
    resonances = seeded.plane.frequency[np.isin(seeded.plane.frequency,
                                                 sparse(8).plane_pair.modes(3e9, method="cavity").frequency)]
    assert seeded.refinement["seeded_frequencies"] == len(resonances) == 14
    assert seeded.refinement["added_frequencies"] <= 120 and seeded.refinement["complete"]   # 68
    again = sparse(8, seed_resonances=True).analyze()
    np.testing.assert_array_equal(seeded.frequency, again.frequency)                # deterministic
    np.testing.assert_array_equal(seeded.z_loaded, again.z_loaded)
    # The budget counts seeds too: five allowed, the lowest five resonances, and it says so.
    short = sparse(8, seed_resonances=True, max_added_frequencies=5).analyze()
    assert short.refinement["seeded_frequencies"] == 5 and short.refinement["added_frequencies"] == 0
    assert not short.refinement["complete"] and len(short.frequency) == 8 + 1 + 5   # one band end
    assert set(resonances[:5]) <= set(short.frequency)
    # With a lossier dielectric and 8 samples, refinement alone stops 23 % low; seeds do not.
    def lossy(**refinement):
        target = dict(kind="impedance", impedance_ohms=1.0, frequency_hz=[2e8, 3e9])
        return PdnDocument(plane(), [ports()[0], ports()[6]], np.geomspace(1e6, 3e9, 8), target=target,
                           solver=dict(method="cavity"), refinement=refinement).analyze().checks[0]
    reference = PdnDocument(plane(), [ports()[0], ports()[6]], np.geomspace(1e6, 3e9, 4000),
                            target=dict(kind="impedance", impedance_ohms=1.0, frequency_hz=[2e8, 3e9]),
                            solver=dict(method="cavity"), refinement=dict(seed_resonances=True)).analyze().checks[0]
    assert lossy().maximum / reference.maximum - 1 == pytest.approx(-0.231, abs=5e-3)
    assert abs(lossy(seed_resonances=True).maximum / reference.maximum - 1) < 2e-3   # -2e-4
    assert len(lossy().violations) == 1 and len(lossy(seed_resonances=True).violations) == 4
    assert len(reference.violations) == 5


def test_h1_seeds_from_the_fem_modes_and_switch_rules():
    cavity = sparse(8, seed_resonances=True).analyze()
    modal = sparse(8, method="modal", seed_resonances=True).analyze()
    assert modal.refinement["seeded_frequencies"] == 14
    assert modal.checks[0].maximum == pytest.approx(cavity.checks[0].maximum, rel=5e-3)        # -1.6e-4
    assert modal.checks[0].frequency_at_maximum == pytest.approx(cavity.checks[0].frequency_at_maximum, rel=2e-3)
    # Explicitly off is the same calculation as absent; only the saved switch differs.
    off = sparse(8, seed_resonances=False)
    absent = sparse(8)
    assert "seed_resonances" not in absent.to_dict()["refinement"]
    assert off.to_dict()["refinement"]["seed_resonances"] is False
    a, b = off.analyze(), absent.analyze()
    np.testing.assert_array_equal(a.z_loaded, b.z_loaded)
    assert a.refinement == dict(b.refinement, seeded_frequencies=0)
    for bad, message in ((dict(seed_resonances=1), "true or false"), (dict(minima="yes"), "true or false"),
                         (dict(depth=2), "missing or unknown")):
        with pytest.raises(ValueError, match=message):
            sparse(8, **bad)
    with pytest.raises(ValueError, match='seed_resonances needs solver method "modal" or "cavity"'):
        sparse(8, method="direct", seed_resonances=True)
    with pytest.raises(ValueError, match="minima needs a target"):
        document(refinement=dict(minima=True))


def test_h2_minima_and_violation_details():
    coarse = np.geomspace(1e4, 2e9, 60)
    details = dict(plane_network=False, violation_details=True)
    plain = document(coarse, target=RIPPLE, output=details).analyze()
    refined = document(coarse, target=RIPPLE, refinement=dict(minima=True), output=details).analyze()
    dense = document(np.geomspace(1e4, 2e9, 4990), target=RIPPLE,
                     refinement=dict(max_added_frequencies=0)).analyze()
    a, b = np.array(refined.checks[0].violations), np.array(dense.checks[0].violations)
    # The dip from 180.5 to 183.2 MHz is now found: six bands, as in the dense sweep.
    assert len(plain.checks[0].violations) == 5 and a.shape == b.shape == (6, 2)
    assert np.max(np.abs(a / b - 1)) < 4e-3                              # 2.1e-3: crossing 1e-3, dense step 2.4e-3
    assert refined.refinement["added_frequencies"] - plain.refinement["added_frequencies"] <= 60   # 28
    rows = refined.checks[0].to_dict(True)["violation_details"]
    assert [row["frequency_hz"] for row in rows] == [list(v) for v in refined.checks[0].violations]
    for row, (low, high) in zip(rows, refined.checks[0].violations):
        inside = refined.frequency[(refined.frequency >= low) & (refined.frequency <= high)]
        assert set(row) == {"frequency_hz", "samples", "widest_gap", "minimum_ohms", "dips"}
        assert row["samples"] == len(inside) and row["dips"] == "refined"
        assert row["widest_gap"] == pytest.approx(np.max(inside[1:] / inside[:-1] - 1), rel=1e-12)
        assert refined.target < row["minimum_ohms"] <= refined.checks[0].maximum
    assert all(row["dips"] == "unsearched" for row in plain.checks[0].to_dict(True)["violation_details"])
    # Out of budget, the dips count as unsearched.
    short = document(coarse, target=RIPPLE, refinement=dict(minima=True, max_added_frequencies=10),
                     output=details).analyze()
    assert not short.refinement["complete"] and short.checks[0].dips == "unsearched"
    # The details appear only when the output field asks for them.
    assert "violation_details" not in refined.checks[0].to_dict()
    silent = execute_saved(document(coarse, target=RIPPLE, refinement=dict(minima=True),
                                    output=dict(plane_network=False, violation_details=False)).dumps())
    assert "violation_details" not in silent["result"]["target"]["checks"][0]
    shown = execute_saved(document(coarse, target=RIPPLE, refinement=dict(minima=True), output=details).dumps())
    assert len(shown["result"]["target"]["checks"][0]["violation_details"]) == 6
    # The result itself says what "refined" does not exclude; without details it carries no notes.
    assert len(shown["result"]["target"]["notes"]) == 1 and "widest_gap" in shown["result"]["target"]["notes"][0]
    assert "notes" not in silent["result"]["target"]
    # A single-sample band, in the function itself.
    check = assess_target(np.array([1.0, 2.0, 4.0]), np.array([0.1, 0.3, 0.1]), 0.2)
    assert check.details == (dict(frequency_hz=[2.0, 2.0], samples=1, widest_gap=0.0, minimum_ohms=0.3),)
    # Minima in the function: a dip above the target is followed, one below it is left to the crossings.
    f = np.geomspace(1.0, 100.0, 9)
    m = np.array([9.0, 7.0, 5.0, 3.0, 1.5, 3.0, 5.0, 7.0, 9.0])
    around = [np.sqrt(f[3] * f[4]), np.sqrt(f[4] * f[5])]
    assert not len(refine_frequencies(f, m, target=1.0)[0])
    np.testing.assert_allclose(refine_frequencies(f, m, target=1.0, minima=True)[0], around)
    assert not len(refine_frequencies(f, m, target=1.0, minima=True, tolerance=1.5)[0])
    # Below the target (1.5 < 1.6) the same two intervals are split as crossings, minima or not.
    np.testing.assert_allclose(refine_frequencies(f, m, target=1.6)[0], around)
    np.testing.assert_array_equal(refine_frequencies(f, m, target=1.6, minima=True)[0],
                                  refine_frequencies(f, m, target=1.6)[0])


def many_ports(count, frequencies, **options):
    shapes = [square(0.005 + 0.01 * (k // 10), 0.004 + 0.008 * (k % 10), 2e-3) for k in range(count)]
    listed = [dict(name=f"p{k}", shape=shape, role="load" if k == 0 else "decap" if k % 3 else "open",
                   model=DECAPS[k % 4] if k and k % 3 else None) for k, shape in enumerate(shapes)]
    return PdnDocument(plane(), listed, np.geomspace(1e5, 1e9, frequencies), solver=dict(method="cavity"),
                       target=dict(kind="impedance", impedance_ohms=0.1, frequency_hz=None), **options)


def test_h3_output_selection_and_size_limits(monkeypatch):
    coarse = np.geomspace(1e4, 2e9, 30)
    full = execute_saved(document(coarse, target=RIPPLE,
                                  output=dict(plane_network=True, violation_details=False)).dumps())["result"]
    lean = execute_saved(document(coarse, target=RIPPLE,
                                  output=dict(plane_network=False, violation_details=False)).dumps())["result"]
    legacy = execute_saved(document(coarse, target=RIPPLE).dumps())["result"]
    assert full == legacy and "plane_network" in full
    assert "plane_network" not in lean and {**lean, "plane_network": full["plane_network"]} == full
    assert len(json.dumps(lean)) < 0.05 * len(json.dumps(full))            # 15 kB against 0.42 MB
    for bad, message in ((dict(plane_network=True), "missing or unknown"),
                         (dict(plane_network=1, violation_details=False), "true or false"),
                         (dict(plane_network=True, violation_details=False, s=True), "missing or unknown")):
        with pytest.raises(ValueError, match=message):
            document(coarse, output=bad)
    # Limits are checked before any mesh or sum, on ports^2 x the most frequencies the run may hold.
    monkeypatch.setattr(PlanePair, "impedance", lambda *a, **k: pytest.fail("solved over the limit"))
    monkeypatch.setattr(PlanePair, "mesh", lambda *a, **k: pytest.fail("meshed over the limit"))
    lean_output = dict(plane_network=False, violation_details=False)
    with pytest.raises(PdnBudgetError, match=r"100 ports at up to 5000 frequencies hold 50000000 impedance values"):
        many_ports(100, 4000, output=lean_output).analyze()
    with pytest.raises(PdnBudgetError, match=r"plane network of 40 ports at up to 400 frequencies holds 640000"):
        many_ports(40, 400, refinement=dict(max_added_frequencies=0)).analyze()
    with pytest.raises(PdnBudgetError, match="set output plane_network to false"):
        many_ports(40, 300, refinement=dict(max_added_frequencies=100)).analyze()


def test_h3_forty_ports_without_the_network_and_the_many_port_sums():
    import sipi.plane_pair as plane_pair
    doc = many_ports(40, 400, refinement=dict(max_added_frequencies=0),
                     output=dict(plane_network=False, violation_details=False))
    result = doc.analyze()
    assert result.z_loaded.shape == (400, 40, 40) and "plane_network" not in result.to_dict()
    # Above 16 ports the mode sums go through matrix products; the einsum gives the same numbers.
    few = many_ports(20, 12, refinement=dict(max_added_frequencies=0))
    fast = few.analyze().plane.z
    try:
        plane_pair._EINSUM_PORTS = 100
        slow = many_ports(20, 12, refinement=dict(max_added_frequencies=0)).analyze().plane.z
    finally:
        plane_pair._EINSUM_PORTS = 16
    assert np.max(np.abs(fast / slow - 1)) < 1e-10                          # 2e-13


def test_h4_documents_without_the_optional_fields_are_unchanged():
    import hashlib
    doc = document([1e4, 1e5, 1e6, 1e7, 1e8, 1e9],
                   target=dict(kind="impedance", impedance_ohms=0.05, frequency_hz=[1e5, 1e8]))
    text = doc.dumps()
    # Canonical bytes and request identity as produced before the optional fields existed.
    assert len(text.encode()) == 4844
    assert hashlib.sha256(text.encode()).hexdigest() == \
        "b4041c8cfde79051d52e0672d9ce67833d93e57d19da479bd0fd1587a74c2e50"
    assert SavedExecutionRequest(text).request_id == \
        "385520360508a4ef93b40974f7dd94fa493740f186713f00e3d108cf3f3af08d"
    data = doc.to_dict()
    assert set(data) == {"schema", "plane_pair", "ports", "frequency_hz", "target", "solver", "refinement",
                         "budgets", "reference_ohms"}
    assert set(data["refinement"]) == {"max_added_frequencies", "tolerance"}
    result = execute_saved(text)["result"]
    assert set(result) == {"model", "method", "frequency_hz", "port_names", "port_roles", "plane_network",
                           "load_ports", "load_impedance_ohms", "target", "refinement", "modes", "mesh",
                           "diagnostics"}
    assert set(result["refinement"]) == {"added_frequencies", "passes", "complete", "tolerance",
                                         "base_frequencies", "band_edges_added"}
    assert set(result["target"]["checks"][0]) == {"port", "passed", "maximum_ohms", "frequency_at_maximum_hz",
                                                  "margin_ohms", "violations_hz"}
    # With the fields, the text round-trips and keeps them.
    extended = document([1e4, 1e5, 1e6, 1e7, 1e8, 1e9],
                        target=dict(kind="impedance", impedance_ohms=0.05, frequency_hz=[1e5, 1e8]),
                        refinement=dict(seed_resonances=True, minima=True),
                        output=dict(plane_network=False, violation_details=True))
    assert PdnDocument.loads(extended.dumps()).dumps() == extended.dumps() == normalize_saved(extended.dumps())
    assert extended.to_dict()["output"] == dict(plane_network=False, violation_details=True)
    assert extended.to_dict()["refinement"] == dict(max_added_frequencies=1000, tolerance=0.01,
                                                    seed_resonances=True, minima=True)
    stripped = extended.to_dict()
    del stripped["output"], stripped["refinement"]["seed_resonances"], stripped["refinement"]["minima"]
    assert PdnDocument.from_dict(stripped).dumps() == text
