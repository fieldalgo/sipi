# Electromigration indicator (Black's law, relative)

[한국어](../../locales/ko/pages/packages/sipi/electromigration.md) · [Power planes](overview.md#power-planes-dc-voltage-drop-ir-drop)

`electromigration_indicator` turns a [`PowerPlane`](overview.md#power-planes-dc-voltage-drop-ir-drop) DC
result and a temperature into Black's law as a **ratio to a reference state**, element by element, and names the
worst element. It is a comparison indicator for locating current-crowding hot spots and comparing designs, **not a
lifetime**.

```python
from sipi import electromigration_indicator

r = plane.solve()
em = electromigration_indicator(r, temperature=358.15, current_exponent=2.0, activation_energy=0.7,
                                reference_current_density=1e9, reference_temperature=373.15)
em.worst          # {"element", "centroid", "relative_lifetime", "current_density", "temperature"}
em.relative_lifetime, em.relative_stress
```

## Definition

Black's empirical law gives the median time to failure MTTF = A |J|^(−n) exp(E_a/(k_B T)). The prefactor A is not
known in practice and cancels in a ratio, so it is not an input. Per element:

R_e = MTTF_e / MTTF_ref = (|J_e| / J_ref)^(−n) · exp((E_a/k_B)(1/T_e − 1/T_ref))

- R < 1: a shorter median life than at the reference state (J_ref, T_ref), which the user chooses. R = 1 there.
- Elements without current get R = +inf. They are never the worst.
- `relative_stress` = 1/R.
- k_B = `scipy.constants.k / scipy.constants.e` = 8.617333262145179e-05 eV/K (`BOLTZMANN_EV_PER_K`; both SI
  constants are exact).

| Input | Meaning |
| --- | --- |
| result | an `IRDropResult`; its `current_density` (T, 2) A/m² is used |
| `temperature` | K: a scalar, one value per element (T,), or per node (N,). An element takes the mean of its three nodes |
| `current_exponent` | n, in (0, 10] |
| `activation_energy` | E_a in eV, in [0, 5] |
| `reference_current_density`, `reference_temperature` | J_ref > 0 A/m², T_ref > 0 K |

Material values (n, E_a) and the reference state have no defaults. `relative_lifetime(J, T, ...)` gives the same
ratio for plain arrays: J (T, 2) or (T,); T scalar or (T,), or nodal with `triangles=`.

Refusals (`ValueError`, naming the input):
- a temperature ≤ 0 K or not finite;
- n or E_a out of range;
- a reference ≤ 0;
- a current density that is not finite;
- shapes that do not match the elements or the nodes.

A JAX or PyTorch value raises `TypeError`.

## Validation (`tests/sipi/test_electromigration.py`)

Gates registered 2026-12-07 before the code (openphysics-lab `notes/electromigration-c16-2026-12-07`).

| Gate | Case | Threshold | Measured | |
| --- | --- | --- | --- | --- |
| E1 | uniform strip 20 × 2 mm, 35 µm, 1 A: element J = I/(w t); R against the closed form, T uniform 350 K and nodal T = 330 + 40 x/L K (element T = node mean = value at the centroid) | ≤ 1e-12 | J and R exact to rounding | passed |
| E2 | R = 1 at the reference; J and J_ref scaled together by 1e±6; J → sJ gives R s^n; E_a = 0 | exact; ≤ 1e-15; ≤ 1e-14; exact | as stated | passed |
| E3 | 1000 seeded elements: R decreasing in \|J\| and in T; worst = argmax(n ln\|J\| − E_a/(k_B T)) | as stated | as stated | passed |
| E4 | plate 80r × 20r with an insulating hole of radius r, graded mesh h + 0.2 d, h = r/4, r/8, r/16: worst element within 2h of the points normal to the current; peak \|J\|/J_∞ against 2 (potential flow around a cylinder) | location at every level; ≤ 5 % at r/16 | every level; 2.0240 | passed |
| E4 | the peak ratio increasing strictly over the three levels | 1.84 < 1.92 < 1.97 predicted | 1.9955, 2.0562, 2.0240 | **failed** |
| E5 | refusals | as listed | as listed | passed |

The failed part is recorded here, not tested. Diagnosed after the results (not a gate):
- the peak ratio overshoots 2 at h = r/8 and then falls toward the finite-width value 2.008 (h = r/32: 2.0172);
- the worst element lies 0.6–3.5 % of r from the hole edge, far closer than the h/3 the prediction assumed.

## Limits

- **Not a lifetime.** Black's law is empirical, for steady unidirectional DC. Compare designs or locate hot spots
  only.
- Not modelled: AC or pulsed current, Blech length, thermomigration, stress migration, via geometry factors and
  current inside vias.
- J and T are taken as given, without coupling: the plane's copper is not temperature dependent.
- At re-entrant corners the element current density grows without bound as the mesh is refined. There the worst
  value depends on the mesh, though its location stays at the corner. Near smooth edges the peak settles (E4).
