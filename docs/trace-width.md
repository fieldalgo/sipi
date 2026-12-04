# Find the width of a 100 Ω differential pair

[한국어](trace-width.ko.md)

Assume the gap between two traces is fixed and their widths may change together. The goal is to find a manufacturable width whose differential impedance is within tolerance of 100 Ω.

## Set the stackup and gap

[Open the impedance calculator](https://sipi.fieldalgo.com/calculator/?lang=en#/impedance/catalog). Choose **Microstrip → Equal-width pair → Uniform dielectric**. Enter the dielectric height, relative permittivity and copper thickness from the stackup. Gap S is the distance between the facing edges. Select a dimension field to see what it measures.

## Bound the width search

1. Under **Find a value**, choose trace width as the dimension to change and enter **100 Ω** as the target.
2. Enter the minimum and maximum widths your fabricator supports in mm and the allowable impedance error in Ω. Both traces change width together while the gap stays fixed.
3. Run the search and read the width and its refined check. Choose **Use this value** to apply the width to the design.

**If the search stops**, read the differential impedances at the two endpoint widths. If both are above 100 Ω or both are below it, the interval does not bracket the target. Adjust the limits within the fabrication range or revisit the fixed gap and stackup.

[Work through a numerical pair example](packages/sipi/tutorials/02-differential-pair.md) · [Account for fabrication tolerances](packages/sipi/tutorials/04-tolerance-and-yield.md)
