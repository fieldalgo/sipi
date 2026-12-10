# Saved two-ground face-resolved lines

[한국어](../../locales/ko/pages/packages/sipi/two_ground_face_panel_line.md)

`TwoGroundFacePanelTransmissionLineDocument` saves the direct
[face-resolved conductor model](two_ground_face_conductor.md) together with
same-geometry dielectric extraction and the existing RLGC network. Its explicit
schema is `sipi.two-ground-face-panel-transmission-line/1`. Existing
[whole-surface documents](two_ground_panel_line.md) retain their original schema
and meaning.

```python
from sipi import CrossSection, CrossSectionDocument, Layer, Trace
from sipi.two_ground_face_panel_line import TwoGroundFacePanelTransmissionLineDocument

metal = {"conductivity": 58e6, "relative_permeability": 1.0,
         "roughness": {"kind": "smooth"}}
section = CrossSection(
    [Layer("substrate", 0.002, 4.0, tan_delta=0.003)],
    [Trace("signal", x=0.0, width=0.0006, y=0.0007, thickness=0.00005)],
    width=0.008, top="ground",
)
doc = TwoGroundFacePanelTransmissionLineDocument(
    CrossSectionDocument(section, mesh={"edge_size": 5e-6,
                         "far_size": 0.0001, "grade": 0.05}),
    [1e9, 3e9, 10e9], materials={},
    conductors={"signal": {face: metal for face in ("bottom", "top", "left", "right")}},
    reference={"kind": "surfaces", "bottom": metal, "top": metal,
               "sides": None, "conductors": {}},
    ground_thickness=35e-6, length=0.02,
    panels_per_edge=64, interpolation_degree=16,
)
text = doc.dumps()
restored = TwoGroundFacePanelTransmissionLineDocument.loads(text)
result = restored.analyze()
```

The strict top-level fields are `schema`, `cross_section`, `frequency_hz`,
`materials`, `conductors`, `reference`, `ground_thickness_m`, `length_m`,
`reference_ohms` and `panel`. Panel controls are the explicit
`panels_per_edge`, `ground_modes` and `interpolation_degree` values. SI units,
the existing mesh resource limits and all direct face-model admission rules
apply. Signal records contain exactly four named face-metal records. Ground
trace records select either a whole surface law or `kind: "faces"` with four
laws. Existing bulk, rough and planar-coating records are reused.

Normalization performs no field solve and does not require the optional shared
edge capability to be installed. Duplicate keys, unknown/missing nested keys,
nonfinite JSON, unsupported trace shapes, incorrect signal/reference maps,
invalid materials and skin/core violations are refused. Accessors and saved
inputs are detached snapshots. The shared capability and numerical convergence
are checked when analysis actually runs.

Analysis obtains face currents and their original whole-boundary evidence from
one shared current solve. It builds the saved dielectric mesh for the same
section, checks signal ordering, and combines the resulting C/G with the current
model's vacuum C0, external inductance and face-weighted conductor loss. It then
forms the existing transmission-line network. All controls and actual mesh
identity are retained. No current calculation silently switches to a different
field method.

`result.current_record()` uses `kind: "two-ground-rectangle-face-panels"` and
retains face labels, signed currents, current Grams and an embedded
`whole_current` record. `result.mesh_record()` returns the actual dielectric
mesh observation. Both return detached SI dictionaries.

The common saved execution, request, record, project and CLI paths accept this
schema. Frequency-count budgets are checked before fields. Completed receipts
retain the exact input, RLGC, network, optional characteristic/mode diagnostics,
face surface laws and current/mesh records. A staged
`TwoGroundFacePanelLineError` retains the original input, cause and any completed
current or mesh work for failures in material admission, conductor admission,
current calculation, meshing, dielectric extraction or network construction.
Reopening a record or project does not recompute the fields.

The direct model's skin-depth, local planar-coating and finite-outer limitations
remain. A successful saved execution is not a convergence or accuracy
certificate, an eye-diagram calculation, or a new browser form. Independently
validate the geometry, face quantities, dielectric mesh and frequency range
before using a result for engineering decisions. Native/Worker parity and
packaged-platform qualification are separate checks.

[Paired forward-impedance goal with face laws](two_ground_face_pair_goal.md)

[Assess finite volume, panel and outer agreement](two_ground_face_resolution.md)

## Version 2: metal bands of both planes

`sipi.two-ground-face-panel-transmission-line/2` is version 1 with one more field, `ground_bands`:
inner to outer, at most 16, each `{"half_width_m", "bottom", "top"}` with a surface metal for each
plane. Band k is each grounded plane within its half width of the signals' centre (the midpoint of
their leftmost and rightmost x) and beyond the previous one, on both sides; its bottom part takes
`bottom` and its top part `top`. Beyond the last band the planes keep `reference.bottom` and
`reference.top`. The engine splits both planes at those x positions
(galerkin `solve_two_ground_rectangle_ground_bands`, which integrates each band like the whole plane
in physical space) and returns the edges result of the unsplit solve bit for bit, so each band's
current Gram enters R and internal L with its own surface impedance, like a face. The face record's
labels hold `reference:bottom:band:1` … `reference:bottom:band:k`, `reference:bottom`,
`reference:top:band:1` … `reference:top:band:k`, `reference:top`, then the ground-trace faces. The
field is required in version 2; an empty list gives version 1's R, L, G and C exactly. Version 1
never reads the field, and saved version-1 documents are unchanged.

```python
banded = TwoGroundFacePanelTransmissionLineDocument.from_dict(dict(
    doc.to_dict(), schema="sipi.two-ground-face-panel-transmission-line/2",
    ground_bands=[{"half_width_m": 0.3e-3, "bottom": dict(metal, conductivity=20e6),
                   "top": dict(metal, conductivity=30e6)}]))
banded.to_dict()["ground_bands"][0]["half_width_m"]   # 0.0003; analyze() splits both planes
```

What the tests check (`tests/sipi/test_two_ground_face_panel_ground_bands.py`):

- Normalization runs no field solve, and it refuses more than 16 bands, decreasing or repeated half widths, a missing plane metal, and a band edge outside the box.
- An empty list equals version 1 bit for bit.
- With every band metal equal to its plane's metal, R and L equal version 1 within 1e-12, and C and G are identical.
- On each plane, the bands and the outer part sum to version 1's plane part within 1e-12.
- Each band metal weights only its own part.

No transmission-line version reaches version 2. The engine's two-ground band values were compared with a
volume reference (openphysics-lab study "ground bands of the two-ground planes", 2026-12-09). Every
decided entry passed (largest difference 3.4e-4 of the band scale), but the pre-registered verdict is
withheld because the reference missed its own self-checks (band sum 1.6e-5, mirror 1.2e-5 against 1e-6).
Computing the constant-panel bands adds about 50–100 % to the panel solve. This perturbative surface law
does not model current crowding inside a finite plane or a gap in it.
