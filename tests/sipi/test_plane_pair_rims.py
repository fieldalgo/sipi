# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Plane-pair rims, shorts and conductor ports: closed-form references and consistency.

A1 and A4 are preregistered: their criteria were fixed before the code was written.
"""
import math
import warnings

import numpy as np
import pytest
from scipy.constants import c, epsilon_0, mu_0
from scipy.special import hankel2, j0, j1, y0, y1

from sipi.plane import circle, rectangle_outline
from sipi.plane_pair import PlanePair, PlanePort

MM = 1e-3


# ------------------------------------------------------------------ A1

def test_a1_shorted_rectangle_modes():
    """A1: shorted 20 x 12 mm rectangle, d 0.4 mm, eps_r 4: first five f_mn within 0.2 %, smaller after one refinement."""
    a, b, eps = 20*MM, 12*MM, 4.
    exact = sorted(c/(2*math.sqrt(eps))*math.hypot(m/a, n/b) for m in range(1, 8) for n in range(1, 8))[:5]
    pair = PlanePair(rectangle_outline(0., 0., a, b), .4*MM, eps, conductivity=None, rim='shorted',
                     ports=[PlanePort('p', rectangle_outline(3*MM, 2*MM, 3.4*MM, 2.4*MM))])
    top = exact[-1]*1.02
    modes = pair.modes(top)
    assert len(modes.frequency) >= 5
    error = np.abs(modes.frequency[:5]/exact-1)
    assert np.max(error) <= 2e-3, error
    # One refinement: half the default far and patch edge sizes.
    far = min(max(a, b)/30, c/(math.sqrt(eps)*top)/20)
    edge = min(.4*MM/8, far)
    finer = pair.modes(top, mesh=pair.mesh(far_size=far/2, edge_size=edge/2))
    assert np.max(np.abs(finer.frequency[:5]/exact-1)) < np.max(error)
    closed = pair.modes(top, method='cavity')
    assert closed.frequency[:5] == pytest.approx(exact, rel=1e-12)


# ------------------------------------------------------------------ A4

def _radial_line(f, a, d, eps):
    k = 2*np.pi*np.asarray(f)*np.sqrt(eps)/c
    eta = np.sqrt(mu_0/(epsilon_0*eps))
    return 1j*eta*d*hankel2(0, k*a)/(2*np.pi*a*hankel2(1, k*a))


@pytest.mark.parametrize('radius', [1.5*MM, 3*MM], ids=['1.5mm', '3mm'])
def test_a4_matched_rim_is_an_infinite_plane_pair(radius):
    """A4: matched round pair, barrel at the centre, no ring: Hankel input impedance within 1 %, 0.1-20 GHz."""
    a, d, eps = .125*MM, .4*MM, 4.
    f = np.geomspace(.1e9, 20e9, 15)
    pair = PlanePair(circle((0., 0.), radius, 128), d, eps, conductivity=None, rim='matched',
                     ports=[PlanePort('barrel', circle((0., 0.), a), 'conductor')])
    z = pair.impedance(f, method='direct').z[:, 0, 0]
    exact = _radial_line(f, a, d, eps)
    assert np.max(np.abs(z-exact)/np.abs(exact)) <= 1e-2
    assert _radial_line(1e9, a, d, eps) == pytest.approx(.7894+2.6977j, abs=1e-4)


# ------------------------------------------------------------------ consistency

def _shorted_radial_line(f, a, rb, d, eps):
    k = 2*np.pi*f*np.sqrt(eps)/c
    v = j0(k*a)*y0(k*rb)-y0(k*a)*j0(k*rb)
    dv = -k*(j1(k*a)*y0(k*rb)-y1(k*a)*j0(k*rb))
    return v/(2*np.pi*a*(-dv/(2j*np.pi*f*mu_0*d)))


def test_conductor_port_in_a_shorted_round_pair_is_a_radial_line():
    a, rb, d = .125*MM, 2*MM, .4*MM
    f = np.array([.1e9, 5e9, 20e9, 30e9])
    pair = PlanePair(circle((0., 0.), rb, 128), d, 4., conductivity=None, rim='shorted',
                     ports=[PlanePort('v', circle((0., 0.), a), 'conductor')])
    exact = _shorted_radial_line(f, a, rb, d, 4.)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        modal = pair.impedance(f).z[:, 0, 0]
        direct = pair.impedance(f, method='direct').z[:, 0, 0]
    assert np.max(np.abs(modal/exact-1)) < 4e-3
    assert np.max(np.abs(direct/modal-1)) < 2e-5


def test_shorted_rectangle_cavity_method_matches_modal():
    pair = PlanePair(rectangle_outline(0., 0., 20*MM, 12*MM), .4*MM, 4., conductivity=None, rim='shorted',
                     ports=[PlanePort('p', rectangle_outline(3*MM, 2*MM, 3.6*MM, 2.6*MM)),
                            PlanePort('q', rectangle_outline(14*MM, 7*MM, 14.6*MM, 7.6*MM))])
    f = np.array([.5e9, 3e9, 6e9])
    closed = pair.impedance(f, method='cavity').z
    modal = pair.impedance(f).z
    assert np.max(np.abs(modal-closed)/np.abs(closed)) < 1e-2


def test_shorts_join_the_planes():
    """A short next to a patch port lowers its low-frequency impedance to an inductance."""
    outline = rectangle_outline(0., 0., 10*MM, 10*MM)
    port = PlanePort('p', rectangle_outline(4.8*MM, 4.8*MM, 5.2*MM, 5.2*MM))
    f = np.array([1e6, 1e7])
    open_pair = PlanePair(outline, .2*MM, 4., conductivity=None, ports=[port]).impedance(f).z[:, 0, 0]
    shorted = PlanePair(outline, .2*MM, 4., conductivity=None, ports=[port],
                        shorts=[circle((6*MM, 5*MM), .15*MM)]).impedance(f).z[:, 0, 0]
    assert np.all(open_pair.imag < 0) and np.all(shorted.imag > 0)
    # Z = j omega L / (1 - omega^2 L C): the ratio departs from 10 by omega^2 L C, below 1e-4 here.
    assert shorted[1].imag/shorted[0].imag == pytest.approx(10, rel=1e-4)
