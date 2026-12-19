# Layer stack from an OpenPhysics document (`sipi.stack`)

[한국어](../../locales/ko/pages/packages/sipi/stack.md) · [Power plane temperature](plane_thermal.md) · [Overview](overview.md)

An OpenPhysics format 0.3 document can describe a layered part: its layers and their thicknesses, the
footprint, and the materials, written with units, as `physmat:` records or as temperature tables. simcase
solves heat on that document. `sipi.stack` builds sipi inputs from the same document, so both programs use the
same doubles and the user writes the values once. The document is read by OpenPhysics' `simcase.stack.read_stack`. Its layout,
scope and refusals are described in OpenPhysics' `simcase.stack` documentation. The OpenPhysics `simcase`
package is imported only when one of these functions is called. The module is available as `sipi.stack` and is
not exported from `sipi`.

```python
import json

from sipi import Sink, Source, circle, edge
from sipi.stack import plane_from_stack, read, section_layer

# A three-layer column, written once: simcase solves it, sipi reads it (assumed values)
doc = {"openphysics": "0.3", "name": "column",
       "geometry": {"version": 1, "components": {"column": {
           "dimension": "3d", "length_unit": "mm", "background": {"material": None},
           "domain": {"xmin": 0, "xmax": 11.5, "ymin": 0, "ymax": 7.6, "zmin": 0, "zmax": 1.2},
           "features": [{"name": "stack", "type": "layers", "z0": 0, "layers": [
               {"name": "core", "thickness": 1.155, "material": "substrate"},
               {"name": "plane", "thickness": 0.015, "material": "physmat:copper_vs_temperature"},
               {"name": "buildup", "thickness": 0.03, "material": "buildup"}]}]}}},
       "materials": {"substrate": {"thermal_conductivity": "1.1 W/(m K)"},
                     "buildup": {"thermal_conductivity": "1.1 W/(m K)", "relative_permittivity": 3.3}},
       "physics": {"heat": {"type": "thermal.steady3d",
                            "prescribed_temperature": {"z0": "300 K", "z1": "320 K"}}},
       "mesh": {"element_size": "1 mm"}}
with open("column.json", "w", encoding="utf-8") as f:
    json.dump(doc, f, indent=1)

stack = read("column.json")                                    # read once, take several layers
plane = plane_from_stack(stack, "plane", temperature=316.5,
                         sources=[Source("vrm", edge((0, 0), (0, 7.6e-3)), voltage=1.1)],
                         sinks=[Sink("s0", circle((3.5e-3, 2.5e-3), 0.4e-3), current=2.27)])
layer = section_layer(stack, "buildup", tan_delta=0.005)
assert plane.thickness == stack.layer("plane").thickness and layer.eps_r == 3.3
```

- `plane_from_stack(document, layer, *, sources, sinks, holes=(), temperature=None, component=None, thermal=None)`
  returns a `PowerPlane`. Its outline is the footprint rectangle, its thickness is the layer's, and its
  `conductivity` is the layer material's `electrical_conductivity`. A temperature table needs `temperature`
  (K, or a text such as `"316.5 K"`). A temperature outside the table is refused; nothing is extrapolated.
- `section_layer(document, layer, *, tan_delta=0.0, temperature=None, component=None)` returns a cross-section
  `Layer` with the layer's thickness and its material's real `relative_permittivity`. A permittivity with a
  nonzero imaginary part is refused (`ValueError`). Give the loss as `tan_delta` instead: it stays a sipi input,
  because OpenPhysics documents do not carry `loss_tangent`.
- `read(document, component=None)` returns the stack. `document` is a path, JSON text, a dict, a
  `simcase.Document` or a stack.

Refusals of the document and the stack are OpenPhysics': `DocumentError` and `simcase.stack.StackError`, each
with a diagnostic `code` such as `E-DOMAIN` for a temperature outside a table. This module's own checks raise
`ValueError`.

## Checks

`tests/sipi/test_stack.py` reads `tests/sipi/data/layered_column.json`, a five-layer package column. **Its
dimensions and values are assumptions, not measured data.** The file is the same, byte for byte, as the one
OpenPhysics tests (sha256 checked). The tests check the following:
- The plane's thickness and outline and the section layer's thickness equal the stack's values, bit for bit,
  and those levels are node heights of simcase's heat mesh.
- The plane's conductivity equals physmat's copper table at 150–1357.6 K, bit for bit.
- A document with a constant `"58 MS/m"` plane gives the same power loss and drops, bit for bit, as a
  `PowerPlane` built from float literals.
- Both programs run on the one document.
- Each refusal comes with its code.

## Limits

- Only slab layers over a rectangular footprint are read. Holes, dies smaller than the substrate and footprint
  layers are not.
- Loads such as power, the temperature field and the loss map are not exchanged. The caller passes the
  temperature.
- Copper's table is the sourced physmat table (high-purity copper). It is 2.4–2.7 % above the
  `COPPER_CONDUCTIVITY / (1 + 3.93e-3 (T − 293.15))` law of [power plane temperature](plane_thermal.md) between
  293 and 330 K.
