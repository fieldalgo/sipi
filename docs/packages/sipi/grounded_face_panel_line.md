# Saved microstrip face-resolved panel lines

[한국어](../../locales/ko/pages/packages/sipi/grounded_face_panel_line.md)

`GroundedFacePanelTransmissionLineDocument` saves a line under one bottom
ground with open top and sides (a microstrip, single or coupled, or a grounded
coplanar line) whose conductors have a separate surface metal on each face. Its
explicit schema is `sipi.grounded-face-panel-transmission-line/1`. It is the
bottom-ground counterpart of the
[two-ground face panel line](two_ground_face_panel_line.md); the existing
[whole-surface panel line](panel_line.md) keeps its schema and meaning.
[Saved lines of version 11](default_line.md#version-11-per-face-roughness-on-a-microstrip)
run this document when their conductor is `surface-faces`.

```python
from sipi import CrossSectionDocument
from sipi.grounded_face_panel_line import GroundedFacePanelTransmissionLineDocument
from sipi.templates import coupled_microstrip

smooth = {"conductivity": 58e6, "relative_permeability": 1.0, "roughness": {"kind": "smooth"}}
rough = dict(smooth, roughness={"kind": "hammerstad", "rms_m": 1e-6})
pair = coupled_microstrip(width=0.3e-3, gap=0.2e-3, substrate_height=0.2e-3, eps_r=4.0,
                          thickness=35e-6, box_width=2e-3, air_height=1e-3)
doc = GroundedFacePanelTransmissionLineDocument(
    CrossSectionDocument(pair, mesh={"edge_size": 5e-6, "far_size": 0.2e-3, "grade": 0.1}),
    [1e9, 10e9], materials={},
    conductors={name: {"bottom": rough, "top": smooth, "left": smooth, "right": smooth}
                for name in ("positive", "negative")},
    reference={"kind": "surfaces", "bottom": smooth, "top": None, "sides": None, "conductors": {}},
    ground_thickness=35e-6, length=0.02,
    panels_per_edge=64, ground_modes=512, interpolation_degree=14,
)
text = doc.dumps()
restored = GroundedFacePanelTransmissionLineDocument.loads(text)
result = restored.analyze()
result.conductor.boundary_labels   # four faces per signal, then 'reference:bottom'
```

The strict top-level fields are `schema`, `cross_section`, `frequency_hz`,
`materials`, `conductors`, `reference`, `ground_thickness_m`, `length_m`,
`reference_ohms` and `panel`. The section must have a bottom ground with open
top and sides, and every trace (signal and ground) must be a finite rectangular
or tapered `Trace`; polygon traces are refused. Each signal record holds exactly
the four face metals `bottom`, `top`, `left` and `right` (global section
directions; `left` and `right` follow the sloping faces of a tapered trace).
`reference` is `kind: "surfaces"` with a `bottom` plane metal, `top` and `sides`
null, and `conductors` mapping exactly the ground traces to a whole metal
(applied to all four faces) or four face metals. Existing bulk, rough and
layered metal records are reused. The panel controls (`panels_per_edge`,
`ground_modes`, `interpolation_degree`) have the limits of the whole-surface
panel line. Normalization performs no field solve; the skin-depth and
remaining-core rules of every face metal run before any field.

Analysis makes one `galerkin.panel_electrostatics.solve_grounded_rectangle_edges`
solve. Its `whole` result is, bit for bit, the solve the whole-surface panel line
makes, and the whole-conductor current factors are reduced from it by the same
code. The current Gram of each straight edge is transformed to the signal
unit-current basis and labelled by matching the edge's end points to the faces
of its trace. The bottom plane stays one surface. Each face's surface impedance
multiplies its own part: R = Σ_b Re Zs_b · parts_b and
L_internal = Σ_b Im Zs_b / ω · parts_b. C, G and external L come from the same
saved dielectric mesh and vacuum C0 as the whole-surface panel line. A refusal
of the current solve raises `PanelCurrentError` (as the whole-surface panel line
does); there is no fallback to another method.

`result.current_record()` uses `kind: "grounded-rectangle-face-panels"` and keeps
the face labels, signed currents, face current Grams, the measured edge partition
residual and a `whole_current` record equal to the one the whole-surface panel
line writes. The common saved execution paths accept this schema.

What the tests check (`tests/sipi/test_default_line_faces.py`,
`tests/sipi/test_crosscheck_skfem_microstrip_faces.py`):

- The same metal on every face reproduces the whole-surface panel line, single
  and coupled: C and G bit-identical, R and L within 1e-12, S within 1e-12. The
  faces of each conductor sum to its whole current Gram within 1e-12.
- Each labelled face is the edge with that face's end points; the face towards
  the ground carries the most current; a coupled pair's faces are mirror
  symmetric (1e-9).
- Face values converge at first order in the panel count; at 64 panels per edge
  the 35 µm side faces still move by about 7e-3 when the count doubles, the
  wide faces by about 2e-3 to 4e-3.
- Against an independent quadratic volume solution (scikit-fem, faces found by
  coordinates), every face entry agrees within 1.1e-2 at 128 panels and the
  extrapolated limits within 1.2e-3.

Limits: the face split inherits the first-order panel convergence of each face
(128 panels per edge is a precision option; the
[corner-power face line](grounded_corner_face_panel_line.md) converges faster); version 1 does not split the
bottom plane (version 2 below does); the
surface laws are local perturbative laws (no finite-metal diffusion or coating
corners); a successful run is not a convergence certificate for the dielectric
mesh or the outer box.

## Version 2: metal bands of the bottom plane

`sipi.grounded-face-panel-transmission-line/2` is version 1 with one more field,
`ground_bands`, with the meaning it has in
[corner face line version 3](grounded_corner_face_panel_line.md#version-3-metal-bands-of-the-bottom-plane):
inner to outer, at most 16, each `{"half_width_m", "metal"}`. Band k is the bottom plane within its
half width of the signals' centre (the midpoint of their leftmost and rightmost x) and beyond the
previous one, on both sides; beyond the last band the bottom keeps `reference.bottom`. The engine
integrates its own constant-panel cosine series of the bottom current over each band in closed form
(galerkin `solve_grounded_rectangle_ground_bands`) and returns the edges result of the unsplit solve
bit for bit, so each band's current Gram enters R and internal L with its own surface impedance, like
a face. The face record's labels hold `reference:bottom:band:1` … `reference:bottom:band:k` before
`reference:bottom`. The field is required in version 2; an empty list gives version 1's R, L, G and C
exactly. Version 1 never reads the field, and saved version-1 documents, including the lines of
`sipi.transmission-line/11` that run it, are unchanged.

```python
banded = GroundedFacePanelTransmissionLineDocument.from_dict(dict(
    doc.to_dict(), schema="sipi.grounded-face-panel-transmission-line/2",
    ground_bands=[{"half_width_m": 0.15e-3, "metal": smooth},
                  {"half_width_m": 0.35e-3, "metal": dict(smooth, conductivity=20e6)}]))
banded.to_dict()["ground_bands"][1]["half_width_m"]   # 0.00035; analyze() splits the bottom
```

What the tests check (`tests/sipi/test_grounded_face_panel_ground_bands.py`): field-free
normalization and refusals (more than 16 bands, decreasing or repeated half widths, a band edge
outside the box); an empty list equals version 1 bit for bit; with every band metal equal to the
bottom metal R and L equal version 1 within 1e-12 and the bands' parts sum to the whole bottom part
within 1e-12; each band's metal weights its own part; the constant-panel band parts agree with the
corner face line version 3 within 1e-3.

No default transmission-line version reaches this document with bands: lines of
`sipi.transmission-line/12` and later use the corner face line, whose version 3 has the same field.
The engine's constant-panel band values were part of the volume comparison of the engine's
[ground-plane bands](https://github.com/fieldalgo/openphysics/blob/main/docs/packages/galerkin/panel_electrostatics.md#ground-plane-bands)
(constant panels at 128 agree with the corner solver to 2e-7 of the band scale; the pre-registered
verdict is withheld because the reference missed its own self-checks). This perturbative surface law
does not model current crowding inside a finite ground plane or a gap in it.
