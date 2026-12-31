# How much DC voltage reaches the load?

[한국어](power-plane-drop.ko.md)

A 1.000 V regulator feeds a 10 A processor and a 3 A memory device on one copper plane. The processor must receive at least 0.990 V in this example. Will the layout meet that requirement? Use the installed Python engine from [Getting started](getting-started.md).

![Drop in millivolts across the copper plane with the supply at bottom left, a slot in the centre, and the two loads at right](figures/plane-voltage-drop.png)

The map shows the calculated drop from the regulator voltage. The rectangular opening has no copper. As current flows around it and towards the two loads, voltage varies even within a contact. The white circular regions are the terminal openings; the model places the supply or load on their edges.

## Place the source and the two loads

Use a 60 × 40 mm plane of 35 µm copper. Supply voltage and load currents are prescribed; the solver calculates contact voltages and dissipation. The Python geometry uses metres. Keep the loads, slot and feed positions fixed for the first run.

```python
from sipi import PowerPlane, Sink, Source, circle, rectangle_outline

plane = PowerPlane(
    rectangle_outline(0, 0, 60e-3, 40e-3),
    thickness=35e-6,
    holes=[rectangle_outline(25e-3, 10e-3, 32e-3, 32e-3)],
    sources=[Source("vrm", circle((6e-3, 6e-3), 2e-3), voltage=1.0)],
    sinks=[Sink("cpu", circle((48e-3, 26e-3), 3e-3), current=10.0),
           Sink("mem", circle((50e-3, 8e-3), 1.5e-3), current=3.0)])
result = plane.solve()

for name in ("cpu", "mem"):
    print(name, f"{result.terminals[name]['mean']:.4f} V", f"{result.drop(name) * 1000:.1f} mV")
print("Source current:", round(result.terminals["vrm"]["current"], 3), "A")
print("Copper loss:", round(result.power_loss, 3), "W")
```

`solve()` returns an `IRDropResult`: the copper `mesh` [m], nodal `potential`
[V], element `current_density` [A/m^2] and `sheet_current` [A/m], `power_loss`
[W] and per-terminal `terminals` records, with `drop(sink)` [V],
`resistance(sink)` [ohm] and `max_current_density` [A/m^2].

## Compare the contacts

| Load | Current drawn | Mean contact voltage | Drop from 1.000 V |
| --- | ---: | ---: | ---: |
| Processor | 10 A | 0.9868 V | 13.2 mV |
| Memory | 3 A | 0.9878 V | 12.2 mV |

The processor misses the 0.990 V requirement by about 3.2 mV even at its **mean** contact voltage. If the specification applies everywhere at the contact, read its minimum with `result.terminals["cpu"]["min"]` (about 0.9864 V). The source supplies 13 A, which balances the two specified loads. About 0.169 W is dissipated in the copper.

With the same currents, increasing the copper thickness reduces the drop. Try changing only `thickness` to `70e-6` and compare both contact means. A tolerance on the supply voltage or contact resistance requires its own assumption.

## Save the analysis and run it again

The same plane can be a saved document, `sipi.ir-drop/1`, that keeps everything the run needs: the outline and cutouts, the copper thickness and conductivity, every terminal with its contact and its voltage or current, and the mesh settings. Lengths are metres. A contact is a pad (`polygon` or `circle`), a straight piece of the outline (`{"edge": [[x0, y0], [x1, y1]]}`) or the whole outline (`{"outline": true}`). Running the saved file gives the numbers of `plane.solve()` above.

```python
from sipi.execution import execute_saved
from sipi.ir_drop_document import IRDropDocument


def pad(x, y, radius):
    return {"circle": {"center": [x, y], "radius_m": radius, "segments": 32}}


def box(x0, y0, x1, y1):
    return {"polygon": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]}


saved = IRDropDocument(
    box(0, 0, 60e-3, 40e-3), 35e-6,
    [{"name": "vrm", "role": "source", "contact": pad(6e-3, 6e-3, 2e-3), "voltage_v": 1.0},
     {"name": "cpu", "role": "sink", "contact": pad(48e-3, 26e-3, 3e-3), "current_a": 10.0},
     {"name": "mem", "role": "sink", "contact": pad(50e-3, 8e-3, 1.5e-3), "current_a": 3.0}],
    holes=[box(25e-3, 10e-3, 32e-3, 32e-3)])
with open("sipi-ir-drop.json", "w", encoding="utf-8") as stream:
    stream.write(saved.dumps() + "\n")

with open("sipi-ir-drop.json", encoding="utf-8") as stream:
    rerun = execute_saved(stream.read())["result"]
for sink in rerun["sinks"]:
    print(sink["name"], f"{sink['drop_v'] * 1000:.1f} mV", f"{sink['resistance_ohms'] * 1000:.3f} mOhm")
```

```bash
sipi validate sipi-ir-drop.json --output canonical.json
sipi run sipi-ir-drop.json --output result.json
```

`sipi validate` writes the canonical text without solving; `sipi run` writes a receipt whose `result` holds, for every terminal in the document's order, `mean_v`, `min_v`, `max_v` and `current_a`; for every sink `drop_v` and `resistance_ohms` (null when the plane has several sources); and `power_loss_w`, `max_current_density_a_per_m2` and the mesh size. With `"output": {"field": true}` the result also holds the mesh nodes, triangles, nodal `potential_v` and element `current_density_a_per_m2` for a map. The plane thermal model is not part of this document.

In the SIPI web app and the installed application the same document is built and run under **Power delivery → DC voltage drop (IR drop)** (`#/power/irdrop`), which draws the drop map and opens saved files and receipts: see [the workbench guide](../workbench/POWER.md#dc-voltage-drop).

## Several layers joined by vias

A supply often runs on more than one copper layer, with vias between them and a
ground plane for the return. The experimental [multilayer voltage drop](packages/sipi/plane_stack.md)
(`sipi.plane_stack`) solves such a stack.
- Every layer is a plane like the one above, with its own outline, cutouts, thickness
  and height.
- A via joins layers through a finite barrel contact and has the barrel's DC resistance.
- A load can return its current through a ground layer.

Its saved form is `sipi.ir-drop/2`: `layers`, `sources` (each on a layer), `loads` (a
`supply` contact and an optional `return` contact on another layer), `vias` (a
contact, the layers in order, and a `barrel` of drill, plating and conductivity or
`resistances_ohms`), with `mesh` and `output` as above. `sipi validate` and `sipi run`
take it. The result lists the voltage across every load and its drop, every layer's
voltages and loss, and every via's current. A one-layer `sipi.ir-drop/2` without vias
gives the numbers of the same plane in `sipi.ir-drop/1`, which keeps its meaning.
The spreading resistance around a via contact is a high estimate (2.24 and 1.31 times an
independent 3D model in two checks; [limits](packages/sipi/plane_stack.md#limits)).

The web panel builds the same document under **Several layers and vias**: see
[the workbench guide](../workbench/POWER.md#dc-voltage-drop).

## What this calculation covers

This model solves for steady DC current in one thin conducting plane. The currents at the loads are spread along their contact edges. Local peak current density depends on mesh resolution; refine the contact mesh before interpreting a peak. The [plane model and its reference cases](packages/sipi/overview.md#power-planes-dc-voltage-drop-ir-drop) document these conditions.

A large current heats the copper and raises its resistance. To include that, give the plane a thermal model: `PowerPlane(..., thermal=PlaneThermal(...))` returns the plane temperature with the drop. See [power plane temperature](packages/sipi/plane_thermal.md) for the model and its limits.

To compare current density and temperature against a reference condition with Black's equation, see the [relative electromigration indicator](packages/sipi/electromigration.md). It ranks regions of the plane; it does not predict a lifetime.

For the impedance a load sees as frequency changes, use the experimental [plane-pair PDN model](packages/sipi/pdn.md). It adds decoupling and a regulator impedance and checks the target at the frequencies you supply.
