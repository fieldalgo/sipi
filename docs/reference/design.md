# Design, tolerance and yield

[한국어](design.ko.md)

Work in this order: choose the quantity, vary dimensions/materials, assess the
mesh and outer domain, then evaluate manufacturing samples and select a candidate.
Start with the [tolerance and yield tutorial](../packages/sipi/tutorials/04-tolerance-and-yield.md)
and the [basic study](../packages/sipi/study.md). The specialist families below retain their own
current methods, signal counts, frequency grids and saved formats.

A manufacturing sample is counted once even when it is checked at several
frequencies or against multiple impedance conditions. A disagreement between
resolution levels is `unresolved`; every evaluation being `complete` does not
imply `accepted=true`. Use the [accuracy chapter](accuracy.md) alongside a goal
or yield result. Saved-document pages sit beside their calculation families.

## First sweep, dimension target and manufacturing samples

```{toctree}
:maxdepth: 1

../packages/sipi/study
../packages/sipi/line_study
../packages/sipi/line_goal
../packages/sipi/line_goal_document
../packages/sipi/length_design
../packages/sipi/yield
../packages/sipi/line_yield
../packages/sipi/yield_design
../packages/sipi/lossy_yield_design
```

## Material variables and joint geometry/material targets

```{toctree}
:maxdepth: 1

../packages/sipi/material_variables
../packages/sipi/material_goals
../packages/sipi/material_impedance
../packages/sipi/pair_material_design
../packages/sipi/pair_material_document
```

## Paired lines and explicit forward-current targets

```{toctree}
:maxdepth: 1

../packages/sipi/common_forward_goal_document
../packages/sipi/common_forward_line_goal
../packages/sipi/common_forward_line_study
../packages/sipi/common_forward_line_yield
../packages/sipi/common_forward_yield_design
../packages/sipi/differential_goal_document
../packages/sipi/differential_line_goal
../packages/sipi/differential_line_study
../packages/sipi/pair_design
../packages/sipi/pair_design_document
../packages/sipi/pair_line_goal
../packages/sipi/pair_line_goal_document
../packages/sipi/sampled_design
../packages/sipi/sampled_design_document
```

## Layered and single-line numerical methods

```{toctree}
:maxdepth: 1

../packages/sipi/corner_fem_goal
../packages/sipi/corner_fem_goal_document
../packages/sipi/corner_fem_study
../packages/sipi/corner_goal
../packages/sipi/corner_goal_document
../packages/sipi/corner_study
../packages/sipi/fem_shape_goal
../packages/sipi/fem_shape_goal_document
../packages/sipi/fem_shape_study
../packages/sipi/layered_goal
../packages/sipi/layered_panel_goal
../packages/sipi/layered_panel_goal_document
../packages/sipi/layered_panel_study
../packages/sipi/layered_sampled_panel_goal
../packages/sipi/layered_sampled_panel_goal_document
../packages/sipi/layered_sampled_panel_study
../packages/sipi/layered_selection
../packages/sipi/layered_study
../packages/sipi/two_ground_corner_face_line_goal
../packages/sipi/two_ground_corner_face_line_goal_document
../packages/sipi/two_ground_corner_face_line_study
../packages/sipi/two_ground_face_line_goal
../packages/sipi/two_ground_face_line_goal_document
../packages/sipi/two_ground_face_line_study
../packages/sipi/two_ground_face_yield
../packages/sipi/two_ground_line_goal
../packages/sipi/two_ground_line_goal_document
../packages/sipi/two_ground_line_study
../packages/sipi/two_ground_line_yield
../packages/sipi/two_ground_linear_corner_face_line_goal
../packages/sipi/two_ground_linear_corner_face_line_goal_document
../packages/sipi/two_ground_linear_corner_face_line_study
```

## Panel pairs: targets, tolerance and candidate selection

```{toctree}
:maxdepth: 1

../packages/sipi/panel_pair_goal
../packages/sipi/panel_pair_goal_document
../packages/sipi/panel_pair_selection
../packages/sipi/panel_pair_study
../packages/sipi/panel_pair_yield
../packages/sipi/sampled_panel_pair_goal
../packages/sipi/sampled_panel_pair_goal_document
../packages/sipi/sampled_panel_pair_selection
../packages/sipi/sampled_panel_pair_study
../packages/sipi/sampled_panel_pair_yield
../packages/sipi/shape_panel_pair_goal
../packages/sipi/shape_panel_pair_goal_document
../packages/sipi/shape_panel_pair_study
../packages/sipi/shape_panel_pair_yield
../packages/sipi/shape_sampled_panel_pair_goal
../packages/sipi/shape_sampled_panel_pair_goal_document
../packages/sipi/shape_sampled_panel_pair_study
../packages/sipi/shape_sampled_panel_pair_yield
```

## Two-ground pairs and shared evaluations

```{toctree}
:maxdepth: 1

../packages/sipi/two_ground_face_pair_goal
../packages/sipi/two_ground_face_pair_goal_document
../packages/sipi/two_ground_face_pair_study
../packages/sipi/two_ground_face_sampled_pair_goal
../packages/sipi/two_ground_face_sampled_pair_goal_document
../packages/sipi/two_ground_face_sampled_pair_selection
../packages/sipi/two_ground_face_sampled_pair_study
../packages/sipi/two_ground_face_sampled_pair_yield
../packages/sipi/two_ground_pair_goal
../packages/sipi/two_ground_pair_goal_document
../packages/sipi/two_ground_pair_study
../packages/sipi/two_ground_pair_yield
../packages/sipi/two_ground_sampled_pair_goal
../packages/sipi/two_ground_sampled_pair_goal_document
../packages/sipi/two_ground_sampled_pair_selection
../packages/sipi/two_ground_sampled_pair_study
../packages/sipi/two_ground_sampled_pair_yield
../packages/sipi/two_ground_study_reuse
```
