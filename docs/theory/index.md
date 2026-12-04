# Theory & validation

[한국어](index.ko.md)

Before accepting a design value, identify the physical quantity, the numerical resolution and the comparison used to check it.

| Question | Where to look |
| --- | --- |
| How does section impedance differ from the reflection at a port? | [Interpret impedance, loss and eye results](../interpretation.md) |
| How much does the result change when the mesh is finer or the outer boundary is farther away? | [Mesh and box exercise](../packages/sipi/tutorials/06-reading-accuracy.md), [accuracy and validation methods](../reference/accuracy.md) |
| Under what conditions can a measured channel be compared with a model? | [Network comparison](../packages/sipi/network_comparison.md) |

For example, hold trace dimensions fixed and change only the mesh when checking an impedance result. Then hold the mesh settings fixed and vary the outer boundary. Compare the two changes with the design tolerance to decide which setting needs more attention.

```{toctree}
:hidden:
:maxdepth: 1

../interpretation
../reference/accuracy
```
