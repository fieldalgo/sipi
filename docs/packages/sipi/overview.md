# sipi — signal and power integrity of PCB cross-sections

[한국어](../../locales/ko/pages/packages/sipi/overview.md)

**New to SIPI?** Start with the [tutorials](tutorials/README.md): installation, a first microstrip, a differential pair, materials and loss, tolerance and yield, saved inputs, reading accuracy, and then S-parameters, Touchstone files, mixed mode and crosstalk, channel cascades, periodic time responses and (experimental) eyes with equalization, crosstalk and PAM4. The [glossary](glossary.md) gives the standard Korean term for each concept, and the [API reference](api.md) lists every public name with its signature.

[Web calculation cost table](web_cost.md) records the measured time, mesh size and memory of the web calculations for every template, with proposed cost tiers.

[JSON Schemas for saved documents](json_schemas.md) let other tools check a saved file's schema name and top-level fields; the engine remains the final check.

[Element energy extraction](element_energy.md) reduces cancellation in the P1 capacitance integral without changing the field solve.

[Symmetric-pair modal projection](modal_projection.md) reduces intermediate rounding in even/odd parameters while preserving the symmetry checks.

[Ground-trace face laws](ground_faces.md) separate four finite ground surfaces in the Python API.

[Two-dielectric buried coplanar lines](layered_coplanar_stripline.md) retain layer materials and compose fixed pitch with stack-height tolerances.

[Buried coplanar single and differential lines](coplanar_stripline.md) include finite side grounds, saved studies and fixed-pitch impedance goals.

[Saved dielectric fitting](dielectric_fit_document.md) preserves the complete request and a separate fit-error decision.

[Fixed-pole dielectric fitting](dielectric_fit.md) retains all samples and residuals while fitting passive Debye coefficients.

[Saved reference-surface lines](reference_line.md) use line/5 and reuse circuit and once-extracted length analysis.

[Separate reference surfaces](reference_surfaces.md) assign individual plane, wall and ground-trace surface laws in the Python API.

[Extracted line-length boundaries](extracted_length.md) reuse one field extraction for sampled-band design with a retained attempt ledger.

[Saved signal-face lines](face_line.md) use transmission-line/4 with strict face assignments and one shared mesh/C0.

[Signal-face surface loss](face_conductor.md) resolves bottom/top/left/right laws while retaining one common reference metal.

[Three-layer broadside pairs](layered_broadside.md) retain independent lower/gap/upper dielectrics and use `z_diff_forward` in saved studies and goals.

[Fixed-candidate yield design](yield_design.md) compares declared costs with simultaneous statistical bounds.

[Bounded 3D static capacitance](capacitance3d.md) reuses the shared tetrahedral kernel and returns total C in farads; it is not a full transition model.

[Bounded 3D TEM-port fields](ports3d.md) provide homogeneous Maxwell propagation with explicit annular ports and PEC walls; higher-mode radiation boundaries are not supplied.

[Per-boundary conductor loss](boundary_conductor.md) assigns separate surface laws to each signal and one common reference metal, with individual skin-depth checks.

[Impedance yield](yield.md) retains every random-study row and reports exact binomial bounds including unresolved calculations.

[Shared saved-input execution](execution.md) provides finite JSON results for browser and local application transports.

[Elliptical-aperture matrices](elliptical_aperture.md) retain coupling for single or paired round conductors.
[Capacitance studies and goals](aperture_studies.md) reuse these sections with saved sampling and refined target checks.

[Local circular-aperture capacitance](circular_aperture.md) supports eccentric conductors and strict saved inputs.

[Single signal via](via.md) gives a two-port network from a stackup, pads, antipads, backdrill and a ground-via ring, with a recorded upper frequency.
[Differential via pairs](via_pair.md) give four-port and mixed-mode networks with odd/even section impedances.
[A via on a board](via_board.md) (`sipi.via/2`) adds the board outline and rim, so the via's plane-pair cavity resonances are part of the network.
[The via as an axisymmetric full-wave problem](via_tm0.md) (`sipi.via_tm0`, needs OpenPhysics simcase) checks the via model on a stackup with outer-layer ports.

[Passive lumped RLC branches](lumped_network.md) connect to saved circuit and assembly inputs.

[Normal-thickness coating](conformal_coating.md) supports single/pair sections, saved studies and goals.

[Transverse tensor electrostatics](tensor_electrostatics.md) is available through the mesh APIs.

[Documentation home](https://github.com/fieldalgo/openphysics/blob/b8f7c0427b75362ed5e8298bc81682e7076abe4e/docs/README.md)

`sipi` computes the per-unit-length parameters of printed-circuit-board
transmission lines from their cross-section. A cross-section is a stack of
dielectric layers and local regions with rectangular, tapered or polygonal traces; `sipi` meshes it with
[meshine](https://github.com/fieldalgo/openphysics/blob/b8f7c0427b75362ed5e8298bc81682e7076abe4e/docs/packages/meshine/overview.md) and solves two-dimensional electrostatic
problems with the [galerkin](https://github.com/fieldalgo/openphysics/blob/b8f7c0427b75362ed5e8298bc81682e7076abe4e/docs/packages/galerkin/overview.md) engine. It depends on
numpy, scipy, galerkin and meshine.

[Causal surface roughness and version-2 line input](roughness.md).

```python
from sipi import CrossSection, Layer, Trace

cs = CrossSection(
    layers=[Layer("FR-4", 0.2e-3, eps_r=4.3, tan_delta=0.02),   # from y = 0 upward
            Layer("air", 4e-3)],
    traces=[Trace("sig", x=0.0, width=0.35e-3, y=0.2e-3, thickness=35e-6)],
    width=8e-3)                       # box from x = -4 mm to +4 mm
line = cs.analyze()
line.z0, line.eps_eff, line.delay     # ohm, -, s/m
line.C, line.L, line.G(1e9)           # F/m, H/m, S/m matrices
```

Here all lengths are in metres and cross-section results are per metre of line.
[`examples/sipi/pcb_lines.py`](../../../examples/sipi/pcb_lines.py) prints the
impedance of a 50-ohm-class microstrip and of an edge-coupled differential pair.

[Templates, JSON documents and target-impedance design](design.md).

[Correlated tolerance studies and fixed-pitch sampling](study.md).

## What is computed

The conductors run along z and the cross-section is small compared with the
wavelength, so the line carries a quasi-TEM wave. For N signal conductors:

| Quantity | Meaning | How |
|---|---|---|
| `C` | Maxwell capacitance matrix (F/m) | Electrostatics with the real dielectrics; `C[i, j]` is the charge on conductor i with conductor j at 1 V and the rest at 0 V |
| `C0` | The same matrix in vacuum (F/m) | Every dielectric replaced by vacuum |
| `L` | Inductance matrix (H/m) | `L = mu0 eps0 inv(C0)` |
| `C_loss`, `G(f)` | Dielectric loss (F/m), conductance (S/m) | A lossy layer has `eps0 eps_r (1 - j tan_delta)`; the solved capacitance is `C - j C_loss` and `G = 2 pi f C_loss` |

For a single line, `z0 = sqrt(L / C)`, `eps_eff = C / C0`, `phase_velocity` and
`delay` (s/m) are properties, and `loss_tangent()` is the effective
`C_loss / C`. For two lines, `even_odd()` gives `z_even`, `z_odd`,
`z_diff = 2 z_odd`, `z_common = z_even / 2` and both modal `eps_eff`; it averages
the two self terms, which differ by the discretization error on a mesh that is
not mirror-symmetric, and refuses a pair whose self terms differ by more than
`rtol` (1 %). `modes()` gives the modal effective permittivities and voltage
eigenvectors of any N-conductor line.

The capacitance entries are the discrete bilinear energy `eps0 V_i^T K V_j`,
so reciprocal dielectric coefficients give symmetric matrices. For **lossless,
real positive-definite permittivity on the same geometry and boundary data**,
conforming electrostatic FEM bounds the exact energy from above: the capacitance
quadratic form is an upper bound, not an element-by-element ordering. Nested
trial-space refinement cannot increase that bound. Complex lossy coefficients,
changes in approximated geometry and independently generated non-nested meshes
do not carry this monotonicity guarantee. Check mesh and domain convergence
separately; the coaxial example below also has polygonal-geometry error.

## Model

- `Layer(name, thickness, eps_r=1, tan_delta=0)`: layers stack from `y = 0`
  upward. `tan_delta` is frequency-independent, so `G` is linear in frequency.
- `Trace(name, x, width, y, thickness=0, ground=False)`: `x` is the centre, `y`
  the bottom face. A zero-thickness trace is a strip on the line `y`; a trace
  with thickness is a solid conductor that the mesh leaves out. `ground=True`
  makes it a reference conductor at 0 V (for example a coplanar ground).
- `CrossSection(layers, traces, width, bottom="ground", top="open", sides="open")`:
  each box side is either a ground (`"ground"`) or an insulating wall
  (`"open"`, zero normal D). Traces must lie strictly inside the box and must
  not touch each other.
- The mesher merges coordinates closer than 1e-9 of the box diagonal
  (`hypot(width, height)`). A `Trace` face whose `y` is that close to an inner
  layer boundary, but not equal to it (for example `h + 1e-18` from a sum of
  thicknesses), is placed on the boundary; such inputs used to be refused with
  "zero-length edge" and nothing that meshed before is moved. With polygon
  traces or local dielectric regions this rule does not apply. Other
  coordinates that close together (two trace faces, a trace and the bottom of
  the stack) are refused with a message naming them and the merge distance:
  make them exactly equal or move them further apart.
- A microstrip is `bottom="ground"` with a substrate and an air layer; a
  stripline adds `top="ground"`.

`analyze()` accepts the mesh options of `mesh()`:

| Option | Default | Meaning |
|---|---|---|
| `edge_size` | min(smallest feature / 100, each positive trace thickness / 10) | Target edge length at trace corners, where the field is singular. Features are layer thicknesses, trace widths and gaps between traces. Zero thickness adds no cap. Explicit values override this rule. |
| `grade` | 0.15 | Growth of the edge length per unit distance from the traces |
| `far_size` | max(width, height) / 24 | Largest edge length |

The mesher refuses a mesh of more than 300,000 points with
`MeshSizeLimitError`. For a cross-section the message keeps the mesher's text
(`more than 300000 points ...`) and adds the resolved `edge_size`,
`corner_size`, `grade`, `far_size`, the box, which feature sets the default
`edge_size`, and what to raise first (`edge_size` or `corner_size`, then
`grade` or `far_size`). Halving all three settings multiplied the point
count by about 2.4–4 on the documented sections; a grounded coplanar line
(w 0.3 mm, gap 0.15 mm, h 0.2 mm, 35 µm) went from 19,206 to 73,213 to
287,503 points over two halvings.

Every other mesh SIPI hands to meshine uses the same rules: the conductor volume
mesh (`mesh_conductor_section`, also behind `volume_line`), `PowerPlane.mesh`
and `EllipticalAperture.mesh`. A `MeshSizeLimitError` there keeps meshine's
text, its type and its cause, and adds that path's settings and what to raise
first (`metal_size`, `edge_size` or `size`). A `MeshInputError` caused by
coordinates closer than the merge distance (1e-9 of that mesh's bounding-box
diagonal) names them, in metres, and says how to fix them. Coordinates are moved
only where the geometry is built from slabs, as for `CrossSection`; plane
outlines, holes and aperture polygons are exact inputs and only get the
message. Inputs that mesh keep every array bit for bit.

`mesh()` returns a `MeshedCrossSection` (galerkin mesh, per-triangle `eps_r` and
`tan_delta`, conductor node sets) for inspection. `line_parameters()` and
`capacitance_matrix()` accept any galerkin mesh with node sets, for example a
coaxial mesh built directly with meshine.

## Accuracy and checks to run

For finite-thickness traces the default resolves the conductor side face at
`thickness / 10` or finer, without imposing `thickness / 100` along the entire
trace. This is a meshing heuristic, not an error estimator; check refinement
for each new geometry. See the [finite-thickness validation](default-mesh.md).

Two errors remain in every result and both are the user's to check:

1. **Discretization.** Halve `edge_size`, `grade` and `far_size` together and
   compare. With the default options, impedance errors on the V3–V5 geometries
   below were 0.07–0.44 %. The default/refined difference is a sensitivity,
   not the error: against independent references the default Z0 was low by
   0.13–0.52 %, about 1.4–1.8 times that difference, and above 0.5 % for
   three zero-thickness sections. See
   [default mesh against independent references](default-mesh.md#default-mesh-against-independent-references).
2. **Box truncation.** An `"open"` wall is an insulator, a `"ground"` wall a
   conductor; an open-space line lies between the two. Solve both or move the
   walls outward. For the example microstrip, doubling the box width and the
   air layer changed `z0` by 0.14 %, and open and grounded walls differed by
   0.4 %. Open walls bias microstrip `eps_eff` and Z0 high: about +0.1 to
   +0.4 % in `eps_eff` with a 40h × 20h box, +0.4 to +1.6 % with the microstrip
   template's v1 default box (20h × 10h) and +0.02 to +0.08 % with its v2 default
   box (80h × 40h); see the
   [measured table](design.md).

## Validation

`tests/sipi/test_sipi_references.py` holds these comparisons. The criteria were
fixed before the first run. Measured on 2026-10-26, Linux, Python 3.12, with
the pinned environment `tools/requirements-py312-linux.txt`.

| Case | Reference | Criterion | Measured |
|---|---|---|---|
| V1 two-layer parallel plate, insulating sides, lossy layers | Series capacitors (exact in P1) | C, C_loss, C0, L, `eps_eff`, G within 1e-9 | Passed |
| V2 coaxial line, `b/a = 3`, `eps_r = 2.2` | `C = 2 pi eps / ln(b/a)` | Error ≤ 1e-3 at the finest mesh; fitted order ≥ 1.5 | +3.9e-3, +1.8e-4, −1.1e-4 at sizes 0.2, 0.1, 0.05 mm. The sign changes because the polygonal circle and the conforming solution err in opposite directions, so the fitted order (2.5) is not a clean asymptotic rate |
| V3 zero-thickness stripline, `w/b = 0.5`, `eps_r = 4` | Cohn's exact conformal map, Z0 = 50.216 ohm | Error ≤ 0.5 % at the finest of three meshes; decreasing | −1.0 %, −0.24 %, −0.061 % |
| V4 zero-thickness coupled stripline, `w/b = 0.4`, `s/b = 0.3`, `eps_r = 3.5` | Cohn's exact even/odd maps, 68.591 / 51.077 ohm | Each within 0.5 % | −0.21 % / −0.35 % |
| V5 zero-thickness microstrip, `w/h` 0.5, 1, 2 and `eps_r` 4.3, 9.8 | Hammerstad and Jensen (1980), quoted accuracy 0.01–0.03 % (Z0), 0.2 % (`eps_eff`) | Z0 and `eps_eff` within 1 % with open and with grounded walls; the two within 1 % of each other | Z0 −0.22 % to −0.57 %, `eps_eff` −0.27 % to +0.30 %; walls 0.16–0.33 % apart |

The free-space impedance in every reference is `sqrt(mu0 / eps0)` = 376.730 ohm.
Textbook forms with 120 pi = 376.991 ohm are 6.9e-4 higher and would bias these
comparisons by that amount.

References: S. B. Cohn, "Characteristic impedance of the shielded-strip
transmission line," *IRE Trans. MTT* 2(2), 1954, and "Shielded coupled-strip
transmission line," *IRE Trans. MTT* 3(5), 1955; E. Hammerstad and Ø. Jensen,
"Accurate models for microstrip computer-aided design," *IEEE MTT-S Digest*,
1980.

SIPI requests `meshine.generate(candidate_order="stable")` so equal-radius refinement candidates retain input order. This can change tied meshes from earlier versions; it removes one native/WebAssembly difference, without promising identical meshes across every numerical library version.

## Power planes: DC voltage drop (IR drop)

`PowerPlane` solves the DC voltage on a copper plane fed by regulators and
loaded by devices. The plane is thin, so its potential does not vary through the
thickness t and the in-plane problem is `div(sigma t grad V) = 0`. It is solved
with galerkin's steady 2D conduction ([contract](https://github.com/fieldalgo/openphysics/blob/b8f7c0427b75362ed5e8298bc81682e7076abe4e/docs/packages/galerkin/electric_steady2d.md)),
using t as the extrusion depth.

```python
from sipi import PowerPlane, Source, Sink, circle, rectangle_outline

plane = PowerPlane(rectangle_outline(0, 0, 60e-3, 40e-3), thickness=35e-6,
                   holes=[rectangle_outline(25e-3, 10e-3, 32e-3, 32e-3)],
                   sources=[Source("vrm", circle((6e-3, 6e-3), 2e-3), voltage=1.0)],
                   sinks=[Sink("cpu", circle((48e-3, 26e-3), 3e-3), current=10.0),
                          Sink("mem", circle((50e-3, 8e-3), 1.5e-3), current=3.0)])
r = plane.solve()
r.drop("cpu"), r.terminals["cpu"]["min"], r.power_loss, r.max_current_density
```

[`examples/sipi/plane_ir_drop.py`](../../../examples/sipi/plane_ir_drop.py)
prints this plane. The CPU drop is 13.2 mV and the plane loss 0.17 W.

- **Plane.** The outline is a polygon or a `circle`; `holes` are insulated cutouts.
  Conductivity defaults to `COPPER_CONDUCTIVITY` = 5.80e7 S/m, annealed copper
  at 20 °C (100 % IACS).
- **Terminals.** Each terminal's contact is a hole edge (a `circle` or polygon),
  a straight piece of the outline (`edge(p0, p1)`, both points outline vertices)
  or the whole outline (`"outline"`).
  - A `Source` holds its contact at a fixed voltage.
  - A `Sink` draws its current uniformly over its contact, `J.n = I / (P t)`, with
    P the contact length. A real pad is equipotential with an unknown current
    distribution, so the uniform draw is a simplification. Its effect shrinks as
    pads get small against their distance to other terminals; case D3 below
    measures it together with the plane size.
- **Results.** `solve()` returns an `IRDropResult`.
  - Nodal `potential`, element `current_density` (A/m²) and `sheet_current`
    (A/m), and `power_loss` (W).
  - For every terminal: the mean, minimum and maximum contact voltage and the
    current into the plane (negative at sinks).
  - `drop(sink)` is the source voltage minus the sink's mean voltage.
    `resistance(sink)` is that drop divided by the sink's own current. With
    several loads the drop includes the other loads' current, so this is an
    effective value, not an isolated path resistance.
- **Mesh options.**
  - `edge_size`: target edge length on terminal contacts; default smallest
    terminal size / 12.
  - `far_size`: largest edge length; default outline extent / 30.
  - `grade`: growth per unit distance from terminals; default 0.2.
  - The peak current density sits at contact edges and depends on the mesh
    there; refine before relying on it.
  - Above meshine's 300,000-point limit the message names the terminal that
    sets the default `edge_size`; outline and hole vertices closer than the
    merge distance are named in the refusal and are not moved.

Not modelled in `PowerPlane`: vias and several layers (see
[multilayer voltage drop](plane_stack.md)), current through the thickness, AC effects.
Temperature-dependent copper is optional: `PowerPlane(..., thermal=PlaneThermal(...))`
adds Joule heating, a layer-averaged heat solve with cooling per unit area and the
σ(T) feedback, and returns the plane temperature; see
[power plane temperature](plane_thermal.md).
The plane's outline, thickness and conductivity, and a section layer's thickness and permittivity, can come
from an OpenPhysics document that simcase also solves: [layer stack from an OpenPhysics document](stack.md)
(`sipi.stack`, needs OpenPhysics simcase).
A plane with its terminals and mesh settings is also a saved document, `sipi.ir-drop/1`
(`sipi.ir_drop_document.IRDropDocument`), that `sipi run` runs with the same numbers as
`solve()` and the web app's Power delivery module builds:
[save the analysis and run it again](../../power-plane-drop.md#save-the-analysis-and-run-it-again).
Several copper layers joined by vias, with a ground return, are the experimental
[multilayer voltage drop](plane_stack.md) (`sipi.plane_stack`).
The AC impedance of a power/ground plane pair is a separate module:
[plane-pair impedance](plane_pair.md). Decoupling capacitors, a regulator
and a target impedance on that pair are in the experimental
[power distribution network](pdn.md) module and its saved document `sipi.pdn/1`.
Choosing those capacitors from a small parts list against the target is the experimental
[decoupling capacitor selection](decap_selection.md) (`sipi.decap-selection/1`).
A relative electromigration indicator (Black's equation against a reference condition,
not a lifetime prediction) on a plane result is in [`sipi.electromigration`](electromigration.md).

### Validation (`tests/sipi/test_sipi_plane.py`)

The criteria were fixed before the first run. Measured on 2026-10-26, Linux,
Python 3.12, pinned environment.

| Case | Reference | Criterion | Measured |
|---|---|---|---|
| D1 strip 50 × 5 mm, source and load on the ends | `R = L / (sigma t W)` (exact in P1) | 1e-9 | 2e-14 (R, drop, loss, peak J) |
| D2 annulus a = 1 mm, b = 10 mm, source inside, load on the outline | `dV = I ln(b/a) / (2 pi sigma t)` | ≤ 1e-3 at the finest of three meshes, decreasing | −1.9e-3, −6.1e-4, −3.4e-4 |
| D3 two pads, a = 0.5 mm, d = 10 mm, square plane 100 and 200 mm | `R = acosh(d/2a) / (pi sigma t)` = 0.4693 mΩ (equipotential discs, infinite sheet) | each within 1 %; doubling the plane changes R by ≤ 0.5 % | +0.27 %, −0.19 %; change −0.46 % |
| D4 two loads and a cutout | Joule loss = Σ terminal voltage × current | 1e-9 | passed |

## As a geometry document

`sipi.geometry_v1.to_geometry_v1(section)` writes a cross-section as a version 1
geometry block of the [simcase geometry document](https://github.com/fieldalgo/openphysics/blob/11705b9e68b32091eb40b13b438b7be3584c8550/docs/packages/simcase/geometry_document.md), in
format 0.3 (one component with `length_unit` `"m"` and `depth` null), with its
materials (`relative_permittivity`, `loss_tangent`), conductors and box flags
alongside. It is a plain dictionary and adds no dependency. See [the adapters](https://github.com/fieldalgo/openphysics/blob/11705b9e68b32091eb40b13b438b7be3584c8550/docs/packages/simcase/geometry_reader.md#adapters-from-sipi-and-meshine).

## Model scope and remaining limits

- Quasi-static cross-section extraction does not model geometric/full-wave
  dispersion. [Scalar Debye fitting](dielectric_fit.md) and
  [tensor Debye fitting](tensor_dielectric_fit.md) fit supplied permittivity
  samples with fixed poles (and fixed tensor directions); they do not infer
  those choices or establish the validity of measured material data.
- Time responses have separate contracts: [periodic networks](periodic.md),
  [lossless scalar startup](startup.md), [finite RLGC circuits](rlgc_startup.md)
  and experimental [sampled-channel eyes](eye_diagram.md), a
  [single-channel COM estimate](com_estimate.md) (also a saved document,
  `sipi.com-estimate/1`) and [TDR/TDT](tdr.md).
  Their excitation, boundary and discretization assumptions must be checked
  separately; they do not provide a general Maxwell transient solver.
- [Signal vias](via.md) and [differential via pairs](via_pair.md) have
  quasi-static models with explicit upper frequencies. The
  [bounded 3D TEM-port primitive](ports3d.md) is not a general multimode
  full-wave interconnect-transition model.
- The [plane-pair impedance](plane_pair.md) and the experimental
  [power distribution network](pdn.md) modules cover one plane pair with
  decoupling capacitors, a regulator and a target impedance; a
  [via on a board](via_board.md) solves each cavity it crosses separately.
  Coupling between multiple plane pairs, and between a via and the capacitors
  on its planes, is outside those models.
- Layout import (Gerber, ODB++, IPC-2581) is not implemented. The cross-section
  geometry supports [simple polygons and local masks](polygon_sections.md) and
  [centred trapezoids and planar coatings](manufacturing_sections.md), not
  arbitrary curved or holed polygons. The [local workbench](local_ui.md)
  provides a development UI for the installed engine.
- The electrostatic `L = mu0 eps0 inv(C0)` extraction assumes `mu = mu0`.
  The separate current-diffusion solver accepts
  [spatial positive real permeability](spatial_permeability.md) for linear,
  isotropic, nondispersive magnetic materials; it does not model hysteresis,
  saturation or complex/tensor permeability.

[Frequency-dependent dielectric models and extraction](dielectrics.md).

[One shared-mesh frequency-line model and input JSON](line_model.md) combines
material and conductor extraction with RLGC/S.

[DC/AC metal-volume current diffusion and finite reference plates](conductor_diffusion.md).

[Matched finite-metal/dielectric DC/AC RLGC and versioned JSON](volume_line.md).

[Touchstone input and explicit network comparison](touchstone.md).

[Terminated networks and frequency NEXT/FEXT](termination.md) accept explicit source/load impedances.

[Saved circuit inputs: extraction/network, sources, loads and crosstalk](circuit_document.md).

[Principal-axis dispersive materials](principal_dielectrics.md) reuse the saved line material mapping.

[Fixed-frequency material studies and goals](material_impedance.md) preserve scalar/principal-axis overrides alongside geometry.

[Full-matrix forward-wave diagnostics](characteristic.md) support asymmetric reciprocal RLGC without changing the scalar-mode contract.

[Sampled network-band limits](band.md) evaluate explicit insertion, reflection and crosstalk requirements.

[Measured-versus-model comparison](network_comparison.md) saves port pairs, references, delay removal, frequency alignment, compared quantities and limits as `sipi.network-comparison/1`.

[IBIS buffer data](ibis.md) (experimental) reads basic non-AMI `.ibs` models for edge times, output resistance and package drafts.
