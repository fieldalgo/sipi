# Saved lines with panel currents by default

[한국어](../../locales/ko/pages/packages/sipi/default_line.md)

Use this saved line when you want frequency-dependent R, L, G, C and S from a
cross-section, its materials and conductor surfaces. For ordinary `surface` or
`surface-boundaries` inputs, it selects panel currents and records that choice.
The [model chooser](../../choose-model.md) explains geometry, dielectric data and
the surface-current versus metal-volume decision before you build the input.

Different roughness on different faces needs an explicit face model: version 10
supports it between two ground planes with open sides. Other geometries have
their own supported paths and limits below. A failed panel calculation does not
silently change methods.

## Saved input and defaults

`sipi.transmission-line/8` (`DefaultPanelTransmissionLineDocument` in
`sipi.default_line`) has the fields of [transmission-line/7](line_model.md)
plus the conductor-current method. `surface` and `surface-boundaries`
conductors default to the panel method. Normalization always writes
`current_method`, and for the panel method also `panel`, into the saved
document, so a stored line keeps its method and controls when defaults change.
Transmission-line/1 to /7 documents and their results are unchanged.

| Field | Contract |
|---|---|
| `schema`, `cross_section`, `frequency_hz`, `materials`, `conductor`, `length_m`, `reference_ohms` | as transmission-line/7 |
| `current_method` | `"panel"` or `"volume-p1"`; optional on input, always saved |
| `panel` | panel method only; optional on input, always saved: `panels_per_edge`, `ground_modes`, `interpolation_degree` (no `ground_modes` when bottom, top and sides are all open) |

When `current_method` is omitted, `surface` and `surface-boundaries`
conductors use `panel`. A `perfect` conductor has no default, so name the
method. To use the P1 volume-mesh surface currents, set
`current_method: "volume-p1"`. `panel` is then not allowed.

When `panel` is omitted, the default controls depend on the section:

| Section | Default `panel` |
|---|---|
| bottom ground, open top and sides | `panels_per_edge` 64, `ground_modes` 512, `interpolation_degree` 14 |
| two grounds, open sides | `panels_per_edge` 64, `ground_modes` 512, `interpolation_degree` 14 |
| open bottom, top and sides | `panels_per_edge` 64, `interpolation_degree` 12 |

With a bottom ground and open top and sides, `ground_modes` is then raised for
a conductor that sits low in a wide box: it is the next power of two at least
5 × (box width / height of the lowest conductor bottom above the ground),
from 512 to 4096 (`sipi.default_line.default_panel_controls(section)`). The
solver needs the ground current from M and 2M modes to agree to 1e-10, and that
series converges more slowly as the ratio grows: 512 modes passed at 80 with
about 1e-15, 1024 were needed at 200 and 2048 at 400. Typical inputs of all
templates have ratio 80 or less (v2 boxes; 50 or less with v1), so they keep
512, except `cutout_reference_microstrip` (ratio 200, 1024). Explicit controls
are used as given. Past the 4096 maximum (ratio about 2000 and more) the panel
line is refused with `PanelCurrentError`; use `volume-p1`.

The defaults are kept in one constant,
`sipi.default_line.DEFAULT_PANEL_CONTROLS`, and saved documents record the
values they used. They were chosen from a scan of all 72 templates with
typical inputs and the templates' default boxes. Going from 64 to 128 panels
per edge changed C0 by at most 1.5e-6 and each current Gram matrix by at most
5.2e-3 of its largest entry. The median panel time was 1.05 times the P1
default-mesh time. Trapezoidal (etched) conductors converge most slowly: their
remaining Gram error at 64 panels is estimated at about 1–2%. For a precision
run, write `panels_per_edge: 128` explicitly. It takes about twice as long and
reduces the Gram change about 2.5 times. That scan used the v1 template boxes; on
the default v2 boxes the 54 templates with an open top were measured again and the
same controls hold (64 to 128 panels: C0 within 1.49e-6, current parts within
4.0e-3; `ground_modes` 512 to 1024 bit-identical; median v2/v1 time 0.97). Layered coplanar striplines between
two grounds need 37 interpolation boxes and took about 150–200 s, whatever the
panel count.

**Precision conductor loss: write `panels_per_edge` 128 to 256.** An
independent comparison on 2026-11-28 checked the panel conductor loss against
an independent finite-element solution on two sections. With the default 64
panels per edge the panel loss was higher by 0.46 % and 0.23 %. At 128 and
256 panels per edge the difference fell monotonically, and its extrapolation
to infinitely many panels was +0.008 % and +0.005 %. The default 64 is
therefore a few tenths of a percent high in loss; 128 to 256 brings it
closer to the converged value at about two (128) or more (256) times the
panel time. Saved documents keep the panel controls they were written with,
so set the value explicitly. These are observations on two sections, not an
error bound; the default controls are unchanged.

The calculation is the one a [method line](method_line.md) runs with the
same content: `method_document()` returns that
`sipi.method-transmission-line/1` document, and `equivalent_document()` the
panel, two-ground panel, open panel or transmission-line/7 document that runs.
No new numerical path is added. R, L, G, C and S are bit-identical to that
document, and the result keeps this input as `input_json`. `sipi run` and
`execute_saved` add `current_method = {method, equivalent_schema}` to the
equivalent result.

```python
from sipi import CrossSectionDocument, microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument

geometry = CrossSectionDocument(microstrip(width=.5e-3, substrate_height=1e-3,
                                           thickness=35e-6, eps_r=4.))
conductor = dict(kind='surface', conductivity=58e6, ground_thickness=35e-6,
                 relative_permeability=1., roughness=dict(kind='smooth'))
saved = DefaultPanelTransmissionLineDocument(geometry, [1e9, 5e9], materials={}, length=.02,
    conductor=conductor)
saved.to_dict()['current_method']   # 'panel', with the default panel controls saved
result = saved.analyze()
```

The saved document records `current_method: "panel"` together with the default panel controls.

## What is refused

A refusal never falls back to the P1 method. Each panel refusal says that
`current_method: "volume-p1"` selects P1 explicitly.

- `surface-faces` conductors (per-face metals) have no panel default and are
  refused for the panel method in versions 8 and 9. Name `volume-p1` or use a
  face panel line document. [Version 10](#version-10-per-face-roughness-between-two-grounds)
  admits them between two grounds with open sides.
- Boundary combinations other than the three above, for example grounded
  sides.
- Normalization also refuses what the panel documents check without a field
  solve: conductor kind for the section (two grounds need `surface` or
  `surface-boundaries`), positive conductor thickness, panel controls and the
  conductor and panel-count limits.
- Other limits of the shared panel kernel are checked by `analyze()`: convex
  polygons, the width/height range of the box (one ground [0.25, 4], two
  grounds [0.25, 64], no ground [0.25, 16]), wall clearance and quadrature
  convergence.

A refusal of the panel current stage (one ground or no ground) is raised as
`sipi.panel_line.PanelCurrentError`, a `ValueError` whose message starts with
the solver's own text and names the alternatives (for "ground Fourier/quadrature
refinement did not converge": raise `ground_modes`, or set
`current_method: "volume-p1"`). `execute_saved` and `sipi run` record it as a
failed receipt (`status: "failed"`, error `type`, `message`, `stage: "panel
currents"`, `cause_type`, `cause_message` and the panel-line `input`) instead
of raising; `sipi run` still exits 1. Successful lines are unchanged.

Documents that contain a transmission line (circuits, studies, panel lines,
method lines and others) accept transmission-line/1 to /7 and refuse /8, /9 and /10 unless a newer version admits them (below).
They are not silently computed with P1. New container versions admit /8
and /9 explicitly: [`sipi.circuit/2`](circuit_document.md#version-2-default-panel-lines)
runs a nested transmission-line/8 or /9 unchanged, bit-identical to the line alone, as do
[`sipi.network-assembly/2`](network_assembly.md#version-2-default-panel-lines),
[`sipi.network-transforms/3`](network_document.md#version-3-default-panel-lines),
[`sipi.network-band/2`](band.md#version-2-default-panel-lines) and
[`sipi.line-length-design/3`](extracted_length.md#version-3-default-panel-lines).

## Version 9: the recovered method by name

`sipi.transmission-line/9` (the same class, `schema='sipi.transmission-line/9'`)
has the fields of version 8 plus an optional `recovery`. It also admits
`current_method: "volume-p1-recovered"`, only when named. The default stays
`panel`, and panel and `volume-p1` documents run exactly as in version 8.
`recovery` (`support_fraction`, default 0.4 from
`DEFAULT_RECOVERY_CONTROLS`) is written into the saved document. It is
refused with any other method, and `panel` is refused with the recovered
method. Version 8 keeps its two values and refuses `recovery`.
`method_document()` returns a `sipi.method-transmission-line/2` document, which
runs the [recovered line](method_line.md#version-2-recovered-currents).
`perfect` and `surface-faces` conductors are refused for the recovered method.

```python
saved = DefaultPanelTransmissionLineDocument(geometry, [1e9, 5e9], materials={}, length=.02,
    conductor=conductor, current_method='volume-p1-recovered',
    schema='sipi.transmission-line/9')
saved.to_dict()['recovery']   # {'support_fraction': 0.4}
```

## Version 10: per-face roughness between two grounds

PCB copper is often rough differently on each face: the treated side of a foil,
the side bonded to prepreg, etched sidewalls and the reference planes can each
need their own roughness model. Versions 8 and 9 take one metal per conductor
on the panel path. They cannot represent different face laws through that
path. Averaging all-smooth and all-rough results is generally incorrect:
each face contributes according to its current distribution, not an assumed
one-half weight. Use the supported face-resolved path below.

`sipi.transmission-line/10` (the same class, `schema='sipi.transmission-line/10'`)
has the fields of version 9. Between two grounds with open sides (striplines)
it also runs a `surface-faces` conductor with the panel method, and that is its
default there, with the same default controls. Each signal face (`bottom`,
`top`, `left`, `right`) takes its own surface metal and any existing roughness
model (`smooth`, `hammerstad`, `groiss`, `causal-huray`, `cannonball-huray`),
or a layered metal. The reference is either one metal for both planes and
every ground trace, or `kind: "surfaces"` with separate `bottom` and `top`
plane metals, `sides: null` and a metal (whole or per face) for each ground
trace. These are the existing [transmission-line/7](line_model.md) records.

`method_document()` returns a `sipi.method-transmission-line/3` document, which
runs the existing [two-ground face panel line](two_ground_face_panel_line.md)
(`sipi.two-ground-face-panel-transmission-line/1`) unchanged. One panel solve
gives the current Gram of each straight face (`parts_b`), and each face's
surface impedance multiplies its own part, as in every face document:
R = Σ_b Re Zs_b · parts_b and L_internal = Σ_b Im Zs_b / ω · parts_b. C, G and
external L come from the same dielectric mesh as the whole-conductor line.

Every other input of version 10 runs exactly what version 9 runs: `surface`
and `surface-boundaries` conductors give the same equivalent document, and
`volume-p1` and `volume-p1-recovered` are unchanged. A bottom ground with open
top and sides, or an open box, still refuses `surface-faces` with the panel
method in version 10, because its shared panel solves returned whole-conductor
currents only when version 10 was written. Name `volume-p1` there, or use the
[shape face panel line](shape_face_panel_line.md) for a bottom ground. There is
no fallback. [Version 11](#version-11-per-face-roughness-on-a-microstrip) adds
the bottom-ground case; saved version-10 documents keep their meaning.

What the tests check (`tests/sipi/test_default_line_faces.py`, symmetric
stripline 0.2 mm × 17.5 µm between planes 0.5 mm apart, 1 and 10 GHz):

- The same model on every face (smooth, Cannonball-Huray) reproduces the
  single-model line: C and G bit-identical, R, L within 1e-12 relative and S
  within 1e-12. The two documents use different shared solves (whole surfaces
  and the edge partition of the same solve), so R and L are not bit-identical.
- Making one face rough raises R by that face's current share. The increase
  equals an independently written Hammerstad law times that face's part, and
  also the all-faces increase times the face's share (1e-10). For this
  stripline the top and bottom faces each carry 31.4% of the signal-face Gram
  and each side 18.6%.
- Swapping a rough top face for a rough bottom face, a rough left side for a
  rough right side, or a rough bottom plane for a rough top plane gives the
  same R and L (1e-12).
- Averaging a smooth and a rough whole-signal solve gives each face a share
  of 0.5. The per-face result equals the smooth solve plus the face's share
  times the rough−smooth difference. The average overstates a rough top face
  by (0.5 − 0.314) of that difference.

The face partition itself is checked against recorded independent references
in the two-ground face tests. At this section's template mesh the P1
volume-mesh face shares differ (top 34.4%, sides 15.6%), because P1 currents
converge slowly near corners ([conductor loss](conductor.md)).

<!-- example: not run, fragment, stripline_geometry is a two-ground stripline section prepared elsewhere -->
```python
rough = dict(conductivity=58e6, relative_permeability=1.,
             roughness=dict(kind='cannonball-huray', rz_10point_m=5e-6))
smooth = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
saved = DefaultPanelTransmissionLineDocument(stripline_geometry, [1e9, 1e10], materials={}, length=.02,
    conductor=dict(kind='surface-faces', ground_thickness=35e-6,
                   conductors={'signal': dict(top=rough, bottom=smooth, left=smooth, right=smooth)},
                   reference=dict(kind='surfaces', bottom=smooth, top=rough, sides=None, conductors={})),
    schema='sipi.transmission-line/10')
saved.to_dict()['current_method']   # 'panel'
result = saved.analyze()
result.conductor.boundary_labels    # signal faces, then reference:bottom and reference:top
```

`boundary_labels` lists the signal faces first, then `reference:bottom` and `reference:top`.

Containers admit /10 in new versions only: `sipi.circuit/3`,
`sipi.network-assembly/3`, `sipi.network-transforms/4`, `sipi.network-band/3`
and `sipi.line-length-design/4` run a nested /10 unchanged. Their earlier
versions keep refusing it.

## Version 11: per-face roughness on a microstrip

`sipi.transmission-line/11` (the same class, `schema='sipi.transmission-line/11'`)
has the fields of version 10. Under a bottom ground with open top and sides
(microstrips, single or coupled, and grounded coplanar lines) it also runs a
`surface-faces` conductor with the panel method, and that is its default there,
with the `default_panel_controls` of the section. The metal records are those of
version 10; the reference is one metal for the bottom plane and every ground
trace, or `kind: "surfaces"` with a `bottom` plane metal, `top: null`,
`sides: null` and a metal (whole or per face) for each ground trace.

`method_document()` returns a `sipi.method-transmission-line/4` document, which
runs the [microstrip face panel line](grounded_face_panel_line.md)
(`sipi.grounded-face-panel-transmission-line/1`). One bottom-ground panel solve
gives the current Gram of each straight face; its whole-conductor result is the
one version 10 uses, bit for bit. Every other input of version 11 runs exactly
what version 10 runs, and versions 8 to 10 keep refusing this combination with
their old messages, so a saved document of an earlier version is read and run
as before. An open box (no ground plane) still refuses `surface-faces` with the
panel method.

```python
from sipi import CrossSectionDocument
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.templates import microstrip

smooth = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
rough = dict(smooth, roughness=dict(kind='hammerstad', rms_m=1e-6))
strip = CrossSectionDocument(microstrip(width=.3e-3, substrate_height=.2e-3, eps_r=4, thickness=35e-6),
                             mesh=dict(edge_size=5e-6, far_size=.2e-3, grade=.1))
faces = DefaultPanelTransmissionLineDocument(strip, [1e9, 1e10], materials={}, length=.02,
    conductor=dict(kind='surface-faces', ground_thickness=35e-6, reference=smooth,
                   conductors={'signal': dict(bottom=rough, top=smooth, left=smooth, right=smooth)}),
    schema='sipi.transmission-line/11')
faces.to_dict()['current_method']                 # 'panel'
faces.equivalent_document().to_dict()['schema']   # 'sipi.grounded-face-panel-transmission-line/1'
result = faces.analyze()
parts = result.conductor.factors.parts[:4, 0, 0]
shares = parts/parts.sum()                        # bottom, top, left, right
```

`shares` lists the bottom, top, left and right faces in that order.

For this microstrip (0.3 mm × 35 µm, 0.2 mm above the ground, 64 panels per
edge) the bottom face carries 46.9 % of the signal-face current Gram, the top
17.3 % and each side 17.9 %. A rough bottom face therefore raises R about 2.7
times as much as the same roughness on the top face, while the old workaround
(averaging a smooth and a rough whole-conductor solve) gives every face a share
of 0.5.

What the tests check (`tests/sipi/test_default_line_faces.py`, that microstrip
and a coupled pair with a 0.2 mm gap, each in a 2 mm wide open box, 1 and
10 GHz):

- The same model on every face (smooth, Cannonball-Huray) reproduces the
  whole-conductor version-10 line: C and G bit-identical, R and L within 1e-12
  relative, S within 1e-12.
- A rough top face only or bottom face only raises R by an independently
  written Hammerstad law times that face's part (1e-10); for the pair the
  increase is the face's part summed over both signals.
- The faces of each conductor sum to its whole current Gram within 1e-12, the
  bottom plane part equals the whole result's, each labelled face is the edge
  with that face's end points, and the pair's faces are mirror symmetric.
- Face values converge at first order in the panel count, and an independent
  quadratic volume solution
  (`tests/sipi/test_crosscheck_skfem_microstrip_faces.py`, scikit-fem) agrees
  with every face entry within 1.1e-2 at 128 panels and with the extrapolated
  limits within 1.2e-3. Against the upstream study's finer volume reference the
  default 64 panels per edge leave the 35 µm side faces about 1.3 % high and
  the wide faces 0.5 to 0.8 % low (half that at 128 panels); these errors
  largely cancel in the whole conductor, whose self terms change about ten
  times less with the panel count.

Containers admit /11 in new versions only: `sipi.circuit/5`,
`sipi.network-assembly/6`, `sipi.network-transforms/6`, `sipi.network-band/5`
and `sipi.line-length-design/5` run a nested /11 unchanged. Their earlier
versions keep refusing it.

## Version 12: corner-power face panels on a microstrip

`sipi.transmission-line/12` (the same class, `schema='sipi.transmission-line/12'`)
has the fields of version 11 and delegates to `sipi.method-transmission-line/5`.
Under a bottom ground with open top and sides a `surface-faces` conductor with the
panel method runs on corner-power face panels
([`sipi.grounded-corner-face-panel-transmission-line/1`](grounded_corner_face_panel_line.md))
instead of the first-order constant panels of version 11. Omitted controls are
`default_corner_face_controls(section)`: `panels_per_edge` 64, the `ground_modes` of
`default_panel_controls`, `interpolation_degree` 24 and `extrapolate` true, so each
analysis solves at 64 and 128 subdivisions and returns 2·value(128) − value(64).
Explicit controls must be those four; the constant-panel controls of version 11 are
refused. Every other input of version 12 runs exactly what version 11 runs, and
version 11 keeps the constant panels, so its saved documents and results do not
change. Use version 11 (or the constant-panel face line document) where the
constant panels are wanted.

What the corner solve refuses is refused, never run on the constant panels: the
4096-panel budget at normalization, and in `analyze()` its closed checks (an
extrapolation that is not positive semidefinite) and a cluster so close to a wall that
it would need more than 256 wall boxes. Traces closer to the side walls or the top than
their own extent (a coupled pair in a 2 mm box, grounded coplanar lines in their
default boxes) are solved with the engine's wall-scaled boxes; that path failed one of
its pre-registered criteria by a small margin (the 64 → 128 change of four small
ground-face entries reached 1.1e-3 against 1e-3, while all entries stayed within the
volume reference uncertainty), as the [engine documentation](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#grounded-corner-panels-near-the-walls) states.

Measured against version 11 on the inputs of the tests (smooth faces
with a Cannonball-Huray top face, 1 and 10 GHz), median of three analyses on one Linux
x86_64 container (4 CPUs, Python 3.12, NumPy 2.5.4), with the pinned engine and, for
comparison, the engine pinned before (`94636547`):

| Section | Version 11 time | Version 12 time | Version 12, earlier engine | Largest change of R; L; C |
|---|---|---|---|---|
| microstrip 0.3 mm × 35 µm, 2 mm box | 0.6 s | 4.8 s | 7.3 s | 2.1e-4; 1.0e-5; 0 |
| coupled pair, 0.2 mm gap, 2 mm box (2 wall boxes) | 1.5 s | 10.5 s | 19.3 s | 2.9e-4; 1.2e-5; 0 |
| grounded coplanar, 0.5 mm grounds, v1 default box (3 wall boxes) | 2.6 s | 21.4 s | 35.8 s | 3.3e-4; 1.3e-5; 0 |

C and G come from the same saved dielectric mesh in both versions, so they do not
change. The face currents change by the constant panels' first-order error (side
faces about 1 % at 64 subdivisions); much of it cancels in R, whose largest change is
3.3e-4. The default costs 7 to 8 times the version-11 time. The pinned engine's
corner solve gives bit-identical results to the earlier one (R, L and C of these
analyses are unchanged to the last digit) in 0.55 to 0.65 of its time; its goal of
0.5 was not met ([engine documentation](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#grounded-corner-solve-time)).

What the tests check (`tests/sipi/test_default_line_corner_faces.py`): the default
controls are written out and normalize without a field solve; the equivalent
document is the corner face line with the same metals; version 11 and method-line 4
still give the constant-panel document for the same input; every other input runs
what version 11 runs; constant-panel controls and an unsupported interpolation degree
are refused, and a section over the panel budget is refused rather than rewritten;
execution records the corner kinds and equals the corner face line run directly;
version 12 agrees with version 11 within the constant-panel error (C and L 1e-3,
R 2e-2).

Containers admit /12 in new versions only: `sipi.circuit/6`,
`sipi.network-assembly/7`, `sipi.network-transforms/7`, `sipi.network-band/6`
and `sipi.line-length-design/6` run a nested /12 unchanged. Their earlier
versions keep refusing it.

## Version 13: three extrapolation levels on a microstrip

`sipi.transmission-line/13` (the same class, `schema='sipi.transmission-line/13'`)
has the fields and defaults of version 12 and delegates to
`sipi.method-transmission-line/6`. The one difference is the corner-power face
combination: it runs
[`sipi.grounded-corner-face-panel-transmission-line/2`](grounded_corner_face_panel_line.md#version-2-three-extrapolation-levels),
which asks the engine for (value(32) − 18·value(64) + 32·value(128)) / 15 at the default
64 subdivisions instead of 2·value(128) − value(64). That removes the term behind the
near-wall criterion version 12's engine path failed (on the bottom faces of ground
strips next to a signal); with it every pre-registered criterion of the engine's
near-wall evaluation passes ([engine documentation](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#grounded-corner-panels-near-the-walls)). With `extrapolate` true,
`panels_per_edge` must be a multiple of 4 in 32..256. Every other input of version 13
runs exactly what version 12 runs, and version 12 keeps two levels, so its saved
documents and results do not change.

Against version 12 on the timing inputs above (criteria fixed before measuring:
R within 1e-3 and L within 1e-4 per frequency of that matrix's largest entry, C and G
identical), median of three analyses, each in its own process, on one Linux x86_64
container (4 CPUs, Python 3.13, NumPy 2.5.3):

| Section | Version 12 time | Version 13 time | Largest change of R; L; C and G |
|---|---|---|---|
| microstrip 0.3 mm × 35 µm, 2 mm box | 5.1 s | 5.4 s | 1.8e-5; 2.5e-7; identical |
| coupled pair, 0.2 mm gap, 2 mm box (2 wall boxes) | 12.8 s | 14.6 s | 1.8e-5; 2.6e-7; identical |
| grounded coplanar, 0.5 mm grounds, v1 default box (3 wall boxes) | 24.8 s | 25.9 s | 1.8e-5; 2.0e-7; identical |

The extra level (32 subdivisions) reuses the engine's cached smooth kernels, so the
default costs 2 to 15 % more than version 12. `tests/sipi/test_default_line_corner_faces.py`
checks the defaults, the equivalent document, that every other input runs as version 12,
the refused subdivisions, the execution record and the R and L bounds on the microstrip
and the coupled pair.

Containers admit /13 in new versions only: `sipi.circuit/7`,
`sipi.network-assembly/8`, `sipi.network-transforms/8`, `sipi.network-band/7`
and `sipi.line-length-design/7` run a nested /13 unchanged. Their earlier
versions keep refusing it.

## Version 14: metal bands of the bottom plane

`sipi.transmission-line/14` (the same class, `schema='sipi.transmission-line/14'`)
has the fields and defaults of version 13 and one optional field, `ground_bands`, and
delegates to `sipi.method-transmission-line/7`. Without `ground_bands` it runs exactly
what version 13 runs. `ground_bands` is admitted only for a `surface-faces` conductor
with the `panel` method under a bottom ground with open top and sides; anywhere else it
is refused, never ignored. It is a list, inner to outer, of at most 16 bands:

```json
"ground_bands": [
  {"half_width_m": 1.5e-4, "metal": {"conductivity": 1e7, "relative_permeability": 1.0, "roughness": {"kind": "smooth"}}},
  {"half_width_m": 3.5e-4, "metal": {"conductivity": 2e7, "relative_permeability": 1.0, "roughness": {"kind": "smooth"}}}
]
```

Band k is the bottom plane whose distance from the signals' centre (the midpoint of
their leftmost and rightmost x) is above the previous half width (0 for the first) and at
most its own, on both sides, with that band's surface law; beyond the last half width
the bottom keeps the conductor's `reference.bottom` metal. The line runs as
[`sipi.grounded-corner-face-panel-transmission-line/3`](grounded_corner_face_panel_line.md#version-3-metal-bands-of-the-bottom-plane).
Every band edge must lie inside the box (checked at normalization). The containers that
admit /14 are new versions only: `sipi.circuit/8`, `sipi.network-assembly/9`,
`sipi.network-transforms/9`, `sipi.network-band/8` and `sipi.line-length-design/8`;
their earlier versions keep refusing it.

On the 0.3 mm microstrip above (2 mm box, defaults) with every band metal equal to the
bottom metal, R differs from version 13 by 1.6e-16 of its largest entry and L is
identical; three analyses each took 3.7 – 5.0 s (version 13) and 4.0 – 4.8 s
(version 14, three bands) on one Linux x86_64 container, so the split costs no
measurable time. `tests/sipi/test_ground_bands_line.py` checks the field, its refusals,
the equivalence with version 13 without bands and the container gates.
