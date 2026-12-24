# Single via on a board (`sipi.via/2`)

[한국어](../../locales/ko/pages/packages/sipi/via_board.md) · [Single via (`sipi.via/1`)](via.md) · [Plane-pair impedance](plane_pair.md)

`BoardVia` is the [single via](via.md) with an optional `board`: the board
outline, what happens at its edge (`rim`) and where the via and its ground vias
sit on it. With a board, the barrel's path through every plane-pair cavity uses
the impedance of that cavity, so the cavity's resonances with the board outline
are part of the result instead of a warning. Without a board, `BoardVia` and
`sipi.via/2` give exactly the `sipi.via/1` result.

```python
import numpy as np
from sipi import (Board, BoardVia, BoardViaDocument, GroundViaRing, PlaneConductor,
                  ViaDielectric, ViaMetal, circle)

mm = 1e-3
via = BoardVia(
    metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'),
            ViaMetal('L3', 'plane'), ViaMetal('L4', 'signal')],
    dielectrics=[ViaDielectric(0.15*mm, 4.0, 0.01), ViaDielectric(0.4*mm, 4.0, 0.01),
                 ViaDielectric(0.15*mm, 4.0, 0.01)],
    drill_diameter=0.25*mm, pads={'L1': 0.5*mm, 'L4': 0.5*mm},
    antipads={'L2': 0.7*mm, 'L3': 0.7*mm},
    ground_vias=GroundViaRing(count=4, ring_radius=0.6*mm, drill_diameter=0.25*mm),
    entry='L1', exit='L4',
    board=Board(circle((0, 0), 4*mm), rim='shorted', via_position=(0, 0),
                ground_start_angle_deg=45),
    plane_conductor=PlaneConductor(conductivity=5.8e7, thickness=35e-6))   # or None
f_max, basis = via.frequency_limit()
result = via.analyze(np.linspace(0, 10e9, 11))
result.network                         # 2-port LineNetwork ('entry', 'exit')
cavity, = result.cavities              # L2-L3: impedance (ohm) per frequency, resonances (Hz)
result.record()['cavities'][0]['resonances_hz']
saved = BoardViaDocument(via, np.linspace(0, 10e9, 11)).dumps()
```

## Input

Every `sipi.via/1` input (see [Input](via.md#input)), plus:

- `board`: `Board(outline, rim, via_position, ground_start_angle_deg=0)`.
  - `outline` is a `circle` or polygon vertices, in metres, in the same
    coordinates as `via_position`.
  - `rim` has no default: `'shorted'` (a via fence or a metal wall joins the
    two planes all along the outline), `'open'` (a bare board edge) or
    `'matched'` (no reflection from the outline, as on an infinite plane pair;
    only a circle centred on the via). A shorted and an open rim move the
    first resonance of a round board of 8 mm radius from 9.5 GHz to about 3 GHz, so the
    choice is the user's.
  - The ground vias sit on the ring around `via_position`, the first at
    `ground_start_angle_deg` from +x, the others at equal steps
    counter-clockwise. The barrel and every ground-via drill circle must lie
    strictly inside the outline.
- `plane_conductor`: `PlaneConductor(conductivity, thickness)` of the plane
  copper; `None` treats the planes as lossless.

A board needs the barrel to cross at least one cavity, that is, two planes
adjacent in the stackup (signal layers between them are allowed). The
four-ground-via rule of `sipi.via/1` still applies.

## Model

A **cavity** is the stack between two planes adjacent in the stackup. Its
thickness is `d = Σ t_i` and its permittivity the series combination of its
layers, `ε_eff = d / Σ (t_i / ε_i)` with `ε_i = ε_r,i (1 − j tanδ_i)`.

The cavity is a [`PlanePair`](plane_pair.md) on the board outline with the
board's rim. The barrel is a conductor port (its drill circle, one potential)
and each ground via a short (V = 0 on its drill circle). The pair's port
impedance `Z_c(f)` is the voltage between the two planes at the barrel per
unit barrel current.

A barrel section of height `h` inside the cavity becomes a π network:

```
shunt Y/2  —  series Z_c h / d  —  shunt Y/2,      Y = jωC (1 − j tanδ)
```

`C` and `tanδ` are the section's capacitance and loss tangent from the same
axisymmetric solve as `sipi.via/1`. The coaxial inductance of that section is
not used. At low frequency `Z_c / (jω)` tends to `μ0 d / (2π) ln(r_eq / a)`,
which is the `sipi.via/1` inductance of the cavity, so the two versions agree
away from the cavity's resonances.

Sections outside cavities keep the `sipi.via/1` coaxial line. This also holds
for sections in a cavity that the barrel enters but does not cross (a backdrill
ending between two planes); such a cavity is recorded as a warning.

At `f = 0`, `Z_c` is the planes' DC sheet resistance spread through the
static field (zero for lossless planes).

The plane-pair mesh is graded from the drill circles (edge `min(drill) / 16`,
growth 0.08 per unit distance). It is sized for the larger of `f_max` and the
highest frequency, with at least 20 cells per wavelength, so results at a
frequency do not depend on the other frequencies of the sweep. `refinement`
halves it with the other meshes.

## Upper frequency

`frequency_limit()` starts from the `sipi.via/1` rules
([Upper frequency](via.md#upper-frequency-and-rejected-inputs)), then:

| criterion | with a board |
| --- | --- |
| `return_loop` | kept only if some barrel section keeps the coaxial return; the crossed cavities replace the ring with the solved plane pair |
| `section_length` | unchanged |
| `cavity_sheet` | each crossed cavity's thickness ≤ wavelength/10: the sheet model takes the field as uniform across the thickness |
| `plane_mesh` | each crossed cavity's mesh cell ≤ wavelength/20; met by construction, recorded for checking |

## Result and record

`analyze()` returns a `BoardViaResult` (a `ViaResult`) with `cavities`, one
`Cavity` per crossed cavity: its planes and heights, `eps_eff`, the section
indices inside it, `impedance` (`Z_c`, ohm, per frequency), `resonances` (Hz,
up to the solved frequency, with the barrel open and the ground vias shorted;
none for a matched rim), plane-mesh nodes and plane-pair warnings.
`record()` is `sipi.via-result/2`: the `sipi.via-result/1` fields plus
`board_rim`, `local_crossing_correction` (`"none"`) and `cavities`.

Warnings with a board:

- The `sipi.via/1` cavity warning is dropped: the cavity is in the model.
- **Open rim, lossless cavity:** the radiation loss of a real open edge is
  outside the model, so resonance peaks are overstated.
- **Barrel ending between two planes:** that cavity keeps the coaxial model.
- **Ring radius ≥ 1.0 mm:** kept, as in `sipi.via/1`.
- Plane-pair warnings (passivity, skin depth, port size), prefixed with the
  cavity. A constant loss tangent is not reported as non-causal: it is the
  dielectric model of the whole via, as in `sipi.via/1`.

## Saved input

`BoardViaDocument(via, frequency, z_ref=50., refinement=0)` stores the
`sipi.via/1` fields with `schema: "sipi.via/2"`, `ground_vias.start_angle_deg`
(only with a board), and two fields that may be `null`:

```json
"board": {"outline": {"circle": {"center": [0, 0], "radius": 0.004}},
          "rim": "shorted", "via_position": [0, 0]},
"plane_conductor": {"conductivity": 5.8e7, "thickness": 3.5e-5}
```

A polygon outline is `{"polygon": [[x, y], ...]}`. `sipi.via/1` documents keep
loading unchanged. Network containers (`sipi.network-assembly`, circuits) accept
`sipi.via/1` only, so a channel with a board via is assembled in Python with
`cascade_networks`.

## Validation (`tests/sipi/test_via_board.py`, `tests/sipi/test_plane_pair_rims.py`)

The criteria below were registered before the model was written. Board: round,
8 mm radius, shorted, via at the centre; stackup L1 / 0.15 / L2 plane / 0.4 / L3
plane / 0.15 / L4 mm, εr 4, drill and ground drill 0.25 mm, ring radius 0.6 mm.

| check | criterion | result |
| --- | --- | --- |
| Shorted 20 × 12 mm rectangle, first five modes | closed form within 0.2 %, smaller after refinement | met |
| Matched round pair (1.5, 3 mm), barrel impedance 0.1–20 GHz | Hankel radial line within 1 % | met |
| Low-frequency `Z_c / (jω)`, four and eight ground vias | `μ0 d / (2π) ln(r_eq / a)` within 0.5 % | met: −0.18 %, −0.005 % |
| Low-frequency `Z_c / (jω)`, three ground vias | 2D electrostatic `C′` of the same shorted rim, `μ0 ε0 d / C′`, within 0.5 % | met: −0.06 % |
| First resonance, four ground vias | annulus TM01 with an `r_eq` inner wall, within 1 % | met: −0.004 % |
| First resonance, eight ground vias | annulus TM01 with an `r_eq` inner wall, within 0.5 % | **NOT MET**: 9.6568 against 9.3496 GHz, +3.3 % |
| No board | equal to `sipi.via/1` (S, record, `f_max`) | met: difference 0 on five stackups |

- Three ground vias: the comparison with `r_eq` is recorded only, −0.75 %.
  `r_eq` describes an insulated far wall; with the rim grounded the ring leaks
  to the rim and an independent 2D electrostatic solve lowers L by 0.75 % (four
  vias 0.18 %, eight vias about 0), so the registered reference was replaced by
  the shorted-rim `C′` before any result. Three ground vias stay outside the
  product rules; the test lifts the four-via rule only to solve the cavity.
- Eight ground vias, found after the verdict: `r_eq` is the barrel-side
  equivalent radius of the ring, but the cavity mode outside the ring sees it
  from outside, closer to the cage radius `R (N b / R)^(1/N)` (0.640 mm against
  `r_eq` 0.509 mm). With four vias the two radii are close (0.573, 0.586 mm).
  A separate post-hoc test compares the first resonance with an independent
  scikit-fem P2 solve of the same eight-hole eigenproblem: −0.006 %
  (tolerance 0.5 %). It does not replace the registered criterion, which stays
  not met.
- Eight ground vias, later investigation (sipi-lab study "BoardVia NOT MET causes",
  2026-12-24): the model's first resonance changes by 2e-5 over two mesh
  refinements and equals independent scikit-fem P1 and P2 solves of the same
  eigenproblem, converged at 9.6571 GHz, within 5e-6. The registered `r_eq`
  annulus is 3.2 % below that value; an annulus gives it only with a 0.676 mm
  wall. The miss is in the reference formula, not in the mesh or the model; the
  registered criterion stays not met.

Stored independent finite-element full-wave results (the plane-pair stackup
above, ports at 50 Ω; these results were known when the model was designed, so
this is a regression check, not blind validation): `|ΔS11|, |ΔS21| ≤ 0.05` and
3° up to 17.23 GHz, resonance centres within 0.5 %, low-frequency L within 3 %.

| structure | result |
| --- | --- |
| round board 8 mm, shorted rim, four ground vias | met: worst 0.030 and 1.74°; resonances 9.493 and 19.766 GHz against 9.50 and 19.77 GHz |
| round board 6 mm, shorted rim, four ground vias | **NOT MET** at one point: 0.307 and −18° at 13.13 GHz; resonance centre met, 13.131 against 13.14 GHz |
| the 8 mm board with tanδ 0.003 and 0.02 | met: worst 0.030 |
| matched rim, ring radius 1.0 and 1.5 mm | S met (worst 0.011); low-frequency L **NOT MET**: −5.6 % and −14.2 %; the large-ring warning stays |

Three-ground-via boards were also compared outside the product rules (the
four-via rule lifted, in the study only): the 8 mm board is **NOT MET** at one
point (0.242 at 9.37 GHz; resonance centres met), so the four-via rule stays;
with a matched rim its low-frequency L is **NOT MET** (−4.2 %).

B4′, a new criterion beside B4 (registered 2026-12-24 before its results; B4 stays not met): the
same matched structures, ring radius 1.0 and 1.5 mm, against a new full-wave reference. In that
reference the feeds sit in a metal can with the port mode grounded on it, and the absorbing
boundary is on the cavity rim only. The criterion is the B4 one: L within 3 % at 1 GHz, and S
within 0.05 at 0.5, 1, 2 and 4 GHz. Result: **undecidable**. The reference missed its own
preregistered feed check (L changed −0.66 % and −0.65 % from a 1 mm to a 2 mm feed, against
0.5 %), so a reliable matched reference was not built. Recorded only: L +0.60 % and +0.20 %,
|ΔS| ≤ 0.008.

Post hoc (after the verdicts): both one-point misses sit on the top of a
lossless resonance whose centre the model places within 0.07 %, where a narrow
peak turns a small frequency offset into a large S difference. The ring L
shortfall is about that of `sipi.via/1` on the same structures (−5.5 %,
−13.9 %), so the cavity sheet is not its cause.

Later investigation of the ring L shortfall (same study, 2026-12-24): the model
is converged (+0.06 % over two refinements) and does not depend on where the
matched rim sits (≤ 0.06 %). The stored matched reference is not converged in
its own fixture. Its absorbing side is 1 mm outside the ring, and its modal
ports absorb every field that is not their own mode. Moving the side from 2.5 to
8 mm lowers its L by 6 %, a 1 mm longer air feed by about 4 %, and 2–7 % of the
power vanishes in the lossless structure (the model's matched rim loses 3e-5).
In a closed-can version of the same fixture, which conserves energy and does not
depend on the feed (mesh change 0.2 %), the model's L is within 1.3 % for both
rings at can radii of 4, 6 and 8 mm. The criterion was registered against the
stored reference and stays not met; the large-ring warning stays.

Blind structures, computed with the full-wave solver after the criteria and
the structures were fixed and before any model result for them (same
criteria at 50 Ω, every point up to each structure's `f_max`):

| structure | `f_max` | result |
| --- | --- | --- |
| rectangular board 20 × 12 mm, via off centre, tanδ 0, 0.003, 0.02 | 10.34 GHz | met: worst 0.018 and 1.06° |
| six layers, two cavities (one with a signal layer inside), round 10 mm | 9.75 GHz | met: worst 0.015 and 0.88°; resonance 7.479 against 7.48 GHz |
| six ground vias, ring radius 1.0 mm, round 8 mm | 6.66 GHz | met: worst 0.007 and 0.41° |
| cavity 1.0 mm thick, round 8 mm | 10.34 GHz | **NOT MET** at one of 150 points: 0.164 and −9.5° at 9.49 GHz; resonance centre met, 9.493 against 9.50 GHz |

The 1.0 mm cavity miss exceeds the limit by more than the reference
solution's refined-mesh uncertainty there (0.036), so it is a miss, not an
undecidable point. Post hoc (after the verdict): it sits on the steep side of a
lossless resonance whose centre is within 0.07 %, like the stored-result
misses.

## Not modelled

- The three-dimensional field where the barrel crosses a plane (antipad hole,
  current crowding): `local_crossing_correction` is `"none"`.
- Coupling of the cavity to other vias, decoupling capacitors or sources on
  the same planes ([`sipi.pdn`](pdn.md) is separate).
- Radiation from an open board edge; a matched rim takes only the
  axisymmetric part of the outgoing wave exactly.
- Ground vias off a single ring.
