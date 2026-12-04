# API reference

[한국어](reference.ko.md)

Look up signatures and parameters in the [public Python API](packages/sipi/api.md). Use the [glossary](packages/sipi/glossary.md) for quantities and units, and the [saved schemas](packages/sipi/json_schemas.md) for file formats.

[Choosing a model](choose-model.md) explains which calculation fits a stackup and frequency range. For a particular input or result, select its topic below.

## Cross-sections and materials

- **[Geometry and section templates](reference/geometry.md)** — Ground planes, dielectric layers and trace arrangements
- **[Materials and conductor loss](reference/materials.md)** — Permittivity, loss tangent and foil properties
- **[Transmission-line extraction](reference/extraction.md)** — RLGC per unit length and numerical methods
- **[Design and fabrication tolerance](reference/design.md)** — Targets, bounds and yield

## Channels and power delivery

- **[Networks and frequency response](reference/networks.md)** — S-parameters, Touchstone, loss and delay
- **[Time response and eyes](reference/time.md)** — Pulse response, TDR and statistical eyes
- **[Power integrity and vias](reference/power.md)** — DC drop and frequency-dependent plane impedance

## Verification and automation

- **[Accuracy and validation](reference/accuracy.md)** — Mesh refinement, convergence and acceptance criteria
- **[API, units and saved formats](reference/api.md)** — Function arguments, physical quantities and file versions
- **[Saved workflows](reference/workflows.md)** — Inputs, calculation records, applications and SDK

[Documentation and contributor resources](documentation.md)

```{toctree}
:hidden:
:maxdepth: 1

choose-model
reference/api
reference/geometry
reference/materials
reference/extraction
reference/design
reference/networks
reference/time
reference/power
reference/workflows
```
