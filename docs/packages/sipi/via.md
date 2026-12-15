# Single signal via (`sipi.via/1`)

[한국어](../../locales/ko/pages/packages/sipi/via.md)

`Via` models one plated signal via through a planar stackup as a two-port
`LineNetwork` with ports `entry` and `exit`, ready for `cascade_networks`
with trace networks. It is a quasi-static model with a stated upper
frequency: every result records `f_max` and the rule that sets it, and
frequencies above `f_max` are rejected instead of extrapolated.

```python
import numpy as np
from sipi import (Via, ViaMetal, ViaDielectric, GroundViaRing, Backdrill,
                  ViaDocument, cascade_networks)

mm = 1e-3
via = Via(
    metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'signal'),
            ViaMetal('L4', 'plane'), ViaMetal('L5', 'plane'), ViaMetal('L6', 'signal')],
    dielectrics=[ViaDielectric(0.1*mm, 3.7, 0.02), ViaDielectric(0.2*mm, 4.0, 0.02),
                 ViaDielectric(0.3*mm, 4.2, 0.02), ViaDielectric(0.2*mm, 4.0, 0.02),
                 ViaDielectric(0.1*mm, 3.7, 0.02)],
    drill_diameter=0.25*mm,
    pads={'L1': 0.5*mm, 'L3': 0.5*mm},
    antipads={'L2': 0.7*mm, 'L4': 0.7*mm, 'L5': 0.7*mm},
    ground_vias=GroundViaRing(count=6, ring_radius=1.0*mm, drill_diameter=0.25*mm),
    entry='L1', exit='L3',
    backdrill=Backdrill(depth=0.35*mm, diameter=0.4*mm),   # or None
)
f_max, basis = via.frequency_limit()          # checked before any meshing
result = via.analyze(np.linspace(0, 6e9, 61), z_ref=50.)
result.network                                # 2-port LineNetwork ('entry', 'exit')
result.record()                               # JSON-ready: C, sections, r_eq, f_max, basis
saved = ViaDocument(via, np.linspace(0, 6e9, 61)).dumps()
```

`ground_ring_equivalent_radius` and `Via.equivalent_radius()` return an
`EquivalentRadius`: the coaxial wall `radius` [m], the `method` that gave it
(`'acosh'` for one ground via, `'fem2d'` for the 2D solve) and that solve's
`mesh_nodes` (0 for `'acosh'`).

## Input

All lengths are metres. `metals` lists the metal layers **top to bottom**,
each `signal` (pads, traces) or `plane` (ground). Metals have zero thickness.
`dielectrics[i]` is the homogeneous layer between `metals[i]` and
`metals[i+1]` (`eps_r >= 1`, `0 <= tan_delta < 1`). `drill_diameter` is the
barrel's outer diameter. `pads` maps signal layers to pad diameters; the entry
and exit layers need one. `antipads` maps **every** plane to its clearance
diameter. Pads and antipads must be larger than the drill.

`GroundViaRing(count, ring_radius, drill_diameter)` places `count` (1–64)
equally spaced ground vias at centre distance `ring_radius`. They run through
the board and connect every plane. They must not overlap and must lie outside
every pad, antipad and backdrill hole.

`Backdrill(depth, diameter)` removes the barrel from the bottom metal up to
`depth`; the hole (`diameter` > drill) is air. The barrel must still reach
the lower port layer (zero stub is allowed). Pads below the backdrill end are
rejected, and planes there need antipads larger than the backdrill hole.

`entry` and `exit` are different signal layers, in either order; swapping them
reverses the two ports exactly.

## Model

1. **Ground-ring equivalent radius.** The ring is replaced by a coaxial wall
   of radius `r_eq` with the same two-dimensional vacuum capacitance per
   length. For one ground via this is the exact two-cylinder result,
   `ln(r_eq/a) = acosh((d² − a² − b²)/(2ab))`. For two or more, `r_eq` comes
   from a 2D finite-element solve (meshine mesh, shared P1 capacitance) with
   an insulated far circle at 40 ring radii. The thin-wire ring formula is not
   used: it misses the finite ground-via radius by several percent.
2. **Axisymmetric capacitance.** One (r, z) electrostatic solve
   (`galerkin.solve_electrostatics`, `coordinate_system="axisymmetric"`) holds the 1 V
   barrel and pads, the grounded planes with their antipads and the grounded
   wall at `r_eq`; air extends `2 r_eq` above and below the board, with zero
   normal field at its ends (moving these lids from 2 to 8 `r_eq` changes the
   section capacitances by at most 1.1e-5, a tenth of the discretization error or less). The graded tensor grid resolves every metal edge
   down to 1/300 of the smallest feature. The nodal charge is split by height
   into **sections** between consecutive metals the barrel reaches (a
   boundary's charge goes half to each side); the sum equals the total
   capacitance, which is also checked against the field energy.
3. **Sections as lines.** Each section is a uniform TEM line with
   `L' = μ0/(2π) ln(r_eq/a)`, `C' = C_section/length` and
   `G' = ω C' tanδ_eff`, where `tanδ_eff` weights each dielectric by its field
   energy in the section's height band. Conductors are lossless.
4. **Assembly.** Sections between the ports are cascaded. The barrel above
   the upper port and below the lower port (to the bottom metal or the
   backdrill end) are open-circuited stubs, joined in parallel at their port
   with `ideal_junction` and `connect_networks`.

`Via.capacitance(wall_radius)` exposes step 2 alone (total, per-section and
energy capacitance, loss tangents) for a given wall, and
`ground_ring_equivalent_radius(drill_diameter, ring)` exposes step 1. With one
ground via it uses the exact formula and builds no mesh:

```python
from sipi import GroundViaRing, ground_ring_equivalent_radius

ring = GroundViaRing(count=1, ring_radius=1e-3, drill_diameter=0.25e-3)
wall = ground_ring_equivalent_radius(0.25e-3, ring)
assert wall.method == 'acosh' and wall.mesh_nodes == 0  # one ground via: exact, no mesh
print(wall.radius)  # m
```

## Pads and antipads

Pads (signal discs of the given diameter on their layer) and antipads (the
hole in each grounded plane) enter the axisymmetric solve as exact geometry.
Their effect is reported per section as the **excess capacitance**,
`ViaCapacitance.excess` and `ViaSection.excess_capacitance`
(`excess_capacitance_f` in the record): the section's capacitance minus the
uniform coaxial value `2π ε0 εr h / ln(r_eq/a)` of its own dielectric
(`ViaCapacitance.coaxial`). Barrel ends and the backdrill hole contribute to
it as well. A section far from pads and planes has no excess (within 0.1 %).

Checks: growing a 1.2 mm pad to 1.6 mm over a plane 50 µm away (εr = 4)
raises the excess by 1.060 times the parallel-plate value `ε π (ρ2² − ρ1²)/h`,
and by 1.032 times at 25 µm; the difference halves with `h`, as the field
above the pad should, and extrapolates to 1.004. Widening the antipad
underneath from 0.6 to 0.9 mm removes 0.80 of the plate term: the larger hole
perimeter adds edge fringing. In the four-layer reference case the excess changes by
0.3 % between refinements 0 and 1.

## Port reference and barrel ends

Each port is the barrel at its pad layer: the entry and exit pads belong to
the via, and a trace model should start at the pad edge. The barrel stops at
the top metal and at the bottom metal (or the backdrill end). The field
beyond those ends — air above and below the board, or the backdrill hole,
all inside the coaxial wall — ends on the outer pad faces and the barrel end
faces and is part of the end sections. `ViaResult.end_capacitance` (top,
bottom) and the record's `end_capacitance_f` report that share, and
`port_reference` states this definition, so a trace-to-pad model that
already includes it can subtract it instead of counting it twice. Defaults
and values are unchanged. Examples: the symmetric four-layer via of the
tests (0.6 mm pads, ring of four at 1 mm) carries 13.9 fF at each end, 4.3 %
of its 324 fF; the six-layer via with an exit on L3 carries 12.1 fF above
the board and 3.2 fF below its stub. An independent full-wave comparison of
four vias found the model's total C 7–11 % high, mostly this end share
(9–14 % there); with it removed, 2–4 % low remains from the ring-to-wall
approximation, and S-parameters met |ΔS| ≤ 0.05 and 3° up to `f_max`.

## Upper frequency and rejected inputs

`frequency_limit()` returns `f_max` and its basis; `analyze` and `ViaDocument`
reject any frequency above it before meshing. Both rules require an electrical
size of at most a tenth of the wavelength in the highest-permittivity
dielectric:

| criterion | size | why |
| --- | --- | --- |
| `return_loop` | ring diameter `2R + d_ground` | the return current must stay on the ring; larger rings let plane-pair cavity modes through |
| `section_length` | longest barrel section | pad and antipad fringing charge is spread uniformly along a section |

A ground via 10 mm away in FR-4 gives `f_max` of a few hundred MHz, where
plane-pair resonance already invalidates a lumped return. When the barrel
enters a cavity between two planes and fewer than **four** ground (return)
vias surround it, the input is **rejected** before any mesh: with three or
fewer, the board's plane-pair cavity resonances, which depend on its outline
(not part of the input), are not suppressed and govern the return path even
below `f_max` (see [Limits](#limits)). One to three ground vias are accepted
when the barrel crosses at most one plane, where there is no cavity.
This rule is deliberately conservative: rejecting an input whose return path
the model cannot bound is preferred to returning an unqualified network.

## Saved input

`ViaDocument(via, frequency, z_ref=50., refinement=0)` stores
`schema: "sipi.via/1"`, `length_unit: "m"`, `stackup` (`metals`,
`dielectrics`), `drill_diameter`, `pads`, `antipads`, `backdrill` (or `null`),
`ground_vias`, `ports` (`entry`, `exit`), `frequency_hz`, `reference_ohms` and
`mesh.refinement` (0–3; each step halves both meshes). Unknown or missing
fields, duplicate keys, nonfinite numbers, booleans as numbers and
frequencies above `f_max` are rejected. Results are not stored;
`analyze()` recomputes them, and `ViaResult.record()` gives a JSON
`sipi.via-result/1` summary (no S-parameters; use `network.touchstone()`).

## In a channel

Wrap the saved via as `{"kind": "via", "document": ...}` in a
[`sipi.network-assembly/4`](network_assembly.md#version-4-vias) to cascade it
with line extractions; older containers refuse it.

## Validation

- **V1 exact.** The 2D ring solve matches the acosh formula for one ground
  via within 0.1 % in `ln(r_eq/a)` at refinement 0 and improves at 1; with
  thin ground vias it approaches the line-charge ring limit. A section far
  from pads matches the coaxial `2π ε h / ln(r_eq/a)` within 0.1 %. At low
  frequency `S11 → jω(L_through/Z0 − C_total Z0)/2`.
- **V4 independent FEM.** Three stackups (through via with stub, backdrilled
  via, four-layer via with pads) were solved independently with scikit-fem
  12.0.2 (BSD-3-Clause), quadratic elements and a separately written grid
  (`tests/sipi/reference_values/scikit_fem/via_axisymmetric.py`; last
  refinement change ≤ 0.003 %). At refinement 0 the total capacitance agrees
  within 0.17 % (gate 0.2 %) and every section within 0.3 % (gate 0.5 %);
  refinement 1 more than halves the difference.
- **V7 consistency.** Charge equals field energy to 1e-9; sections sum to the
  total; S is reciprocal; lossless vias are unitary to 1e-10 and lossy ones
  passive; mirror-symmetric boards give equal port reflections; swapping
  entry and exit reverses the ports bit for bit.
- **V6 independent propagation.** An independent finite-element full-wave
  analysis, run only as a separate process and compared by results, checked
  four vias (one plane with four ground vias, a plane pair with four and with
  eight, a backdrilled stub) against `|ΔS11|, |ΔS21| ≤ 0.05` and 3° up to
  `f_max` (10.34 GHz there): all passed, worst 0.033 and 1.95°, with the
  model usable to 19–20.7 GHz and the stub's first resonance within +1.2 %.

## Limits

Every result records `warnings` (also in `record()`):

- **Always:** plane-pair cavity resonances of the board outline are outside
  the model; on low-loss dielectrics they can cause large errors in narrow
  bands (about 0.02–0.05 GHz wide) even below `f_max`. In a second
  independent full-wave comparison on an 8 mm board, three return vias gave
  `|ΔS21|` 0.60 and 38° at 9.35–9.39 GHz (`f_max` 10.34 GHz); it still failed
  at tanδ 0.003 (0.066) and passed at tanδ 0.02. Four return vias gave
  `|ΔS11|` 0.073 at 9.49–9.50 GHz without loss and passed below `f_max` at
  tanδ 0.003 (0.036). An infinite plane pair (no cavity) passed up to `f_max`
  with three and four. Hence the four-via rule above; `f_max` is unchanged.
- **Ring radius ≥ 1.0 mm:** the coaxial-wall return underestimates the
  inductance; the same comparison found −5.5 to −8 % at a 1.0 mm ring and
  −13.9 to −18 % at 1.5 mm. The threshold is that measured 1.0 mm; the
  geometries compared are those above, so other drills may differ.

Not modelled: metal thickness, conductor loss, trace-to-pad transitions,
non-functional pads on ground vias, board-outline cavity resonances (warned
about; open rings in a cavity are rejected), and power planes at a potential
other than ground.

A coupled pair of signal vias is modelled by [`DifferentialVia`](via_pair.md).
A via on a board outline, whose plane-pair cavity resonances are part of the
network, is [`BoardVia`](via_board.md) (`sipi.via/2`). The same via solved as an axisymmetric
full-wave problem, for checking this model on a stackup, is [`sipi.via_tm0`](via_tm0.md).
