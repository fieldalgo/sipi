# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Relative electromigration indicator on the power plane of plane_ir_drop.py.

Run from the repository root:  python examples/sipi/plane_electromigration.py

Black's equation is compared with a reference condition of 10 A/mm^2 at
85 degC (358.15 K). The current exponent and activation energy below are
illustrative values for this example, not recommended material data; use the
values fitted for your metal and process. The result is a relative indicator,
not a lifetime prediction.
"""

from sipi import PowerPlane, Sink, Source, circle, rectangle_outline
from sipi.electromigration import (BlackParameters, ReferenceCondition, plane_electromigration,
                                   relative_mttf, via_barrel_current_density)

plane = PowerPlane(
    rectangle_outline(0, 0, 60e-3, 40e-3),
    thickness=35e-6,
    holes=[rectangle_outline(25e-3, 10e-3, 32e-3, 32e-3)],
    sources=[Source("vrm", circle((6e-3, 6e-3), 2e-3), voltage=1.0)],
    sinks=[Sink("cpu", circle((48e-3, 26e-3), 3e-3), current=10.0),
           Sink("mem", circle((50e-3, 8e-3), 1.5e-3), current=3.0)])
result = plane.solve()

black = BlackParameters(current_exponent=2.0, activation_energy_ev=0.9,
                        source="illustrative values for this example")
reference = ReferenceCondition(current_density=10e6, temperature=358.15)

for celsius in (85.0, 105.0):
    em = plane_electromigration(result, black, reference, temperature=celsius + 273.15)
    k, (x, y), r = em.worst
    print(f"{celsius:.0f} degC: area-mean rate {em.mean_relative_rate:.3g}, "
          f"1 % of the area below r = {em.area_quantile(0.01):.3g}, "
          f"worst element r = {r:.3g} at ({x * 1e3:.1f}, {y * 1e3:.1f}) mm")

# one plated via carrying 1 A: 0.3 mm drill, 25 um plating
j_via = via_barrel_current_density(1.0, 0.3e-3, 25e-6)
print(f"via barrel {j_via / 1e6:.1f} A/mm^2, r = {relative_mttf(j_via, 358.15, black, reference):.3g}")
