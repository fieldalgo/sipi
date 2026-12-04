# Geometry and section templates

[한국어](geometry.ko.md)

Choose the return conductors and dielectric interfaces before choosing a template.
The [model chooser](../choose-model.md#1-match-the-physical-structure) compares common
structures; the lists below cover their less common variants.

For a first section, use the [microstrip tutorial](../packages/sipi/tutorials/01-first-microstrip.md).
For unequal pairs, read the [forward-current impedance definition](../packages/sipi/asymmetric_pair.md):
it is not the symmetric even/odd construction. Python lengths are in metres;
check whether a template's height includes copper. Bounded3D grids and apertures
are cataloged under [power and electrostatics](power.md).

## Start with a section and editable inputs

```{toctree}
:maxdepth: 1

../packages/sipi/overview
../packages/sipi/design
../packages/sipi/template_document
../packages/sipi/manufacturing_sections
../packages/sipi/polygon_sections
```

## Layers, reference planes and coplanar grounds

```{toctree}
:maxdepth: 1

../packages/sipi/layered_microstrip
../packages/sipi/layered_stripline
../packages/sipi/dual_stripline
../packages/sipi/cutout_reference_microstrip
../packages/sipi/one_sided_coplanar
../packages/sipi/unbacked_coplanar
../packages/sipi/coupled_coplanar
../packages/sipi/coplanar_stripline
../packages/sipi/layered_grounded_coplanar
../packages/sipi/layered_unbacked_coplanar
../packages/sipi/layered_coplanar_stripline
```

## Planar coatings and films following copper

```{toctree}
:maxdepth: 1

../packages/sipi/coated_coplanar
../packages/sipi/coated_pair
../packages/sipi/coated_unbacked
../packages/sipi/conformal_coating
../packages/sipi/conformal_coplanar
../packages/sipi/layered_coated_coplanar
../packages/sipi/layered_coated_microstrip
../packages/sipi/layered_conformal_coplanar
../packages/sipi/layered_conformal_microstrip
```

## Broadside and unequal pairs

```{toctree}
:maxdepth: 1

../packages/sipi/asymmetric_broadside
../packages/sipi/asymmetric_coated_coplanar
../packages/sipi/asymmetric_coated_microstrip
../packages/sipi/asymmetric_coated_unbacked_coplanar
../packages/sipi/asymmetric_conformal_coplanar
../packages/sipi/asymmetric_conformal_microstrip
../packages/sipi/asymmetric_conformal_unbacked
../packages/sipi/asymmetric_coplanar
../packages/sipi/asymmetric_coplanar_stripline
../packages/sipi/asymmetric_layered_coplanar_stripline
../packages/sipi/asymmetric_layered_microstrip
../packages/sipi/asymmetric_layered_stripline
../packages/sipi/asymmetric_pair
../packages/sipi/asymmetric_pitch
../packages/sipi/asymmetric_stripline
../packages/sipi/asymmetric_unbacked_coplanar
../packages/sipi/layered_broadside
../packages/sipi/split_gap_broadside
../packages/sipi/tapered_broadside
```

## Explicit interfaces inside metal

```{toctree}
:maxdepth: 1

../packages/sipi/metal_cores
```
