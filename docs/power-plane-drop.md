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

## What this calculation covers

This model solves for steady DC current in one thin conducting plane. The currents at the loads are spread along their contact edges. Local peak current density depends on mesh resolution; refine the contact mesh before interpreting a peak. The [plane model and its reference cases](packages/sipi/overview.md#power-planes-dc-voltage-drop-ir-drop) document these conditions.

A large current heats the copper and raises its resistance. To include that, give the plane a thermal model: `PowerPlane(..., thermal=PlaneThermal(...))` returns the plane temperature with the drop. See [power plane temperature](packages/sipi/plane_thermal.md) for the model and its limits.

To compare current density and temperature against a reference condition with Black's equation, see the [relative electromigration indicator](packages/sipi/electromigration.md). It ranks regions of the plane; it does not predict a lifetime.

For the impedance a load sees as frequency changes, use the experimental [plane-pair PDN model](packages/sipi/pdn.md). It adds decoupling and a regulator impedance and checks the target at the frequencies you supply.
