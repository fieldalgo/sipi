# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Target impedance of a small power distribution network on one plane pair.

Run from the repository root:  python examples/sipi/pdn_target_impedance.py

A 100 x 80 mm pair of 35 um copper planes 100 um apart (FR-4-like, causal wideband
dielectric) with a round hole. A device at "ic" draws current; three decoupling
capacitors and a regulator are connected between the planes. The supply is 1.0 V
with 5 % allowed ripple and a 2 A load step, so the target is 25 mohm, judged
from 10 kHz to 100 MHz.

``sipi.pdn`` is experimental and is not exported from ``sipi``. The same input is
the saved document sipi.pdn/1 (``sipi validate`` / ``sipi run``).
"""

import numpy as np

from sipi.dielectric import WidebandDielectric, dielectric_to_dict
from sipi.pdn import PdnDocument


def square(x, y, w):
    return dict(polygon=[[x - w / 2, y - w / 2], [x + w / 2, y - w / 2],
                         [x + w / 2, y + w / 2], [x - w / 2, y + w / 2]])


def decap(capacitance, esr, esl, mounting=0.3e-9):
    return dict(capacitance_f=capacitance, esr_ohms=esr, esl_h=esl, mounting_inductance_h=mounting)


plane_pair = dict(
    outline=dict(polygon=[[0, 0], [0.1, 0], [0.1, 0.08], [0, 0.08]]),
    holes=[dict(circle=dict(center=[0.075, 0.02], radius_m=5e-3, segments=32))],
    separation_m=100e-6,
    dielectric=dielectric_to_dict(WidebandDielectric(4.2, 0.02, 1e9)),
    conductor=dict(conductivity_s_per_m=5.8e7, thickness_m=35e-6, surface_impedance="finite"))
ports = [
    dict(name="ic", shape=square(0.020, 0.020, 2e-3), role="load", model=None),
    dict(name="c1", shape=square(0.026, 0.020, 2e-3), role="decap", model=decap(1e-6, 0.010, 0.5e-9)),
    dict(name="c2", shape=square(0.020, 0.026, 2e-3), role="decap", model=decap(100e-9, 0.020, 0.4e-9)),
    dict(name="c3", shape=square(0.014, 0.020, 2e-3), role="decap", model=decap(10e-9, 0.030, 0.3e-9)),
    dict(name="vrm", shape=square(0.090, 0.070, 2e-3), role="vrm",
         model=dict(resistance_ohms=2e-3, inductance_h=20e-9))]
document = PdnDocument(
    plane_pair, ports, np.geomspace(1e4, 1e9, 200),
    target=dict(kind="ripple", voltage_v=1.0, ripple=0.05, current_step_a=2.0, frequency_hz=[1e4, 1e8]))

result = document.analyze()
check = result.checks[0]
print(f"target {result.target * 1e3:.1f} mohm from {result.band[0]:.0e} to {result.band[1]:.0e} Hz: "
      f"{'passed' if result.passed else 'not met'}")
print(f"largest |Z(ic)| in the band {check.maximum * 1e3:.1f} mohm at {check.frequency_at_maximum / 1e6:.3f} MHz")
for low, high in check.violations:
    print(f"  above the target from {low / 1e6:.3f} to {high / 1e6:.3f} MHz")
info = result.refinement
print(f"{info['base_frequencies']} frequencies given, {info['added_frequencies']} added near peaks and "
      f"crossings in {info['passes']} passes (complete: {info['complete']})")
diagnostics = result.plane.diagnostics
print(f"{diagnostics['modes']['count']} modes on {diagnostics['mesh']['nodes']} nodes; "
      f"warnings: {diagnostics['warnings'] or 'none'}")
print(f"saved document: {len(document.dumps().encode())} bytes of sipi.pdn/1")
