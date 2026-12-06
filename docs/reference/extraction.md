# Line extraction and numerical methods

[한국어](extraction.ko.md)

For a new ordinary surface-loss line, begin with [default panel currents](../packages/sipi/default_line.md).
Use [explicit current methods](../packages/sipi/method_line.md) when reproducing a method or choosing
one of the specialist numerical paths below. The [model chooser](../choose-model.md)
connects each choice to its geometry and frequency limits.

R, L, G and C are per-length matrices. Keep geometry, materials, frequency samples
and conductor ordering together; a network also needs length and port references.
[Multiline extraction](../packages/sipi/multiline.md) is a different, experimental route from
measurements with identical launches. It does not solve a PCB cross-section or
perform a complete VNA calibration. Total bounded 3D capacitance belongs in the
[electrostatics chapter](power.md).

## Choose a line calculation

```{toctree}
:maxdepth: 1

../packages/sipi/default_line
../packages/sipi/line_model
../packages/sipi/method_line
../packages/sipi/quasistatic_line_document
../packages/sipi/volume_line
```

## Extract propagation from measurements

```{toctree}
:maxdepth: 1

../packages/sipi/multiline
```

## Panel currents and surface assignments

```{toctree}
:maxdepth: 1

../packages/sipi/panel_line
../packages/sipi/panel_conductor
../packages/sipi/open_panel_line
../packages/sipi/two_ground_panel_line
../packages/sipi/two_ground_conductor
../packages/sipi/boundary_conductor
../packages/sipi/face_conductor
../packages/sipi/face_line
../packages/sipi/reference_surfaces
../packages/sipi/ground_faces
../packages/sipi/ground_face_line
../packages/sipi/grounded_face_panel_line
../packages/sipi/grounded_corner_face_panel_line
../packages/sipi/two_ground_face_conductor
../packages/sipi/two_ground_face_panel_line
../packages/sipi/layered_panel_line
```

## Shape derivatives and FEM current methods

```{toctree}
:maxdepth: 1

../packages/sipi/corner_document
../packages/sipi/corner_fem_line
../packages/sipi/corner_mesh_control
../packages/sipi/dual_cell_conductor
../packages/sipi/fem_shape_adaptive_document
../packages/sipi/fem_shape_conductor
../packages/sipi/fem_shape_line
../packages/sipi/fem_shape_loss
../packages/sipi/panel_shape_conductor
../packages/sipi/panel_shape_faces
../packages/sipi/shape_face_conductor
../packages/sipi/shape_face_panel_line
../packages/sipi/shape_panel_line
../packages/sipi/shape_reference_conductor
../packages/sipi/shape_reference_panel_line
```

## Corner currents, active conductors and guard traces

```{toctree}
:maxdepth: 1

../packages/sipi/two_ground_corner_conductor
../packages/sipi/two_ground_corner_face_panel_line
../packages/sipi/two_ground_harmonic_guard_corner_conductor
../packages/sipi/two_ground_harmonic_guard_corner_face_panel_line
../packages/sipi/two_ground_harmonic_three_active_corner_conductor
../packages/sipi/two_ground_harmonic_three_active_corner_face_panel_line
../packages/sipi/two_ground_linear_corner_conductor
../packages/sipi/two_ground_linear_corner_face_panel_line
```

## Anisotropy, launch profiles and execution reuse

```{toctree}
:maxdepth: 1

../packages/sipi/forward_profile
../packages/sipi/tensor_electrostatics
../packages/sipi/two_ground_current_reuse
../packages/sipi/two_ground_execution
../packages/sipi/two_ground_mesh_reuse
```
