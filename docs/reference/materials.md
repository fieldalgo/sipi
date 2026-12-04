# Materials and conductor loss

[한국어](materials.ko.md)

Select a material from its measured inputs, then choose how to compute its effect.
The [dielectric decision table](../packages/sipi/datasheet_dielectric.md) starts with one-point,
multi-point or dense frequency data. [Surface roughness](../packages/sipi/roughness.md) distinguishes
sphere populations, ten-point Rz and RMS height; those metrics are not interchangeable.

For high-frequency line loss, follow the [model chooser](../choose-model.md#3-choose-how-conductor-loss-is-calculated).
DC and metal-volume diffusion have a separate resolution contract. An inferred
[effective shunt loss](../packages/sipi/loss_inference.md) is not automatically a laminate loss tangent.
The [materials tutorial](../packages/sipi/tutorials/03-materials-and-loss.md) provides a worked starting point.

## Select and fit a dielectric

```{toctree}
:maxdepth: 1

../packages/sipi/datasheet_dielectric
../packages/sipi/dielectrics
../packages/sipi/dielectric_fit
../packages/sipi/dielectric_fit_document
../packages/sipi/uniform_dielectric
```

## Surface loss, foil roughness and inferred loss

```{toctree}
:maxdepth: 1

../packages/sipi/conductor
../packages/sipi/roughness
../packages/sipi/cannonball
../packages/sipi/roughness_fit
../packages/sipi/groiss
../packages/sipi/layered_metal
../packages/sipi/loss_inference
```

## Directional dielectric data

```{toctree}
:maxdepth: 1

../packages/sipi/principal_dielectrics
../packages/sipi/tensor_debye
../packages/sipi/tensor_dielectric_fit
../packages/sipi/tensor_dielectric_fit_document
```

## Resolved metal currents and material profiles

```{toctree}
:maxdepth: 1

../packages/sipi/conductivity_profile
../packages/sipi/conductivity_profile_document
../packages/sipi/conductor_diffusion
../packages/sipi/spatial_permeability
```
