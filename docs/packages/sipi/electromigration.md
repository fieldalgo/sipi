# Relative electromigration indicator

[한국어](../../locales/ko/pages/packages/sipi/electromigration.md) · [Power planes](overview.md#power-planes-dc-voltage-drop-ir-drop) · [DC voltage drop guide](../../power-plane-drop.md)

`sipi.electromigration` compares DC current density and temperature with a
reference condition using Black's equation. **It is a relative indicator, not a
lifetime prediction.** It answers "how much shorter (or longer) is the expected
life here than at the reference condition, for the same metal and process?" and
ranks the regions of a plane by that ratio. It does not give a time to failure.

The module is available as `sipi.electromigration` and is not exported from `sipi`.

## Definition

Black's equation (J. R. Black, *IEEE Trans. Electron Devices* ED-16(4), 338–347,
1969) models the median time to failure under DC current as
`MTTF = A J^(-n) exp(Ea / (k_B T))`. The prefactor `A` depends on the metal, its
process and the failure criterion; dividing by the same expression at a
reference condition removes it:

```text
r(J, T) = MTTF(J, T) / MTTF(J_ref, T_ref)
        = (|J| / J_ref)^(-n) · exp((Ea / k_B) · (1/T − 1/T_ref))
s = 1 / r   (relative failure rate)
```

- `r < 1`: a shorter expected life than at the reference; `r > 1`: longer.
- `J = 0` gives `r = inf` and `s = 0`.
- `k_B` is 8.617333262…e-5 eV/K, exact from the SI definitions (`BOLTZMANN_EV`).
- Only the magnitude of J is used. The equation is for DC; AC or pulsed current
  needs its own averaging assumption, which this module does not make.

## Inputs

| Input | Unit | Accepted | Refused because |
| --- | --- | --- | --- |
| `current_exponent` n | — | 0 < n ≤ 10 | MTTF falls as J^(−n); a negative n is a sign error |
| `activation_energy_ev` Ea | eV | 0.05 ≤ Ea ≤ 3 | a value near 1e-19 is in joules |
| `source` | text | not empty | n and Ea are empirical; say where they come from |
| temperatures T, T_ref | K | 200 ≤ T ≤ 1000 | a value such as 85 is in degrees Celsius |
| `current_density` J_ref | A/m² | > 0, finite | |

There are **no default values** for n, Ea, J_ref or T_ref. n and Ea are fits for
one metal and process; take them from your own data or your supplier. The ranges
above are checks against unit mistakes, not material guidance. J may be in any
unit as long as J and J_ref share it.

## Use

```python
from sipi import PowerPlane, Sink, Source, circle, rectangle_outline
from sipi.electromigration import (BlackParameters, ReferenceCondition, plane_electromigration,
                                   relative_mttf, trace_current_density, via_barrel_current_density)

plane = PowerPlane(
    rectangle_outline(0, 0, 60e-3, 40e-3), thickness=35e-6,
    holes=[rectangle_outline(25e-3, 10e-3, 32e-3, 32e-3)],
    sources=[Source("vrm", circle((6e-3, 6e-3), 2e-3), voltage=1.0)],
    sinks=[Sink("cpu", circle((48e-3, 26e-3), 3e-3), current=10.0),
           Sink("mem", circle((50e-3, 8e-3), 1.5e-3), current=3.0)])
result = plane.solve()

black = BlackParameters(current_exponent=2.0, activation_energy_ev=0.9,
                        source="illustrative values, not material data")
reference = ReferenceCondition(current_density=10e6, temperature=358.15)  # 10 A/mm², 85 °C

em = plane_electromigration(result, black, reference, temperature=358.15)
print(em.mean_relative_rate, em.area_quantile(0.01), em.worst)
print(em.ranking(5))

# closed-form current densities of a trace and a plated via barrel
j_trace = trace_current_density(1.0, width=0.2e-3, thickness=35e-6)
j_via = via_barrel_current_density(1.0, drill_diameter=0.3e-3, plating_thickness=25e-6)
print(relative_mttf([j_trace, j_via], 358.15, black, reference))
```

[`examples/sipi/plane_electromigration.py`](../../../examples/sipi/plane_electromigration.py)
runs this plane at 85 °C and 105 °C. With the illustrative n = 2 and Ea = 0.9 eV
it prints an area-mean rate of 1.27 at 85 °C and 5.94 at 105 °C. The smallest r
is at the regulator contact, which carries all 13 A: 0.0465 and 0.00994.

### `plane_electromigration(result, parameters, reference, *, temperature, temperature_at=None)`

`result` is a `PowerPlane.solve()` result. `temperature` is in kelvin and is one of:

- a scalar for the whole plane;
- one value per mesh node, shape (N,). Each element takes the mean of its three
  nodes, so a nodal temperature from a separate heat solve on the same mesh
  (for example galerkin's steady Joule heating) can be passed as it is;
- one value per element, shape (T,).

When the mesh has as many nodes as elements, give `temperature_at="nodes"` or
`"elements"`.

The returned `PlaneElectromigration` holds per-element `current_density` (|J|,
A/m²), `temperature` (K), `area` (m²), `centroid` (m), `relative_mttf` (r) and
`relative_rate` (s), and:

- `worst`: (element, centroid, r) of the smallest r;
- `mean_relative_rate`: the area-weighted mean of s, `Σ s A / Σ A`;
- `area_quantile(q)`: the r below which the fraction q of the copper area lies.
  Elements are sorted by r and the result is the r of the first element at
  which the cumulative area reaches q of the total (no interpolation);
- `ranking(count)`: the `count` elements with the smallest r.

### Helpers

- `relative_mttf(current_density, temperature, parameters, reference)`: r for
  scalars or arrays.
- `trace_current_density(current, width, thickness)`: `I / (w t)`.
- `via_barrel_current_density(current, drill_diameter, plating_thickness)`:
  `I / (π (r² − (r − t)²))` with `r` the drill radius; a plating of `r` or more is
  a filled via, `I / (π r²)`. The current is assumed uniform over the barrel.

## Mesh and corners

At a re-entrant corner of the copper, |J| grows as ρ^(−1/3) with the distance ρ
to the corner. The largest element |J|, and with it `worst`, increase as the mesh
is refined there and do not converge. A plane load terminal also draws a uniform
current over its contact, so the current density next to a load contact is a
model assumption. Compare meshes with `mean_relative_rate` and `area_quantile`;
read `worst` and `ranking` as locations, and refine before comparing their values.

## Not covered

Lifetime in hours or years; temperature-dependent conductivity coupled to Joule
heating (the temperature is an input); current crowding where a via meets a
plane; short-line (Blech) effects; AC and pulsed current; current through the
copper thickness; several layers.

## Validation (`tests/sipi/test_electromigration.py`)

- The ratio of two conditions agrees with an independent 50-digit decimal
  evaluation within 1e-12 over n ∈ {1, 2, 3.5}, Ea ∈ {0.5, 0.9, 1.2} eV,
  four current ratios and eight temperature pairs.
- r does not change when J and J_ref change unit together or J changes sign; it
  falls strictly as J or T rises and is exactly 1 at the reference.
- The trace and via helpers agree with their closed forms within 1e-14.
- On a uniform strip every element |J| and r agree with `I / (W t)` within 1e-9.
- A nodal temperature linear in x maps to the exact centroid temperature.
- The area-weighted mean and quantile are checked by hand on an uneven mesh.
- On an L-shaped plane (20 × 20 mm less a 10 × 10 mm corner, 5 A turning the
  corner) the smallest r is in an element touching the re-entrant corner.
- Mesh convergence on that plane, n = 2, Ea = 0.9 eV, uniform 358.15 K, with
  (edge_size, far_size) = (h, h). The criteria were fixed before the run.

  | h (mm) | nodes | `mean_relative_rate` | `area_quantile(0.10)` | `area_quantile(0.01)` | `worst` r | max \|J\| (A/mm²) |
  | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | 0.667 | 1601 | 0.8512 | 0.8178 | 0.4040 | 0.127 | 40.1 |
  | 0.333 | 6273 | 0.8522 | 0.8210 | 0.4129 | 0.078 | 51.1 |
  | 0.167 | 24833 | 0.8526 | 0.8203 | 0.4115 | 0.049 | 64.6 |

  From 0.333 to 0.167 mm the mean rate changes by 0.05 % (criterion ≤ 1 %) and
  the 10 % quantile by 0.09 % (≤ 2 %), each less than the step before. The peak
  |J| grows by 1.27 per halving, close to 2^(1/3) = 1.26 of the corner
  singularity, and `worst` keeps falling: it does not converge.
- Each refused input in the table above raises `ValueError` naming the unit.

Results are from Linux. macOS and Windows are not yet verified for this module.
