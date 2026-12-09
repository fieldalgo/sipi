# Saved lines with an explicit current method

[한국어](../../locales/ko/pages/packages/sipi/method_line.md)

`MethodTransmissionLineDocument` (`sipi.method-transmission-line/1`) wraps a
canonical [transmission-line document](line_model.md) and states which
existing calculation supplies the conductor surface currents. Its fields are
exactly `schema`, `line`, `current_method` and, for the panel method only,
`panel` with `panels_per_edge`, `ground_modes` and `interpolation_degree`
(without `ground_modes` when bottom, top and sides are all open).
`current_method` has no default. [Transmission-line/8](default_line.md) saves
the same choice in the line itself, defaults to `panel` for `surface` and
`surface-boundaries` conductors and runs through this document.

| `current_method` | Section | Runs | Conductors |
|---|---|---|---|
| `volume-p1` | any the line accepts | the nested line unchanged (P1 volume-mesh surface currents) | as the line |
| `panel` | bottom ground, open top and sides | [`sipi.panel-transmission-line`](panel_line.md) /1 (nested line /1–/6) or /2 (/7) | perfect, surface, surface-boundaries |
| `panel` | two grounds, open sides | [`sipi.two-ground-panel-transmission-line/1`](two_ground_panel_line.md) | surface, surface-boundaries |
| `panel` | open bottom, top and sides (grounded traces only) | [`sipi.open-panel-transmission-line/1`](open_panel_line.md) | perfect, surface, surface-boundaries |

For the panel method a `surface` conductor is passed on as the same metal on
every boundary: `surface-boundaries` with that metal for each signal and the
reference (transmission-line /1 and /2 become /3; a /1 `roughness_rms` becomes
`{"kind": "hammerstad", "rms_m": ...}`). For two grounds, the bottom and top
planes and grounded traces take the reference metal and the open sides none;
with no ground plane the grounded traces share the reference metal.
`equivalent_document()` returns the document that runs.

```python
from sipi import CrossSectionDocument, microstrip
from sipi.line_model import TransmissionLineDocument
from sipi.method_line import MethodTransmissionLineDocument

geometry = CrossSectionDocument(microstrip(width=.5e-3, substrate_height=1e-3,
                                           thickness=35e-6, eps_r=4.))
conductor = dict(kind='surface', conductivity=58e6, ground_thickness=35e-6,
                 relative_permeability=1., roughness=dict(kind='smooth'))
line = TransmissionLineDocument(geometry, [1e9, 5e9], materials={}, length=.02,
    schema='sipi.transmission-line/2', conductor=conductor)
saved = MethodTransmissionLineDocument(line, current_method='panel',
    panel=dict(panels_per_edge=64, ground_modes=512, interpolation_degree=14))
result = saved.analyze()
```

## What is checked

- Construction validates the line, the method, the exact keys and, for the
  panel method, everything the panel document checks without a field solve:
  section boundaries, positive conductor thickness, conductor kind, panel
  controls and the conductor/panel-count limits. Other conditions of the
  shared panel kernel (wall clearance, aspect ratio, convexity, quadrature
  convergence) are checked by `analyze()`.
- A refused panel calculation is never replaced by the volume method.
- R, L, G, C and S equal those of the equivalent document bit for bit; the
  result keeps this input as `input_json`. `sipi run` and `execute_saved`
  return the equivalent document's result with
  `current_method = {method, equivalent_schema}` added.

## Why choose explicitly

The P1 volume-mesh surface currents converge slowly. On two microstrips, a
grounded coplanar line and a stripline, P1 was 12–19% below the panel value
with default mesh settings while C0 agreed within 4e-4
([conductor loss](conductor.md)). The panel method is not available for every
section, but with typical inputs and the templates' default boxes all 72
templates compute panel currents with the pinned shared revision. Before its
interpolation-box and range changes, 20 did. Those changes admitted ten
coupled, layered and broadside striplines, 21 grounded coplanar and
coplanar-stripline sections nearer the walls than their extent, and three
layered coplanar striplines with width/height up to 64. The 18 sections with
no ground plane use the [open-box panel line](open_panel_line.md). Other
boundary combinations (for example grounded sides) are refused. Existing
transmission-line documents and their results are unchanged.

## Version 2: recovered currents

`sipi.method-transmission-line/2` admits the same `panel` and `volume-p1`
values with the same meaning and the same equivalent documents, plus
`volume-p1-recovered`. Version 1 keeps exactly its two values and refuses the
third with a pointer to version 2. A published schema names the values it
accepts: a version-1 document with a new value would be refused by released
readers, and a reader could not tell from the schema which calculation a
value means, so the value set is extended by a new version instead of
widening `CURRENT_METHODS`, which stays `('panel', 'volume-p1')`.
`METHODS_BY_SCHEMA` lists the values of each version.

`volume-p1-recovered` requires `recovery` with `support_fraction` in
(0, 0.5) and runs `sipi.recovered-transmission-line/1` (`RecoveredTransmissionLineDocument`
in `sipi.recovered_line`). That document keeps the nested transmission-line/1
to /7 and its saved mesh. It replaces only the surface-current factors with
[`recovered_surface_current_factors`](conductor.md) on that mesh, with the
same P1 basis and C0. C, G and external L are therefore bit-identical to
`volume-p1`, and R and internal L use the same surface-impedance laws with the
recovered factors.

| Conductor | `volume-p1-recovered` |
|---|---|
| `surface` | one factor matrix for every surface, as `volume-p1` |
| `surface-boundaries` | per-boundary factors with each signal's and the reference metal |
| `perfect` | refused: no surface current loss; use `volume-p1` |
| `surface-faces` | refused: the recovery has no per-face factors |

Corners other than convex right angles (trapezoid, acute, re-entrant),
supports reaching another conductor or meeting an open wall with a normal
component, and a boundary-gradient flux error above 5% are refused by
`analyze()` with the reason. A refusal is never replaced by another method.
`sipi run` and `execute_saved` add `current_method` and `current_solver`
(`kind`, `settings`, `diagnostics` with `support_width`, `clearance`,
`support_triangles`, `corners` and `gradient_current_error`, the factors and
current integrals).

```python
saved = MethodTransmissionLineDocument(line, current_method='volume-p1-recovered',
    recovery=dict(support_fraction=0.4), schema='sipi.method-transmission-line/2')
result = saved.analyze()
```

## Version 3: per-face metals between two grounds

`sipi.method-transmission-line/3` admits the values of version 2 with the same
meaning and the same equivalent documents. Its `panel` method also runs a
`surface-faces` conductor (per-face metals) between two grounds with open
sides, as `sipi.two-ground-face-panel-transmission-line/1`
([two-ground face panel line](two_ground_face_panel_line.md)) with the same
panel controls. Each signal face, each plane and each ground trace keeps its
own metal and roughness model, applied to that face's part of the current Gram
of one panel solve. A single reference metal is used for both planes and every
ground trace; `kind: "surfaces"` passes through unchanged. Versions 1 and 2
keep refusing `surface-faces` with the panel method, and other boundaries
refuse it in version 3 too, because their shared panel solves return
whole-conductor currents only. `FACE_PANEL_SCHEMAS` lists the versions that
admit it. [transmission-line/10](default_line.md#version-10-per-face-roughness-between-two-grounds)
delegates to this version.

## Version 4: per-face metals on a microstrip

`sipi.method-transmission-line/4` admits what version 3 admits with the same
meaning and the same equivalent documents. Its `panel` method also runs a
`surface-faces` conductor under a bottom ground with open top and sides
(microstrips, single or coupled, and grounded coplanar lines) as
`sipi.grounded-face-panel-transmission-line/1`
([microstrip face panel line](grounded_face_panel_line.md)) with the same panel
controls. Each signal face, the bottom plane and each ground trace keep their own
metal and roughness model, applied to that face's part of the current Gram of one
bottom-ground panel solve; that solve's whole-conductor result is the one the
whole-surface panel line uses, bit for bit. A single reference metal is used for
the plane and every ground trace; `kind: "surfaces"` passes through unchanged.
Version 3 keeps refusing this combination with its old message, and an open box
(no ground plane) still refuses `surface-faces` with the panel method.
`FACE_PANEL_BOUNDARIES` maps each such version to the boundaries
(bottom, top, sides) where it admits them.
[transmission-line/11](default_line.md#version-11-per-face-roughness-on-a-microstrip)
delegates to this version.

## Version 5: corner-power face panels on a microstrip

`sipi.method-transmission-line/5` admits what version 4 admits with the same
meaning and the same equivalent documents, except one combination: a
`surface-faces` conductor with the `panel` method under a bottom ground with open
top and sides runs as `sipi.grounded-corner-face-panel-transmission-line/1`
([microstrip corner face panel line](grounded_corner_face_panel_line.md)) with the
same metals. Its panel controls are `panels_per_edge`, `ground_modes`,
`interpolation_degree` and `extrapolate`, all required. A corner refusal is
reported, never replaced by the constant panels of version 4, which keeps running
them. `CORNER_FACE_SCHEMAS` lists the versions that do this.
[transmission-line/12](default_line.md#version-12-corner-power-face-panels-on-a-microstrip)
delegates to this version.

## Version 6: three extrapolation levels on a microstrip

`sipi.method-transmission-line/6` admits what version 5 admits with the same
meaning and the same equivalent documents, except that the corner-power face
combination (a `surface-faces` conductor with the `panel` method under a bottom
ground with open top and sides) runs as
`sipi.grounded-corner-face-panel-transmission-line/2`: the engine's three-level
extrapolation in place of two. With `extrapolate` true, `panels_per_edge` must be a
multiple of 4 in 32..256. Version 5 keeps two levels.
[transmission-line/13](default_line.md#version-13-three-extrapolation-levels-on-a-microstrip) delegates to this version.

## Version 7: metal bands of the bottom plane

`sipi.method-transmission-line/7` admits and runs what version 6 does and adds an
optional `ground_bands` list, admitted only for the corner-power face combination (a
`surface-faces` conductor with the `panel` method under a bottom ground with open top and
sides). With it the line runs as
[`sipi.grounded-corner-face-panel-transmission-line/3`](grounded_corner_face_panel_line.md#version-3-metal-bands-of-the-bottom-plane),
the bottom plane split into metal bands about the signals; without it a version 7
document runs exactly what version 6 runs.
[transmission-line/14](default_line.md#version-14-metal-bands-of-the-bottom-plane) delegates to this version.
