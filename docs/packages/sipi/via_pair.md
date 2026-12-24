# Differential via pair (`sipi.differential-via/1`)

[한국어](../../locales/ko/pages/packages/sipi/via_pair.md)

`DifferentialVia` models two identical signal vias, `pitch` apart, that share
one ground-via ring. It returns a four-port `LineNetwork` with ports
`entry_p`, `entry_n`, `exit_p`, `exit_n`; `mixed_mode()` gives the
differential and common-mode ports `d_near`, `d_far`, `c_near`, `c_far`
(Sdd, Scc, Sdc, Scd). Like the [single via](via.md), it records `f_max` and
rejects frequencies above it.

```python
import numpy as np
from sipi import DifferentialVia, DifferentialViaDocument, GroundViaRing, ViaDielectric, ViaMetal

mm = 1e-3
pair = DifferentialVia(
    metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'),
            ViaMetal('L3', 'plane'), ViaMetal('L4', 'signal')],
    dielectrics=[ViaDielectric(0.2*mm, 4.3), ViaDielectric(1.0*mm, 4.5), ViaDielectric(0.2*mm, 4.3)],
    drill_diameter=0.25*mm, pads={'L1': 0.45*mm, 'L4': 0.45*mm},
    antipads={'L2': 0.7*mm, 'L3': 0.7*mm},
    ground_vias=GroundViaRing(count=6, ring_radius=1.4*mm, drill_diameter=0.25*mm),
    entry='L1', exit='L4', pitch=1.0*mm,
)
result = pair.analyze(np.linspace(0, 4e9, 41))
sdd = result.mixed_mode().s[:, :2, :2]      # differential reference 2 * z_ref
[(s.odd_impedance, s.even_impedance) for s in result.sections]
saved = DifferentialViaDocument(pair, np.linspace(0, 4e9, 41)).dumps()
```

`result.sections` holds one `PairSection` per section: `top` and `bottom` [m],
`role` (`'through'` or `'stub'`), the 2x2 `capacitance` [F] and
`inductance_per_length` [H/m], `loss_tangent`, `excess_capacitance` [F] and the
`odd_impedance` and `even_impedance` [ohm]. `result.pair_capacitance` is the
`PairCapacitance` that `pair_capacitance_2d` (or `DifferentialVia.pair_capacitance()`)
returns: the symmetrized vacuum 2x2 `matrix` [F/m], the solve's raw p/n
`asymmetry`, `mesh_nodes` and `coupling` = C'12/C'11.

`pair_capacitance_2d(drill_diameter, pitch, ring)` runs that 2D vacuum solve alone, for
the same pair and ring as above. The matrix is symmetric, its mutual term is negative,
as in any Maxwell capacitance matrix, and `coupling` is its mutual term over its
diagonal term:

```python
from sipi import pair_capacitance_2d

ring = GroundViaRing(count=6, ring_radius=1.4*mm, drill_diameter=0.25*mm)
pair_c = pair_capacitance_2d(0.25*mm, 1.0*mm, ring)
assert pair_c.matrix.shape == (2, 2)
assert np.allclose(pair_c.matrix, pair_c.matrix.T)
assert pair_c.matrix[0, 1] < 0 < pair_c.matrix[0, 0]
assert pair_c.coupling == pair_c.matrix[0, 1]/pair_c.matrix[0, 0]
```

## Geometry

Every `Via` input applies to both barrels: stackup, drill, pads, antipads,
backdrill, entry and exit. `pitch` (keyword, required) is the centre distance;
barrel `p` sits at `x = −pitch/2` and `n` at `+pitch/2`. The ring is centred
between them, `ring_radius` from that centre, with ground vias at
90° + 360°·k/count from the pair axis, so the cross-section is mirror-symmetric.
Antipads are circular per barrel and must not overlap (`pitch` larger than
every pad, antipad and backdrill diameter); every ground via must clear every
pad, antipad and backdrill hole of both barrels. The plane-pair rule of the
single via applies: fewer than four ground vias are rejected when the barrels
enter a cavity between two planes, and results carry the same
[`warnings`](via.md#limits).

## Model

1. **Pair cross-section.** A 2D finite-element solve of the two barrels and
   the ring (same discretization rules as the single-via ring solve, insulated
   far circle) gives the vacuum Maxwell matrix `C'` (2×2) and
   `L' = μ0 ε0 C'⁻¹`. The solve's p/n asymmetry (mesh only, below 1e-4) is
   recorded and then averaged out.
2. **Pads and antipads.** One barrel is solved axisymmetrically, as for the
   single via, with its coaxial wall at the **self radius**
   `r_self = a exp(2π ε0 / C'11)` (the other barrel grounded). Its per-section
   [excess capacitance](via.md#pads-and-antipads) carries pads, antipads,
   barrel ends and backdrill.
3. **Coupled sections.** Each section is a two-conductor TEM line with
   `C = εr h C' + excess·I` (so the diagonal equals the axisymmetric section
   capacitance and the coupling is the 2D one), `L'` above and
   `G = ω tanδ C`. Odd and even impedances are recorded per section.
4. **Assembly.** Sections between the ports are cascaded; the barrels beyond
   each port form a coupled open stub joined in parallel through one ideal
   junction per barrel.

Pads and antipads are shared by both barrels, so the model has no mode
conversion: Sdc and Scd are zero to rounding. Unequal barrels, oval or shared
antipads and rotated rings are not represented.

## Upper frequency

`frequency_limit()` adds a `pair_pitch` rule (pitch + drill ≤ λ/10 in the
highest-permittivity dielectric) to the single-via `return_loop` and
`section_length` rules; the ring diameter normally remains the binding one.

## Saved input

`DifferentialViaDocument` stores `sipi.differential-via/1`: every
`sipi.via/1` field plus `pitch`. A `ViaDocument` refuses a `DifferentialVia`
and the reverse; unknown or missing fields are rejected as for `sipi.via/1`.
`DifferentialViaResult.record()` gives `sipi.differential-via-result/1`
(2D matrix, asymmetry, self radius, sections with C, L', excess and modal
impedances, `f_max` and its basis).

## Validation

- **V4 independent 2D FEM.** Three pairs (pitch 0.8–2 mm, 6–10 ground vias)
  were solved with scikit-fem 12.0.2 (BSD-3-Clause), quadratic elements on a
  separately generated Delaunay mesh
  (`tests/sipi/reference_values/scikit_fem/via_pair_2d.py`; last refinement
  change ≤ 0.004 %). At refinement 0 the self term agrees within 0.087 %
  (gate 0.15 %) and the mutual term within 0.15 % (gate 0.25 %);
  refinement 1 cuts both about fourfold.
- **Single-via limit.** With the ring 0.9 mm outside each barrel, `C'12/C'11`
  falls from −0.19 (pitch 1 mm) to −0.0074 (8 mm), and the p path of the
  four-port approaches a single via built from the same sections
  (difference 2.4e-4 at 2 mm, 2.5e-6 at 8 mm; crosstalk 4.9e-3 → 4.9e-4).
- **V1 limits.** At low frequency
  `Sdd11 → (jω L_d/Zd − (jω C_d + G_d) Zd)/2` with
  `L_d = 2(L'11 − L'12) h_through`, `C_d = Σ (C11 − C12)/2`, `Zd = 2 z_ref`.
- **V7 consistency.** Sdc = Scd = 0 to 1e-12; S reciprocal; lossless pairs
  unitary to 1e-10, lossy ones passive; section diagonals equal the single
  barrel's axisymmetric sections; swapping entry and exit reverses the ports
  exactly.
- **V6 independent propagation.** The independent finite-element full-wave
  analysis of the single-via V6, run only as a separate process and compared
  by results, was extended to pairs (two barrels, odd and even TEM port modes,
  mixed-mode S at the fixture's `Zd`, `Zc`; SIPI renormalized to them) and
  checked three pairs (pitch 1.0 mm with six ground vias at 1.4 mm, the
  example above; 0.8 mm with six at 1.0 mm; 1.6 mm with eight at 1.6 mm) up to
  `f_max` (4.63, 6.66, 4.34 GHz), with criteria registered before the runs.
  Differential: `|ΔSdd11|, |ΔSdd21| ≤ 0.05` and 3° passed in all three,
  worst 0.045 and 2.62°, with the model usable to 5.5–9 GHz. Common mode
  (`|ΔScc11|, |ΔScc21| ≤ 0.05`, judged separately) passed for the 0.8 and
  1.6 mm pairs and failed for the 1.0 mm pair at `f_max` only (`|ΔScc21|`
  0.0506). Differences grow smoothly from low frequency; SIPI's `|Sdd11|` is
  the larger and its phase lags (by 0.17–0.22 of the board's transit time).
  Mesh refinement changed the reference by at most 0.0025. Stored reference:
  `tests/sipi/reference_values/ngsolve/via_pair_fullwave.json`.
