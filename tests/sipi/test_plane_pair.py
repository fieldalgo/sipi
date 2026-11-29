# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""sipi.plane_pair: impedance of a power/ground plane pair against closed answers.

V0 assembly: the K, M and port vectors the solver uses against element formulas
   written out here in numpy.
V1 low frequency: Z -> 1 / (j omega C), C = eps0 eps_r A / d, on a plane with a hole.
V2 resonances: the first 12 of a rectangle, f_mn = c / (2 sqrt(eps_r)) sqrt((m/a)^2 + (n/b)^2).
V3 FEM against the rectangle's closed-form mode sum, on three meshes; the mode sum
   itself against a plain double sum written out here.
V4 narrow strip against the open-ended transmission line in closed form.
V5 plane with holes: modes with static correction against one solve per frequency,
   for three mode ratios.
Then the diagnostics, the network conversion and the input checks.

Each tolerance is followed by the value measured when it was set (2026-11-29, Linux,
Python 3.12, pinned engine).
"""

import warnings

import numpy as np
import pytest
from crosscheck import require_tool

from sipi import circle, rectangle_outline
from sipi.dielectric import ConstantDielectric, DebyeDielectric, TabulatedDielectric, WidebandDielectric
from sipi.plane_pair import (C0, EPS0, MU0, PlaneImpedance, PlanePair, PlanePairWarning, PlanePort,
                             _Discretization, dielectric_kk_mismatch)
from sipi.touchstone import loads_touchstone

A, B, D = 100e-3, 80e-3, 100e-6
EPS_R = 4.2
FR4 = WidebandDielectric(EPS_R, 0.02, 1e9)


def square(x, y, w):
    return rectangle_outline(x - w / 2, y - w / 2, x + w / 2, y + w / 2)


def two_port_rectangle(dielectric=FR4, **options):
    return PlanePair(rectangle_outline(0, 0, A, B), D, dielectric,
                     ports=[PlanePort("p1", square(20e-3, 20e-3, 2e-3)),
                            PlanePort("p2", square(70e-3, 50e-3, 2e-3))], **options)


def holed_plane(dielectric=FR4, **options):
    return PlanePair(rectangle_outline(0, 0, A, B), D, dielectric,
                     holes=[rectangle_outline(40e-3, 25e-3, 48e-3, 60e-3), circle((75e-3, 20e-3), 5e-3)],
                     ports=[PlanePort("p1", square(20e-3, 20e-3, 2e-3)),
                            PlanePort("p2", circle((70e-3, 55e-3), 1e-3, n=16))], **options)


def quiet(call, *args, **kwargs):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", PlanePairWarning)
        return call(*args, **kwargs)


def worst(z, reference):
    """Largest |z - reference| / |reference| over the sweep, for Z11, Z21, Z22."""
    error = np.max(np.abs(z - reference) / np.abs(reference), axis=0)
    return error[0, 0], error[1, 0], error[1, 1]


# -- V0 ---------------------------------------------------------------------------------------

def test_v0_assembly_matches_element_formulas():
    pair = holed_plane()
    mesh = pair.mesh()
    disc = _Discretization(mesh, ["p1", "p2"])
    p, t = mesh.nodes, mesh.triangles
    n = len(p)
    k, m, lumped = np.zeros((n, n)), np.zeros((n, n)), np.zeros(n)
    loads = {name: np.zeros(n) for name in ("port:p1", "port:p2")}
    for tri, region in zip(t, mesh.regions):
        (x1, y1), (x2, y2), (x3, y3) = p[tri]
        area = 0.5 * ((x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1))
        bb = np.array([y2 - y3, y3 - y1, y1 - y2])
        cc = np.array([x3 - x2, x1 - x3, x2 - x1])
        k[np.ix_(tri, tri)] += (np.outer(bb, bb) + np.outer(cc, cc)) / (4 * area)
        m[np.ix_(tri, tri)] += area / 12 * (np.ones((3, 3)) + np.eye(3))
        lumped[tri] += area / 3
        name = mesh.region_names[region]
        if name in loads:
            loads[name][tri] += area / 3
    scale = lambda x: np.max(np.abs(x))
    assert scale(disc.K.toarray() - k) / scale(k) < 1e-13                       # 3.1e-16
    blended = 0.5 * m + 0.5 * np.diag(lumped)
    assert scale(disc.M.toarray() - blended) / scale(blended) < 1e-13           # 4.7e-16
    for column, name in enumerate(("port:p1", "port:p2")):
        expected = loads[name] / loads[name].sum()
        assert scale(disc.B[:, column] - expected) / scale(expected) < 1e-13    # 2.8e-16
    assert disc.B.sum(axis=0) == pytest.approx([1, 1], rel=1e-14)
    assert disc.area == pytest.approx(lumped.sum(), rel=1e-13)


# -- V1 ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("method", ["modal", "direct"])
def test_v1_low_frequency_is_the_plane_capacitance(method):
    pair = PlanePair(rectangle_outline(0, 0, A, B), D, EPS_R, conductivity=None,
                     holes=[rectangle_outline(40e-3, 25e-3, 48e-3, 60e-3)],
                     ports=[PlanePort("p1", square(20e-3, 20e-3, 2e-3)),
                            PlanePort("p2", square(70e-3, 50e-3, 2e-3))])
    f = np.array([1e2, 1e3, 1e4])
    capacitance = EPS0 * EPS_R * (A * B - 8e-3 * 35e-3) / D
    z = pair.impedance(f, method=method).z
    expected = 1 / (2j * np.pi * f * capacitance)
    # The departure is the plane inductance, omega^2 L C: it grows as f^2.
    departure = np.max(np.abs(z / expected[:, None, None] - 1), axis=(1, 2))
    assert departure[2] < 3e-9 and departure[0] < 3e-13                         # 1.15e-9, 1.15e-13 (both)
    assert departure[2] / departure[0] == pytest.approx(1e4, rel=1e-2)          # 0.9986e4
    assert np.all(z.real == 0)


# -- V2 ---------------------------------------------------------------------------------------

def rectangle_resonances(count, eps_r=EPS_R):
    k = sorted(np.hypot(m * np.pi / A, n * np.pi / B) for m in range(12) for n in range(12))[1:count + 1]
    return np.array(k), np.array(k) * C0 / (2 * np.pi * np.sqrt(eps_r))


def test_v2_rectangle_resonances():
    pair = two_port_rectangle(EPS_R, conductivity=None)
    _, f_exact = rectangle_resonances(12)
    errors = []
    for far_size in (4e-3, 2e-3, 1e-3):
        modes = pair.modes(1.02 * f_exact[-1], far_size=far_size)
        assert len(modes.frequency) >= 12
        np.testing.assert_allclose(modes.frequency, modes.wavenumber * C0 / (2 * np.pi * np.sqrt(EPS_R)),
                                   rtol=1e-13)
        errors.append(float(np.max(np.abs(modes.frequency[:12] / f_exact - 1))))
    assert errors[0] < 5e-4 and errors[1] < 1e-4 and errors[2] < 2e-5            # 1.9e-4, 3.6e-5, 6.6e-6
    assert errors[0] > errors[1] > errors[2]
    # The default mesh (20 cells per shortest wavelength, at most extent / 30).
    default = pair.modes(1.02 * f_exact[-1])
    assert np.max(np.abs(default.frequency[:12] / f_exact - 1)) < 2e-4           # 6.2e-5


def test_v2_closed_form_modes_and_reuse_of_the_mode_solve():
    pair = two_port_rectangle(EPS_R, conductivity=None)
    _, f_exact = rectangle_resonances(12)
    closed = pair.modes(1.001 * f_exact[-1], method="cavity")
    np.testing.assert_allclose(closed.frequency, f_exact, rtol=1e-13)
    assert len(pair.modes(0.999 * f_exact[0], method="cavity").frequency) == 0
    # After a sweep, modes() with the same mode_ratio reads the modes the sweep solved for.
    mesh = pair.mesh(far_size=2e-3)
    pair.impedance(np.array([1e8, 2.5e9]), mesh=mesh, mode_ratio=3.0)
    solved = pair._solved[1]._modes
    fem = pair.modes(2.5e9, mesh=mesh, mode_ratio=3.0)
    assert pair._solved[1]._modes is solved
    exact = f_exact[f_exact <= 2.5e9]
    assert len(fem.frequency) == len(exact) == 10
    assert np.max(np.abs(fem.frequency / exact - 1)) < 1e-4                      # 2.8e-5
    for bad in (dict(method="direct"), dict(mode_ratio=0.5), dict(method="cavity", mesh=mesh)):
        with pytest.raises(ValueError):
            pair.modes(2.5e9, **bad)
    with pytest.raises(ValueError, match='"cavity" needs'):
        holed_plane(4.2).modes(2.5e9, method="cavity")


def test_v2_dispersive_resonance_solves_its_own_permittivity():
    pair = two_port_rectangle()
    modes = pair.modes(2.5e9)
    eps = FR4.permittivity(modes.frequency).real
    np.testing.assert_allclose(modes.frequency, modes.wavenumber * C0 / (2 * np.pi * np.sqrt(eps)),
                               rtol=1e-12)
    assert eps[0] > eps[-1] > EPS_R - 0.2


# -- V3 ---------------------------------------------------------------------------------------

def plain_cavity_sum(pair, f, m_max, n_max):
    """Z of a rectangular pair by the textbook double sum, term by term."""
    w = 2 * np.pi * f
    zs = 1j * w * MU0 * pair.separation + 2 * (1 + 1j) * np.sqrt(w * MU0 / (2 * pair.conductivity))
    ys = 1j * w * EPS0 * pair.dielectric.permittivity(f) / pair.separation
    boxes = [(np.min(p.shape, axis=0), np.max(p.shape, axis=0)) for p in pair.ports]
    z = np.zeros((len(f), 2, 2), dtype=complex)
    for m in range(m_max + 1):
        for n in range(n_max + 1):
            norm = (1 if m == 0 else 2) * (1 if n == 0 else 2) / (A * B)
            c = []
            for low, high in boxes:
                (x, y), (wx, wy) = (low + high) / 2, high - low
                c.append(np.cos(m * np.pi * x / A) * np.sinc(m * wx / (2 * A))
                         * np.cos(n * np.pi * y / B) * np.sinc(n * wy / (2 * B)))
            lam = (m * np.pi / A) ** 2 + (n * np.pi / B) ** 2
            z += norm * np.outer(c, c)[None] / (lam / zs + ys)[:, None, None]
    return z


def test_v3_cavity_sum_matches_a_plain_double_sum_and_converges():
    pair = two_port_rectangle()
    f = np.array([1e6, 2.3e8, 7.5e8, 1.1e9, 3e9])
    result = quiet(pair.impedance, f, method="cavity", cavity_lobes=1)
    info = result.diagnostics["modes"]
    assert (info["m_max"], info["n_max"]) == (100, 80)
    plain = plain_cavity_sum(pair, f, 100, 80)
    # The solver expands modes beyond 30 k_max to third order; the plain sum does not.
    assert max(worst(result.z, plain)) < 1e-12                                   # 8.2e-15
    lobes = [quiet(pair.impedance, f, method="cavity", cavity_lobes=n) for n in (4, 8, 16, 32)]
    change = [max(worst(a.z, b.z)) for a, b in zip(lobes, lobes[1:])]
    assert change[0] < 3e-4 and change[1] < 4e-5 and change[2] < 5e-6            # 9.1e-5, 1.2e-5, 1.5e-6
    estimate = [r.diagnostics["modes"]["static_change_from_half"] for r in lobes]
    assert estimate[1] < 1e-4 and estimate[1] > estimate[2] > estimate[3]        # 3.0e-5 at the default
    assert lobes[1].diagnostics["modes"]["count"] == 801 * 641 - 1


def test_v3_fem_converges_to_the_cavity_sum():
    pair = two_port_rectangle()
    f = np.geomspace(1e6, 3e9, 120)
    reference = quiet(pair.impedance, f, method="cavity", cavity_lobes=32).z
    errors = []
    for far_size, edge_size, grade in ((4e-3, 5e-4, 0.2), (2e-3, 2.5e-4, 0.1), (1e-3, 1.25e-4, 0.05)):
        mesh = pair.mesh(far_size=far_size, edge_size=edge_size, grade=grade)
        errors.append(worst(quiet(pair.impedance, f, mesh=mesh).z, reference))
    errors = np.array(errors)
    # Largest error over the sweep, for Z11, Z21, Z22. It sits at the sharp minima and maxima
    # of |Z|, where a shift of the resonance by a fraction of its width shows in full.
    #   [0.0997 0.0274 0.1222], [0.0259 0.0074 0.0320], [0.0065 0.0015 0.0080]
    assert np.all(errors[0] > 2.5 * errors[1]) and np.all(errors[1] > 2.5 * errors[2])
    assert errors[2, 1] < 4e-3 and max(errors[2, 0], errors[2, 2]) < 2e-2
    # The default mesh: the same largest errors, and the median over the sweep.
    default = quiet(pair.impedance, f)
    largest = worst(default.z, reference)
    median = np.median(np.abs(default.z - reference) / np.abs(reference), axis=0)
    assert max(largest[0], largest[2]) < 0.1 and largest[1] < 0.02               # 0.035, 0.044; 0.0065
    assert np.max(median) < 3e-4                                                 # 9.4e-5 (Z11, Z22), 6.5e-7 (Z21)


# -- V4 ---------------------------------------------------------------------------------------

def strip_line(pair, f, length, width, patch):
    """Open-ended line of the pair's Zs, Ys with end patches of length ``patch``."""
    w = 2 * np.pi * f
    zs = 1j * w * MU0 * pair.separation + 2 * (1 + 1j) * np.sqrt(w * MU0 / (2 * pair.conductivity))
    ys = 1j * w * EPS0 * pair.dielectric.permittivity(f) / pair.separation
    g, z0 = np.sqrt(zs * ys), np.sqrt(zs / ys) / width
    # Green's function Z0 cosh(g x<) cosh(g (L - x>)) / sinh(g L), averaged over the patches.
    z21 = z0 / np.sinh(g * length) * (np.sinh(g * patch) / (g * patch)) ** 2
    z11 = z0 / (np.sinh(g * length) * patch ** 2 * g) * (
        patch * np.sinh(g * length) + (np.cosh(g * (2 * patch - length)) - np.cosh(g * length)) / (2 * g))
    return z11, z21


@pytest.mark.parametrize("method", ["modal", "direct"])
def test_v4_narrow_strip_is_an_open_ended_line(method):
    length, width, patch = 100e-3, 2e-3, 2e-3
    pair = PlanePair(rectangle_outline(0, 0, length, width), D, FR4,
                     ports=[PlanePort("near", rectangle_outline(0, 0, patch, width)),
                            PlanePort("far", rectangle_outline(length - patch, 0, length, width))])
    f = np.geomspace(1e6, 3e9, 60)
    z11, z21 = strip_line(pair, f, length, width, patch)
    errors = []
    for size in (1e-3, 0.5e-3, 0.25e-3):
        z = quiet(pair.impedance, f, method=method, far_size=size, edge_size=size).z
        errors.append([np.max(np.abs(z[:, 0, 0] / z11 - 1)), np.max(np.abs(z[:, 1, 0] / z21 - 1)),
                       np.max(np.abs(z[:, 1, 1] / z11 - 1))])
    errors = np.array(errors)
    # Z11, Z21, Z22 (modal; direct within 7 %):
    #   [1.42e-2 1.41e-3 1.23e-2], [3.17e-3 2.68e-4 3.85e-3], [8.41e-4 4.62e-5 8.80e-4]
    assert np.all(errors[0] > 2.5 * errors[1]) and np.all(errors[1] > 2.5 * errors[2])
    assert max(errors[2, 0], errors[2, 2]) < 2.5e-3 and errors[2, 1] < 1.5e-4


# -- V5 ---------------------------------------------------------------------------------------

def test_v5_modes_with_static_correction_match_the_direct_solve():
    pair = holed_plane()
    f = np.geomspace(1e6, 3e9, 200)
    mesh = pair.mesh(far_size=2.4e-3)
    direct = quiet(pair.impedance, f, mesh=mesh, method="direct").z
    errors, counts = [], []
    for ratio in (1.3, 2.0, 3.0):
        modal = quiet(pair.impedance, f, mesh=mesh, mode_ratio=ratio)
        errors.append(max(worst(modal.z, direct)))
        counts.append(modal.diagnostics["modes"]["count"])
    assert counts == sorted(counts) and counts[0] < counts[2] / 3                # 22, 49, 103 modes
    assert errors[0] < 6e-2 and errors[1] < 3e-3 and errors[2] < 2e-4            # 2.3e-2, 1.03e-3, 7.3e-5
    # A small mesh takes every mode and then equals the direct solve to rounding.
    small = PlanePair(rectangle_outline(0, 0, 20e-3, 10e-3), D, FR4,
                      ports=[PlanePort("p", square(5e-3, 5e-3, 2e-3))])
    coarse = small.mesh(far_size=2e-3, edge_size=1e-3)
    assert coarse.num_nodes <= 600
    modal = quiet(small.impedance, f, mesh=coarse)
    assert modal.diagnostics["modes"]["all_mesh_modes"]
    exact = quiet(small.impedance, f, mesh=coarse, method="direct").z
    assert np.max(np.abs(modal.z / exact - 1)) < 1e-10                           # 4.6e-14
    # The 600-node mesh hands back all its modes; modes() keeps those in the asked band.
    assert len(small.modes(3e9, mesh=coarse).frequency) == 0
    resonances = small.modes(5e9, mesh=coarse).frequency
    assert len(resonances) == 1 and resonances[0] == pytest.approx(3.67e9, rel=1e-2)   # (1, 0)


# -- diagnostics ------------------------------------------------------------------------------

def test_kk_mismatch_of_dielectric_models():
    # Constant loss tangent over D decades: (2/pi) ln(10) tan_delta D, in closed form.
    constant = ConstantDielectric(4.2, 0.02)
    for decades in (1, 3, 6):
        expected = (2 / np.pi) * np.log(10) * 0.02 * decades
        measured = dielectric_kk_mismatch(constant, 1e3, 1e3 * 10 ** decades)
        assert measured == pytest.approx(expected, rel=1e-9)                     # 1e-13
    # Causal models: Debye (one pole inside the band) and the wideband log relaxation.
    debye = DebyeDielectric(3.0, (1.2,), (3e8,))
    assert -debye.permittivity(3e8).imag > 0.5
    assert dielectric_kk_mismatch(debye, 1e6, 1e10) < 1e-10                      # 4.0e-14
    assert dielectric_kk_mismatch(FR4, 1e3, 1e10) < 1e-10                        # 9.8e-15
    assert dielectric_kk_mismatch(FR4, 1e9, 1e9) == 0.0
    with pytest.raises(ValueError):
        dielectric_kk_mismatch(FR4, 1e9, 1e6)


def test_diagnostics_and_warnings():
    pair = two_port_rectangle(ConstantDielectric(4.2, 0.02))
    f = np.geomspace(1e5, 3e9, 40)
    with pytest.warns(PlanePairWarning) as caught:
        result = pair.impedance(f, method="cavity")
    text = [str(w.message) for w in caught]
    assert text == result.diagnostics["warnings"] and len(text) == 2
    assert "Kramers-Kronig" in text[0] and "skin depth" in text[1]
    kk = result.diagnostics["dielectric_kk"]["mismatch"]
    assert kk == pytest.approx((2 / np.pi) * np.log(3e4) * 0.02, rel=2e-2)
    skin = result.diagnostics["skin_depth"]
    assert skin["thickness_frequency"] == pytest.approx(1 / (np.pi * MU0 * 5.8e7 * 35e-6 ** 2), rel=1e-12)
    assert skin["thickness_frequency"] == pytest.approx(3.565e6, rel=1e-3)
    assert skin["samples_below"] == int(np.sum(f < skin["thickness_frequency"]))
    assert result.diagnostics["passivity"]["passive"]
    port = result.diagnostics["ports"]["p1"]
    wavelength = C0 / (3e9 * np.sqrt(4.2))
    assert port["size"] == pytest.approx(2e-3) and port["triangles"] is None
    assert port["size_over_wavelength"] == pytest.approx(2e-3 / wavelength, rel=1e-12)

    # Causal dielectric, thick copper, sweep above the crossover: no warnings.
    clean = two_port_rectangle(thickness=70e-6)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = clean.impedance(np.geomspace(1e6, 3e9, 40))
    assert result.diagnostics["warnings"] == []
    assert result.diagnostics["dielectric_kk"]["mismatch"] < 1e-4
    assert result.diagnostics["ports"]["p1"]["triangles"] > 30
    assert result.diagnostics["mesh"]["longest_edge_over_wavelength"] < 0.07

    # Lossless planes and dielectric: Re(Z) = 0, reported passive.
    lossless = two_port_rectangle(4.2, conductivity=None)
    result = lossless.impedance(np.geomspace(1e6, 3e9, 40))
    assert result.diagnostics["warnings"] == []
    assert np.max(np.abs(result.z.real)) <= 1e-9 * np.max(np.abs(result.z))
    assert result.diagnostics["skin_depth"] == {"thickness_frequency": None, "samples_below": 0, "model": None}
    assert result.diagnostics["dielectric_kk"]["mismatch"] == 0.0

    # A port a quarter wavelength across.
    wide = PlanePair(rectangle_outline(0, 0, A, B), D, 4.2, conductivity=None,
                     ports=[PlanePort("big", square(50e-3, 40e-3, 12e-3))])
    with pytest.warns(PlanePairWarning, match="port 'big' is 0.246 of the shortest wavelength"):
        wide.impedance([3e9], method="cavity")

    # A table cannot be evaluated outside its range: reported, not guessed.
    table = TabulatedDielectric((1e6, 1e9, 3e9), (4.3, 4.2, 4.15), (0.08, 0.084, 0.085))
    result = quiet(two_port_rectangle(table).impedance, [1e6, 1e9, 3e9], method="cavity")
    assert result.diagnostics["dielectric_kk"]["mismatch"] is None
    assert "cannot be evaluated" in result.diagnostics["dielectric_kk"]["reason"]


def test_lossy_pair_is_passive_and_loss_lowers_the_resonance_peak():
    f = np.geomspace(1e6, 3e9, 300)
    lossy = quiet(two_port_rectangle().impedance, f)
    assert lossy.diagnostics["passivity"]["passive"]
    assert lossy.diagnostics["passivity"]["min_eigenvalue_ratio"] > 0
    lossless = two_port_rectangle(4.2, conductivity=None).impedance(f, mesh=two_port_rectangle().mesh())
    assert np.max(np.abs(lossy.z)) < np.max(np.abs(lossless.z))
    assert np.allclose(lossy.z, lossy.z.swapaxes(1, 2), rtol=0, atol=0)


# -- network conversion -----------------------------------------------------------------------

def test_network_and_touchstone():
    pair = two_port_rectangle()
    f = np.geomspace(1e6, 3e9, 25)
    result = quiet(pair.impedance, f, method="cavity")
    assert isinstance(result, PlaneImpedance) and result.port_names == ("p1", "p2")
    assert not result.z.flags.writeable
    network = result.network(50.0)
    eye = np.eye(2)
    expected = np.array([(z - 50 * eye) @ np.linalg.inv(z + 50 * eye) for z in result.z])
    np.testing.assert_allclose(network.s, expected, rtol=1e-11, atol=1e-13)
    # Back to Z from S.
    back = np.array([50 * (eye + s) @ np.linalg.inv(eye - s) for s in network.s])
    np.testing.assert_allclose(back, result.z, rtol=1e-7)
    # Unequal references agree with the validated reference change of LineNetwork.
    np.testing.assert_allclose(result.network([10.0, 75.0]).s, network.renormalized([10.0, 75.0]).s,
                               rtol=1e-10, atol=1e-13)
    assert np.max(np.linalg.svd(network.s, compute_uv=False)) <= 1 + 1e-12
    loaded = loads_touchstone(result.touchstone(50.0), port_names=result.port_names)
    np.testing.assert_array_equal(loaded.frequency, f)
    np.testing.assert_allclose(loaded.s, network.s, rtol=1e-15, atol=0)
    assert loaded.port_names == ("p1", "p2")


def test_network_agrees_with_scikit_rf():
    skrf = require_tool("scikit-rf")
    result = quiet(two_port_rectangle().impedance, np.geomspace(1e6, 3e9, 25), method="cavity")
    reference = skrf.network.z2s(np.array(result.z), z0=np.array([10.0, 75.0]), s_def="power")
    np.testing.assert_allclose(result.network([10.0, 75.0]).s, reference, rtol=1e-10, atol=1e-13)


# -- input checks -----------------------------------------------------------------------------

def test_input_checks():
    outline = rectangle_outline(0, 0, A, B)
    port = PlanePort("p", square(20e-3, 20e-3, 2e-3))
    for bad in (0.0, -1e-4, np.nan, True):
        with pytest.raises(ValueError, match="separation"):
            PlanePair(outline, bad, 4.2, ports=[port])
    for bad in (0.5, np.nan, "fr4", True, 4.2 - 0.1j):
        with pytest.raises(ValueError, match="dielectric"):
            PlanePair(outline, D, bad, ports=[port])
    with pytest.raises(ValueError, match="conductivity"):
        PlanePair(outline, D, 4.2, ports=[port], conductivity=0.0)
    with pytest.raises(ValueError, match="thickness"):
        PlanePair(outline, D, 4.2, ports=[port], thickness=0.0)
    with pytest.raises(ValueError, match="at least one PlanePort"):
        PlanePair(outline, D, 4.2)
    with pytest.raises(ValueError, match="unique"):
        PlanePair(outline, D, 4.2, ports=[port, PlanePort("p", square(50e-3, 50e-3, 2e-3))])
    with pytest.raises(ValueError, match="port 'q' touches or overlaps port 'p'"):
        PlanePair(outline, D, 4.2, ports=[port, PlanePort("q", square(21e-3, 20e-3, 2e-3))])
    with pytest.raises(ValueError, match="port 'p' touches or overlaps hole 0"):
        PlanePair(outline, D, 4.2, ports=[port], holes=[square(20e-3, 20e-3, 6e-3)])
    with pytest.raises(ValueError, match="port 'q' must lie strictly inside"):
        PlanePair(outline, D, 4.2, ports=[PlanePort("q", square(A, 20e-3, 2e-3))])
    with pytest.raises(ValueError, match="hole 0 must lie strictly inside"):
        PlanePair(outline, D, 4.2, ports=[port], holes=[rectangle_outline(0, 30e-3, 5e-3, 40e-3)])
    with pytest.raises(ValueError, match="not a circle"):
        PlanePair(circle((0, 0), 10e-3), D, 4.2, ports=[PlanePort("q", [(9e-3, 0), (10e-3, 0), (9e-3, 1e-3)])])
    with pytest.raises(ValueError, match="simple polygon"):
        PlanePair([(0, 0), (A, B), (A, 0), (0, B)], D, 4.2, ports=[port])

    pair = PlanePair(outline, D, 4.2, ports=[port])
    for bad in ([0.0, 1e9], [1e9, 1e8], [], [-1.0]):
        with pytest.raises(ValueError, match="frequency"):
            pair.impedance(bad)
    with pytest.raises(ValueError, match="method"):
        pair.impedance([1e9], method="fdtd")
    with pytest.raises(ValueError, match="mode_ratio"):
        pair.impedance([1e9], mode_ratio=0.5)
    with pytest.raises(ValueError, match="either a mesh or mesh options"):
        pair.impedance([1e9], mesh=pair.mesh(), far_size=1e-3)
    with pytest.raises(ValueError, match="uses no mesh"):
        pair.impedance([1e9], method="cavity", far_size=1e-3)
    with pytest.raises(ValueError, match="edge_size <= far_size"):
        pair.mesh(edge_size=5e-3, far_size=1e-3)
    other = PlanePair(outline, D, 4.2, ports=[PlanePort("other", square(20e-3, 20e-3, 2e-3))])
    with pytest.raises(ValueError, match="no region 'port:p'"):
        pair.impedance([1e9], mesh=other.mesh())
    with pytest.raises(ValueError, match='"cavity" needs'):
        holed_plane(4.2).impedance([1e9], method="cavity")
    with pytest.raises(ValueError, match="would take"):
        PlanePair(outline, D, 4.2, ports=[PlanePort("tiny", square(20e-3, 20e-3, 20e-6))]).impedance(
            [1e9], method="cavity")

    class Gain:
        def permittivity(self, frequency):
            return np.full(np.shape(frequency), 4.2 + 0.1j)

    with pytest.raises(ValueError, match="eps'' >= 0"):
        PlanePair(outline, D, Gain(), ports=[port]).impedance([1e9], method="cavity")


def test_circular_outline_and_port():
    radius = 30e-3
    pair = PlanePair(circle((0, 0), radius, n=64), D, 4.2, conductivity=None,
                     ports=[PlanePort("centre", circle((0, 0), 1e-3, n=16))])
    # A centred port drives only the axisymmetric modes: J0'(k r) = 0, k r = 3.8317, 7.0156.
    modes = pair.modes(6e9, far_size=1e-3)
    z = pair.impedance(np.array([1e5]), far_size=1e-3)
    area = np.pi * radius ** 2
    k = modes.wavenumber * radius
    assert abs(k[np.argmin(np.abs(k - 3.8317))] / 3.8317060 - 1) < 2e-4          # 4.6e-5
    assert abs(k[np.argmin(np.abs(k - 7.0156))] / 7.0155867 - 1) < 2e-4          # 2.2e-5
    # The meshed outline is a polygon inscribed in the circle, so its area is a little smaller.
    assert abs(z.z[0, 0, 0] * 2j * np.pi * 1e5 * EPS0 * 4.2 * area / D - 1) < 3e-4   # 1.0e-4
