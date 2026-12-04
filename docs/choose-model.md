# Choose a cross-section and loss model

[한국어](choose-model.ko.md)

Start with the structure and the result you need. A cross-section calculation
describes a uniform length of line; its per-length matrices are not a model of a
connector, a finite cutout transition or an entire routed board. For a first
calculation, follow [the microstrip tutorial](packages/sipi/tutorials/01-first-microstrip.md).
Use this page when adapting that example to a stackup or adding frequency-dependent loss.

## 1. Match the physical structure

Write down the signal and return conductors, dielectric interfaces, widths,
thicknesses and clearances. Python geometry lengths are in **metres**; the
[local Workbench](packages/sipi/local_ui.md) labels its geometry inputs in mm.
Check each template's height convention before transferring a stackup drawing.

| Your cross-section | Start here | What needs a separate choice |
|---|---|---|
| One surface trace above a continuous ground plane | [Microstrip example](packages/sipi/tutorials/01-first-microstrip.md) | Finite copper thickness and loss are separate inputs. |
| Equal traces carrying a differential signal | [Differential-pair example](packages/sipi/tutorials/02-differential-pair.md) | An unequal pair needs an [explicit forward-current target](packages/sipi/asymmetric_pair.md), not the symmetric even/odd shortcut. |
| A surface trace above two substrate layers | [Layered microstrip](packages/sipi/layered_microstrip.md) | Each layer retains its own height and material. |
| A trace between reference planes | [Stripline and templates](packages/sipi/design.md), [two-dielectric stripline](packages/sipi/layered_stripline.md) | Use [broadside geometry](packages/sipi/layered_broadside.md) for signals on different vertical levels. |
| Ground copper beside the signal | [One-sided coplanar](packages/sipi/one_sided_coplanar.md), [buried coplanar](packages/sipi/coplanar_stripline.md) or [unbacked coplanar](packages/sipi/unbacked_coplanar.md) | A backing plane and finite side grounds are distinct conductors; include the ones actually present. |
| Tapered copper or coating | [Trapezoids and planar coating](packages/sipi/manufacturing_sections.md), [normal-thickness coating](packages/sipi/conformal_coating.md) | A flat coating surface and a film following the copper surface describe different geometries. |
| A shape outside the named templates | [Polygon conductors and local dielectrics](packages/sipi/polygon_sections.md) | Check the selected field/current solver's polygon and boundary restrictions. |

**Example: a deeper reference plane.** With two continuous substrate layers and
no intervening copper, use `layered_microstrip`. If an inner ground plane remains
on both sides of a cutout, use [cutout-reference microstrip](packages/sipi/cutout_reference_microstrip.md)
to include those strips. Its `upper_height` includes inner-plane copper;
`layered_microstrip` substrate heights exclude copper. The finite width of the
remaining strips and the numerical outer box need separate checks. This 2D model
does not capture entering or leaving a cutout of finite length.

To find a less common variant, use the [geometry chapter](reference/geometry.md).
Bounded3D grid/aperture models instead return **total capacitance in F**; use the
[power and electrostatics chapter](reference/power.md), not those values as per-length C.

## 2. Choose a dielectric from the data available

| Available evidence | Model route | Check before using the result |
|---|---|---|
| Dk and Df at one frequency | [Causal replacement](packages/sipi/datasheet_dielectric.md) with a wideband model | It matches that point; it does not supply measured broadband evidence. |
| Dk and Df at several frequencies | [Datasheet fit](packages/sipi/datasheet_dielectric.md) | Inspect `accepted` and the Dk/Df errors. A returned model may fail the requested tolerance. |
| Dense measured permittivity | [Fixed-pole Debye fitting](packages/sipi/dielectric_fit.md) | Check fit residuals and the frequency range. Tabulated interpolation is an alternative for frequency-domain use, without a causality guarantee. |
| Direction-dependent material data | [Principal-axis materials](packages/sipi/principal_dielectrics.md) or [tensor Debye models](packages/sipi/tensor_debye.md) | Specify directions as well as values; isotropic data does not determine anisotropy. |

For a single-frequency calculation, the template's constant `tan_delta` can
represent that frequency. For pulse and eye work, select a causal broadband
material model and inspect the [material/eye example](packages/sipi/tutorials/18-materials-and-the-eye.md).
A fitted model's rolloffs are not a measured validity range. Debye startup engines
accept only 1–4 poles, whereas the default datasheet realization has 36: use the
[pole-reduction instructions](packages/sipi/datasheet_dielectric.md#time-domain-use-fewer-poles)
and check the chosen band when preparing input for those engines.

## 3. Choose how conductor loss is calculated

The electric field gives dielectric C/G and external L. Conductor R and internal L
need their own model and convergence assessment. Close agreement in C alone is
not a conductor-loss accuracy check.

| Need | Start with | Limits that affect the choice |
|---|---|---|
| High-frequency loss with one surface law per conductor | [Saved line with default panel currents](packages/sipi/default_line.md) | Supported boundary combinations are bottom ground/open top and sides; two grounds/open sides; or all-open boundaries with finite return traces. Convexity, clearance, box aspect ratio and quadrature checks still apply. |
| Different roughness or metal on different faces | [Face-resolved paths](packages/sipi/default_line.md#version-10-per-face-roughness-between-two-grounds) | Version 10 admits panel face laws between two grounds with open sides. A bottom-ground section uses a different [shape-face panel path](packages/sipi/shape_face_panel_line.md) with its own restrictions. Do not average all-smooth and all-rough line results. |
| DC or currents resolved inside finite metal | [Conductor diffusion](packages/sipi/conductor_diffusion.md), then [matched volume line](packages/sipi/volume_line.md) | At positive frequency every metal triangle edge must be no larger than its local skin depth; this necessary resolution gate is not a convergence result. |
| Reproduce a saved older calculation or select a specialist method | [Explicit current methods](packages/sipi/method_line.md) and [original line schemas](packages/sipi/line_model.md) | P1 surface-current extraction and metal-volume diffusion are different calculations. Method choice is explicit; a rejected panel solve does not fall back automatically. |

The [surface-loss model](packages/sipi/conductor.md) requires positive frequency,
finite copper thickness and skin depth no more than one fifth of its specified
conductor dimensions, plus its conductivity-ratio check. It is not a DC model.
Both surface and volume methods need refinement checks; satisfying their input
gates does not establish accuracy for a measured board.

Choose roughness from its measurement definition: explicit sphere radii/areas
for [causal Huray](packages/sipi/roughness.md), ten-point Rz for the
[Cannonball mapping](packages/sipi/cannonball.md), or the documented RMS models
for their stated frequency-domain use. The metrics are not interchangeable.
Broadband time response needs a causal surface law as well as a causal dielectric.

## 4. Read the result and keep its evidence

Run the existing [materials and loss example](packages/sipi/tutorials/03-materials-and-loss.md)
for the basic separation of losses, then the [default panel-line example](packages/sipi/default_line.md)
for a reproducible saved frequency sweep. Keep geometry, materials, frequencies
and conductor ordering together. R [Ω/m], L [H/m], G [S/m] and C [F/m] are
per-length quantities; S also depends on line length and port reference.

Before using a design value, follow [reading accuracy](packages/sipi/tutorials/06-reading-accuracy.md):
refine the relevant mesh/panels and enlarge the outer domain while checking the
quantity you will use. Keep failed evaluations and distinguish computation
completion from meeting the requested tolerance. Then continue to
[design and tolerance](reference/design.md), [networks](reference/networks.md),
or [time response](reference/time.md).
