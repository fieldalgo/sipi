# Power integrity and vias

[한국어](power.ko.md)

For DC copper-plane voltage drop, begin with the
[DC plane voltage-drop guide](../power-plane-drop.md).
The AC [PDN](../packages/sipi/pdn.md) and [plane-pair](../packages/sipi/plane_pair.md) models are experimental;
use their stated ports, boundaries and frequency assumptions.
The relative [electromigration indicator](../packages/sipi/electromigration.md) ranks the regions
of a DC plane result against a reference state; it does not predict a lifetime.
The optional [plane temperature](../packages/sipi/plane_thermal.md) model feeds Joule heating back
into the copper conductivity and returns the temperature that indicator can use.
A plane's outline, thickness and conductivity can come from the
[layer stack of an OpenPhysics document](../packages/sipi/stack.md) that simcase also solves.

The 3D electrostatic and grid/aperture families below solve explicitly bounded
static problems. They return **total capacitance in F**, not per-length RLGC,
a return-current inductance, or a general full 3D PCB solution. A saved input
does not broaden that physical scope. Keep their geometry and boundary limits
with any comparison or design study.

## DC plane drop, AC plane models and vias

```{toctree}
:maxdepth: 1

../packages/sipi/electromigration
../packages/sipi/plane_thermal
../packages/sipi/plane_stack
../packages/sipi/stack
../packages/sipi/pdn
../packages/sipi/decap_selection
../packages/sipi/plane_pair
../packages/sipi/via
../packages/sipi/via_board
../packages/sipi/via_tm0
../packages/sipi/via_pair
```

## Explicit-mesh 3D electrostatics

```{toctree}
:maxdepth: 1

../packages/sipi/capacitance3d
../packages/sipi/partitioned_capacitance
../packages/sipi/ports3d
```

## Local aperture capacitance and design

```{toctree}
:maxdepth: 1

../packages/sipi/circular_aperture
../packages/sipi/elliptical_aperture
../packages/sipi/aperture_studies
```

## Bounded grid and trace capacitance

```{toctree}
:maxdepth: 1

../packages/sipi/grid_plate
../packages/sipi/grid_plate_document
../packages/sipi/strip_grid
../packages/sipi/strip_grid_document
../packages/sipi/asymmetric_volume_grid_pair
../packages/sipi/asymmetric_volume_grid_pair_document
../packages/sipi/thick_grid_strip
../packages/sipi/thick_grid_strip_document
../packages/sipi/volume_grid_pair
../packages/sipi/volume_grid_pair_document
../packages/sipi/volume_grid_strip
../packages/sipi/volume_grid_strip_document
```
