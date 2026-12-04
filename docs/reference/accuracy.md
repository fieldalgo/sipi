# Accuracy and validation

[한국어](accuracy.ko.md)

Use [result interpretation](../interpretation.md) to identify the quantity you need.
Start with [reading accuracy](../packages/sipi/tutorials/06-reading-accuracy.md), then choose
the resolution assessment for the current method and quantity you use.
Refine the mesh or panels separately from enlarging the outer domain. Matching
capacitance does not establish conductor-loss accuracy, and a solver completing
does not imply that a requested tolerance was met.

Keep failure records and the named output quantities. Numerical agreement is
evidence for the compared resolutions and fixtures; it is not measured-board
accuracy or a guarantee over every geometry. In manufacturing studies, retain
`unresolved` samples when resolution levels give different decisions.

## Understand evidence and refine the quantity you use

```{toctree}
:maxdepth: 1

../packages/sipi/accuracy
../packages/sipi/default-mesh
../packages/sipi/line_resolution
../packages/sipi/line_resolution_document
../packages/sipi/adaptive_line_resolution
../packages/sipi/adaptive_resolution_document
../packages/sipi/reference_line
../packages/sipi/element_energy
```

## Panel-current and geometry-energy resolution

```{toctree}
:maxdepth: 1

../packages/sipi/adaptive_panel_resolution
../packages/sipi/adaptive_panel_resolution_document
../packages/sipi/adaptive_shape_panel_resolution
../packages/sipi/adaptive_shape_panel_resolution_document
../packages/sipi/corner_fem_resolution
../packages/sipi/fem_shape_adaptive_resolution
../packages/sipi/fem_shape_references
../packages/sipi/fem_shape_resolution
../packages/sipi/fem_shape_resolution_document
../packages/sipi/panel_resolution
../packages/sipi/panel_resolution_document
../packages/sipi/shape_panel_resolution
../packages/sipi/shape_panel_resolution_document
```

## Two-ground faces, corners and active-conductor models

```{toctree}
:maxdepth: 1

../packages/sipi/adaptive_two_ground_face_resolution
../packages/sipi/adaptive_two_ground_face_resolution_document
../packages/sipi/two_ground_corner_face_resolution
../packages/sipi/two_ground_corner_face_resolution_document
../packages/sipi/two_ground_face_resolution
../packages/sipi/two_ground_face_resolution_document
../packages/sipi/two_ground_harmonic_guard_corner_face_resolution
../packages/sipi/two_ground_harmonic_guard_corner_face_resolution_document
../packages/sipi/two_ground_harmonic_three_active_corner_face_resolution
../packages/sipi/two_ground_harmonic_three_active_corner_face_resolution_document
../packages/sipi/two_ground_linear_corner_face_resolution
../packages/sipi/two_ground_linear_corner_face_resolution_document
../packages/sipi/two_ground_resolution
```

## Resolution-aware manufacturing yield

```{toctree}
:maxdepth: 1

../packages/sipi/panel_resolution_yield
../packages/sipi/panel_resolution_yield_document
../packages/sipi/sampled_panel_resolution_yield
../packages/sipi/sampled_panel_resolution_yield_document
../packages/sipi/two_ground_face_sampled_resolution_yield
../packages/sipi/two_ground_face_sampled_resolution_yield_document
```
