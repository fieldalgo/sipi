# Reproducible frequency-dependent line models

[한국어](../../locales/ko/pages/packages/sipi/line_model.md)

A saved line keeps geometry, materials, frequencies and conductor ordering
together so its R, L, G, C and S describe the same section. For a new ordinary
surface-loss calculation, start with [panel currents by default](default_line.md)
and the [model chooser](../../choose-model.md). This page documents the original
`TransmissionLineDocument` schemas and their reproducible P1-current path.
The first example below uses that path; matching C alone does not establish
conductor-loss accuracy. [Choose the current method](#choosing-the-conductor-current-method)
before using its loss values in a design.

## Saved line contract and example

`sipi.line_model.TransmissionLineDocument` combines geometry, layer materials,
an explicit conductor model, frequencies, line length and port reference in one
input snapshot. `analyze()` meshes **once** and uses that same geometry and
conductor ordering for dielectric C/G, conductor R/internal L and uniform-line
S. For surface conductors it also shares the vacuum C0 solve. This avoids
accidentally combining matrices from different cross-sections.

```python
from sipi import CrossSectionDocument, coupled_microstrip
from sipi.dielectric import WidebandDielectric
from sipi.line_model import TransmissionLineDocument

geometry = CrossSectionDocument(
    coupled_microstrip(width=.5e-3, gap=.3e-3, substrate_height=1e-3,
                       thickness=50e-6, eps_r=4),
    mesh=dict(edge_size=5e-6, far_size=.2e-3, grade=.1))
model = TransmissionLineDocument(
    geometry, [1e9, 4e9, 10e9],
    materials={'substrate': WidebandDielectric(4, .02, 1e9)},
    conductor=dict(kind='surface', conductivity=58e6, ground_thickness=35e-6,
                   relative_permeability=1, roughness_rms=1e-6),
    length=.03, z_ref=50)
saved = model.dumps()  # text; writing a file is the caller's decision
result = TransmissionLineDocument.loads(saved).analyze()
result.R, result.L, result.G, result.C
result.network.s, result.network.mixed_mode().s
touchstone = result.network.touchstone()
```

`dumps()` returns text; writing a file is the caller's decision.

The example is illustrative, not a measured material/copper fit. A runnable
version is [`frequency_line.py`](../../../examples/sipi/frequency_line.py).

## Choosing the conductor-current method

The `surface` and `surface-boundaries` records compute surface currents from
the P1 volume mesh. Measurements on 2026-11-22 and 2026-11-23 found that this
P1 factor converges slowly and was 12–19% below the boundary-panel value with
default mesh settings for two microstrips, a grounded coplanar line and a
stripline (10–15% at four times finer meshes), while C0 agreed within 4e-4;
see [conductor loss](conductor.md). The existing documents and their results
are unchanged. Where the section has a bottom ground and open top and sides,
prefer a [panel line](panel_line.md) for R and internal L: express the metal as
`surface-boundaries` (the same metal on every boundary reproduces `surface`)
and wrap the document.

```python
from sipi.panel_line import PanelTransmissionLineDocument

copper = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
volume = TransmissionLineDocument(geometry, [1e9, 4e9], materials={}, length=.03,
    schema='sipi.transmission-line/3',
    conductor=dict(kind='surface-boundaries', ground_thickness=35e-6,
                   conductors={name: copper for name in ('positive', 'negative')}, reference=copper))
panel = PanelTransmissionLineDocument(volume, panels_per_edge=128, ground_modes=512,
                                      interpolation_degree=14)
result = panel.analyze()
```

For the coupled microstrip above with the mesh shown, `surface-boundaries`
reproduced the `surface` R to 1.5e-16, and the panel line gave a diagonal R
1.24 times larger at 1 GHz with the same C. Check panel and volume resolution
separately, as the panel-line page describes. A two-ground (stripline) section
uses the [two-ground panel line](two_ground_panel_line.md), and a section
with no ground plane (unbacked coplanar) the [open-box panel line](open_panel_line.md). A
[method line](method_line.md) saves the choice explicitly (`panel` or
`volume-p1`) and performs this conversion itself. In
[transmission-line/8](default_line.md) the panel method is the default for
`surface` and `surface-boundaries` conductors, and P1 must be named with
`current_method: "volume-p1"`. Method-line/2 and transmission-line/9 also
accept the recovered P1 currents, `current_method: "volume-p1-recovered"`,
only when named.

## Input schema

`sipi.transmission-line/1` has **exactly** these required fields:

| Field | Contract |
|---|---|
| `schema` | Literal `sipi.transmission-line/1` |
| `cross_section` | Existing strict `sipi.cross-section/1` or `/2` object; lengths in metres |
| `frequency_hz` | Nonempty, strictly increasing finite real array, >=0; surface metal requires >0 |
| `materials` | Object keyed by existing layer names, each a strict `sipi.dielectric/1` record; other layers use their constant values |
| `conductor` | Explicit perfect or surface record below; there is no default metal |
| `length_m` | Finite real length >=0 |
| `reference_ohms` | One finite positive real reference for every single-ended port |

Perfect metal is exactly `{"kind":"perfect"}`. It sets R and internal L to
zero. A surface record requires **all** of `kind="surface"`, `conductivity`
(S/m), `ground_thickness` (m), `relative_permeability` and `roughness_rms` (m),
including explicit values for 1 and 0. It retains the conductor model's skin,
good-conductor, finite-thickness and flux gates. DC does not silently switch
to another model. Empirical roughness adjusts resistance, not causal reactance.

Unknown versions/fields, missing fields, duplicate JSON keys at any nesting
level, nonfinite or boolean numbers, invalid material tables and unsupported
frequency/skin-depth combinations fail before meshing. `materials={}` is an
explicit choice to retain constant layer values. Constitutive samples are
preflighted over **all** requested frequencies.

Construction copies all inputs. `to_dict()` and `.cross_section` return fresh
objects; changing them cannot change the stored input. Geometry defaults are
resolved into explicit `edge_size`, `far_size`, `grade` and `min_angle` at
construction and saved. This fixes the requested settings, not results across
future solver/library versions. Save the engine revision and environment with
an engineering report when reproducing a calculation across installations.
This schema stores inputs, not calculated results. It does not replace or
change the older geometry JSON contracts.

Version 2 (`sipi.transmission-line/2`) keeps these top-level fields and replaces
only the surface `roughness_rms` with an explicit smooth/Hammerstad/Groiss/causal-Huray/Cannonball
object. Its [roughness contract](roughness.md#versioned-line-input) defines all
fields. Version 1 and the constructor default remain unchanged; saved versions
are preserved.

Version 3 (`sipi.transmission-line/3`) also permits the strict
[`surface-boundaries` conductor record](boundary_conductor.md#saved-shared-mesh-line)
with one metal/roughness law per signal and one common reference metal. It
retains one shared mesh and C0 solve, while checking each metal's skin depth
against its own geometry. Versions 1/2 and the default remain unchanged.

## Results

`TransmissionLineResult` retains `.input_json`, read-only `.mesh_settings`,
`.dielectric`, `.conductor` (None for perfect metal), and `.network`.
`.frequency` and `.names` specify the sample/conductor order. R/L/G/C have
shape `(F,N,N)` and are read-only, in ohm/m, H/m, S/m and F/m respectively.
L includes external **plus** internal inductance exactly once. Layer complex
permittivity samples and surface-current error/skin depth remain available
through the extraction objects. The network retains its near-then-far port
order, mixed-mode and single-ended Touchstone export contracts.

The shared solver reuses the existing material/surface algorithms through
private mesh-level helpers; the standalone extraction APIs remain available.
The input model controls identity of geometry, mesh and ordering. It does not
automatically establish mesh convergence, box independence, material accuracy,
surface-perturbation accuracy or quasi-TEM validity. A separately constructed
result object is not evidence that these checks were performed.

## Verification

The checks in `tests/sipi/test_line_model.py` require:

- JSON roundtrip RLGC relative agreement within 1e-12 and S absolute 1e-10;
  preserved tapered geometry v2, isolated input copies and resolved settings.
- Agreement with separately called public dielectric/conductor extraction:
  RLGC relative 1e-10, S absolute 1e-10; the same C0 and conductor ordering.
- One mesh construction for the two extractions; perfect-metal DC connection,
  independent scalar ABCD comparison, reciprocal/passive S within 1e-10.
- Rejection of malformed, duplicate, nonfinite, out-of-table and invalid
  conductor inputs before meshing; explicit metal choice is mandatory.

The new 23 checks plus the 56 dielectric/conductor checks passed together on
Linux, Python 3.12.14, NumPy 2.5.4 and SciPy 1.18.1 (2026-10-30), with the
independent reference tools required. Review then exposed a rectangular-v2 input
being normalized to v1; preserving the input schema fixed it, and all 24
input-model checks passed. The extraction pages state their
analytical and external-reference evidence. This composition adds no new
physical accuracy claim, runtime dependency or browser/EXE deployment.

```sh
OPENPHYSICS_REQUIRE_CROSSCHECK=1 python -m pytest -q tests/sipi/test_line_model.py tests/sipi/test_dielectric.py tests/sipi/test_conductor.py
```

[Principal-axis dispersive materials](principal_dielectrics.md) reuse the saved line material mapping.

[Full-matrix forward-wave diagnostics](characteristic.md) support asymmetric reciprocal RLGC without changing the scalar-mode contract.

Version 7 adds [explicit planar metal coatings](layered_metal.md) to boundary/face materials; earlier versions and the default remain unchanged.


## Related reference pages

[Mesh and outer-domain assessment](line_resolution.md) reports finite agreement for explicitly selected quantities and retains failed evaluations.

[Lossy scalar goals](line_goal.md) target Re(Zc) or attenuation with a separate refinement check.

[Saved ground-face lines](ground_face_line.md) use explicit line/6 for per-face ground laws.

[Saved reference-surface lines](reference_line.md) extend the shared extraction with line/5.

[Saved signal-face lines](face_line.md) use transmission-line/4 with strict face assignments and one shared mesh/C0.

[Geometry JSON](design.md) · [Dielectrics](dielectrics.md) ·
[Conductor loss](conductor.md) · [Networks](network.md)
