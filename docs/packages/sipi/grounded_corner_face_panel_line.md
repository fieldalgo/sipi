# Saved microstrip face lines on corner-power panels

[한국어](../../locales/ko/pages/packages/sipi/grounded_corner_face_panel_line.md)

`GroundedCornerFacePanelTransmissionLineDocument` is the
[microstrip face-resolved panel line](grounded_face_panel_line.md), with the conductor
currents of galerkin's corner-power panel solver. Its explicit schema is
`sipi.grounded-corner-face-panel-transmission-line/1`. The constant-panel
document and the saved lines of version 11 that run it keep their schema and
meaning. Use this document when per-face values matter, for example a rough
face next to smooth ones.

```python
from sipi import CrossSectionDocument
from sipi.grounded_corner_face_panel_line import GroundedCornerFacePanelTransmissionLineDocument
from sipi.templates import coupled_microstrip

smooth = {"conductivity": 58e6, "relative_permeability": 1.0, "roughness": {"kind": "smooth"}}
rough = dict(smooth, roughness={"kind": "hammerstad", "rms_m": 1e-6})
pair = coupled_microstrip(width=0.3e-3, gap=0.2e-3, substrate_height=0.2e-3, eps_r=4.0,
                          thickness=35e-6, box_width=6e-3, air_height=2.8e-3)
doc = GroundedCornerFacePanelTransmissionLineDocument(
    CrossSectionDocument(pair, mesh={"edge_size": 2e-5, "far_size": 0.4e-3, "grade": 0.3}),
    [1e9, 10e9], materials={},
    conductors={name: {"bottom": rough, "top": smooth, "left": smooth, "right": smooth}
                for name in ("positive", "negative")},
    reference={"kind": "surfaces", "bottom": smooth, "top": None, "sides": None, "conductors": {}},
    ground_thickness=35e-6, length=0.02,
)   # panels_per_edge=64, ground_modes=512, interpolation_degree=24, extrapolate=True
result = GroundedCornerFacePanelTransmissionLineDocument.loads(doc.dumps()).analyze()
```

The fields, metals and section rules are those of
`sipi.grounded-face-panel-transmission-line/1`. `panel` holds the corner controls:

- `panels_per_edge`: even; 16..256 with extrapolation, 16..512 without.
- `ground_modes`: even, 64..4096.
- `interpolation_degree`: fixed at 24.
- `extrapolate`: true or false; the default is true.

The finest solve must stay within 4096 panels; normalization checks this without
a field solve. Traces closer to the side walls or the top of the box than their own
extent (for example a coupled pair in the 2 mm template box) are resolved by the
engine's wall-scaled boxes, which follow the walls' images near the cluster. A
cluster that would need more than 256 such boxes (a trace almost touching a wall)
is refused by the engine during analysis. [transmission-line/12](default_line.md#version-12-corner-power-face-panels-on-a-microstrip)
runs this document by default for per-face metals on a microstrip.

**How it is computed.** Analysis calls
`galerkin.panel_electrostatics.solve_grounded_corner_rectangle_edges` once.
Each conductor edge has a corner-power density at both ends and constant panels
between them. With `extrapolate` (the default) the engine solves at n and 2n
subdivisions and returns 2·value(2n) − value(n). The faces, the bottom plane and
the ground traces are labelled and reduced by the code of the constant-panel
document. C, G and the external L come from the same saved dielectric mesh;
the surface laws apply per face. `result.current_record()` uses
`kind: "grounded-corner-power-face-panels"` (whole currents:
`"grounded-corner-power-panels"`) and records the four controls.

**Accuracy and cost.** The engine compared the default with stored volume
references for a 0.3 mm × 35 µm microstrip and a coupled pair: all 28 face
entries were within the reference uncertainty, with the largest error 5.8e-4.
Constant panels at 64 have side-face errors of about 7e-3
([engine page](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#grounded-corner-panels)).
The SIPI cross-check below finds the same sections, labelled as Trace faces,
within 6.9e-4 (single) and 1.3e-3 (pair) of a two-level quadratic volume limit.
The current solve takes about 8 s for the single strip and 15 s for the pair on a
Linux container; the constant panels at 64 take under 1 s.

What the tests check (`tests/sipi/test_grounded_corner_face_panel_line.py`,
`tests/sipi/test_crosscheck_skfem_microstrip_faces.py`):

- Normalization admits the controls, the clearance and the panel budget without
  a field solve, and refuses wrong or missing controls.
- The faces of a single strip are the engine's edges, relabelled.
- A grounded coplanar line partitions its current over its ground-trace faces.
- Against the constant-panel document at 128 panels per edge, C and G are
  bit-identical, L agrees within 1e-4, and R differs by 8.9e-4 (single) and
  1.3e-3 (pair) with different face metals.
- Against the independent scikit-fem volume solution, the faces at the default are
  within 2e-3 of the volume limit and closer than the constant panels at 128.

**Limits.**

- The extrapolation was chosen after the single corner solve failed the engine's
  pre-registered criterion, and the engine documents it as such.
- A combination of two solves can lose positive semidefiniteness at coarse settings:
  a grounded coplanar line at 16 subdivisions is refused, while 32 and 64 pass.
- The bottom plane is not split.
- Corner exponents assume a homogeneous exterior medium.
- The surface laws are local perturbative laws.
- A successful run does not certify convergence of the dielectric mesh or of the
  outer box.

## Version 2: three extrapolation levels

`sipi.grounded-corner-face-panel-transmission-line/2` has the fields, controls and
defaults of version 1 and asks the engine for its three-level extrapolation,
(value(n/2) − 18·value(n) + 32·value(2n)) / 15, instead of 2·value(2n) − value(n). It
cancels a term of the level error that falls like 1/n⁴ and is still large at 64
subdivisions on the bottom face of a ground strip next to a signal; with it the
engine's near-wall evaluation passes all its pre-registered criteria
([engine documentation](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#grounded-corner-panels-near-the-walls)).
With `extrapolate` true, `panels_per_edge` must be a multiple of 4 in 32..256, checked
at normalization. The execution record's `current_solver.settings` adds
`extrapolation_stages: 3`. Version 1 keeps two levels: its saved documents and results
do not change (SIPI passes `extrapolation_stages=2` to the engine for it).
[transmission-line/13](default_line.md#version-13-three-extrapolation-levels-on-a-microstrip) runs this version by default.

## Version 3: metal bands of the bottom plane

`sipi.grounded-corner-face-panel-transmission-line/3` is version 2 (three extrapolation
levels) with one more field, `ground_bands` (inner to outer, at most 16, each
`{"half_width_m", "metal"}`; an empty list runs version 2). Band k is the bottom plane
within its half width of the signals' centre and beyond the previous one, on both sides;
beyond the last band the bottom keeps `reference.bottom`. The engine splits its own
cosine series of the bottom current at the band edges and integrates each piece in closed
form (`solve_grounded_corner_rectangle_ground_bands`), returning the edges result of the
unsplit solve bit for bit, so each band's current Gram enters R and internal L with its own
surface impedance, like a face. The face record's labels hold
`reference:bottom:band:1` … `reference:bottom:band:k` before `reference:bottom`. With every
band metal equal to the bottom metal, R and L equal version 2 to 1e-12 (checked); C and G are
those of version 2. A band edge outside the box, decreasing or repeated half widths and more
than 16 bands are refused at normalization, before any field solve. Versions 1 and 2 never
read the field.

The engine's band values were compared with a volume reference on a microstrip and a
coupled microstrip: every band entry lies within the reference's uncertainty (largest
3.4e-4 of the band's scale), but the pre-registered verdict is withheld because the reference
missed its own self-checks ([engine documentation](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#ground-plane-bands)). This perturbative surface law
does not model current crowding inside a finite ground plane or a gap in it.
