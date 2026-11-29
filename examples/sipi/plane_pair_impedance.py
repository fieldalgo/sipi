# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Impedance of a power/ground plane pair seen from two ports.

Run from the repository root:  python examples/sipi/plane_pair_impedance.py

A 100 x 80 mm pair of 35 um copper planes, 100 um apart, filled with an FR-4-like
dielectric (eps_r 4.2, loss tangent 0.02 at 1 GHz, causal wideband model). A
rectangular cutout and a round hole pass through both planes. Port "ic" is a
2 mm square patch, port "cap" a 1 mm radius pad. The sweep is 1 MHz to 3 GHz.

``sipi.plane_pair`` is experimental and is not exported from ``sipi``.
"""

import warnings

import numpy as np

from sipi import circle, rectangle_outline
from sipi.dielectric import WidebandDielectric
from sipi.plane_pair import PlanePair, PlanePairWarning, PlanePort

pair = PlanePair(
    rectangle_outline(0, 0, 100e-3, 80e-3),
    separation=100e-6,
    dielectric=WidebandDielectric(4.2, 0.02, 1e9),
    holes=[rectangle_outline(40e-3, 25e-3, 48e-3, 60e-3), circle((75e-3, 20e-3), 5e-3)],
    ports=[PlanePort("ic", rectangle_outline(19e-3, 19e-3, 21e-3, 21e-3)),
           PlanePort("cap", circle((70e-3, 55e-3), 1e-3, n=16))])

frequency = np.geomspace(1e6, 3e9, 400)
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always", PlanePairWarning)
    result = pair.impedance(frequency)
for warning in caught:
    print("warning:", warning.message)

z_ic = np.abs(result.z[:, 0, 0])
z_transfer = np.abs(result.z[:, 1, 0])
capacitance = -1 / (2 * np.pi * frequency[0] * result.z[0, 0, 0].imag)
print(f"plane capacitance from Z at 1 MHz: {capacitance * 1e9:.3f} nF")
minimum = int(np.argmin(z_ic))
print(f"|Z(ic, ic)| minimum {z_ic[minimum] * 1e3:.2f} mohm at {frequency[minimum] / 1e6:.0f} MHz")
resonances = pair.modes(3e9).frequency
print("first resonances (MHz):", ", ".join(f"{f / 1e6:.0f}" for f in resonances[:5]))
print(f"|Z(cap, ic)| at 1 GHz: {np.interp(1e9, frequency, z_transfer) * 1e3:.1f} mohm")
info = result.diagnostics
print(f"{info['modes']['count']} modes on {info['mesh']['nodes']} nodes; "
      f"passive: {info['passivity']['passive']}; "
      f"dielectric Kramers-Kronig mismatch {info['dielectric_kk']['mismatch']:.1e}")

touchstone = result.touchstone(z_ref=50.0)          # text of a .s2p file; nothing is written
print(f"Touchstone text: {len(touchstone.splitlines())} lines")
