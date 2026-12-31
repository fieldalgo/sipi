# DC voltage drop on several layers joined by vias (experimental)

[한국어](../../locales/ko/pages/packages/sipi/plane_stack.md) · [DC voltage drop guide](../../power-plane-drop.md) · [Power planes](overview.md#power-planes-dc-voltage-drop-ir-drop)

`sipi.plane_stack` extends the single copper plane of
[`PowerPlane`](overview.md#power-planes-dc-voltage-drop-ir-drop) to several copper
layers joined by vias. Every layer has its own outline, cutouts, thickness,
conductivity and height. Sources and loads can sit on any layer, and a load can
return its current through a ground layer. The result gives the voltage across
every load, each layer's voltages and loss, and the current in every via. It is
**experimental**: not exported from `sipi`, and its names may change.

```python
from sipi.plane import circle, rectangle_outline
from sipi.plane_stack import Layer, Load, PlaneStack, StackSource, Via

board = rectangle_outline(0, 0, 0.06, 0.04)            # 60 x 40 mm
pad = lambda x, y, r: circle((x, y), r, 32)
layers = [Layer("top", board, 35e-6, z=0.0, holes=(rectangle_outline(0.025, 0.01, 0.032, 0.032),)),
          Layer("inner", board, 35e-6, z=0.2e-3),
          Layer("gnd", board, 35e-6, z=0.4e-3)]
sources = [StackSource("vrm", "top", pad(0.006, 0.006, 0.002), 1.0),
           StackSource("vrm_gnd", "gnd", pad(0.006, 0.012, 0.002), 0.0)]
loads = [Load("cpu", 10.0, ("inner", pad(0.048, 0.026, 0.003)), ("gnd", pad(0.048, 0.026, 0.003))),
         Load("mem", 3.0, ("top", pad(0.05, 0.008, 0.0015)))]
vias = [Via(f"v{k}", pad(x, y, 1.5e-4), ("top", "inner"), drill=0.3e-3, plating=25e-6)
        for k, (x, y) in enumerate([(0.040, 0.020), (0.044, 0.020), (0.040, 0.032), (0.044, 0.032)])]
result = PlaneStack(layers, sources, loads, vias).solve()
for name, load in result.loads.items():
    print(f"{name}: {load['voltage'] * 1e3:.2f} mV across the load")
for s in result.segments:
    print(f"{s['via']}: {s['current']:.3f} A, {s['resistance'] * 1e3:.3f} mΩ")
print(f"copper and barrel loss {result.power_loss:.4f} W")
```

It prints:

```text
cpu: 978.14 mV across the load
mem: 988.17 mV across the load
v0: 2.406 A, 0.160 mΩ
v1: 2.552 A, 0.160 mΩ
v2: 2.522 A, 0.160 mΩ
v3: 2.520 A, 0.160 mΩ
copper and barrel loss 0.2541 W
```

The 1 V regulator feeds the top layer; four vias carry the cpu's 10 A to the inner
layer, and the cpu returns its current through the ground layer to the regulator's
ground pad. The cpu sees 978 mV: the supply drop on the top and inner layers, the
vias and the return drop on the ground layer together.

## Model

- **Layers.** Each layer is the thin sheet of `PowerPlane`, div(σ t grad V) = 0 in
  the plane of the copper, meshed and solved in the same way. `z` is the height of the
  middle of the copper (m); it only sets the barrel lengths.
- **Vias.** A via joins two or more layers in the order given, with the same contact
  `shape` on each: a hole (`circle` of the barrel radius or a polygon) or a straight
  piece of the outline (`edge`). As for a load, the current enters or leaves the
  copper spread uniformly over the contact edge, and the contact voltage is the
  mean along that edge. A point contact is not offered: its voltage grows like
  log(1 / radius) and changes with the mesh.
- **Barrel resistance.** Each neighbouring pair of layers is one segment of
  resistance |Δz| / (σ π (r_o² − r_i²)), with r_o = drill / 2 and r_i = r_o − plating
  (`barrel_resistance`; plating ≥ r_o is a filled via). Alternatively give
  `resistances`, one value per segment. Vias in parallel are separate vias.
- **Sources and loads.** A `StackSource` holds a contact on one layer at a voltage.
  A `Load` draws its current from a supply contact and, with `ret`, returns it to a
  contact on another layer. Its voltage is the supply mean minus the return mean.
- **Nets.** Layers joined by vias form a net, and every net needs a source. A layer
  without a source of its own (an inner plane fed only through vias) floats on the
  via currents.
- **Solution.** The problem is linear. Each layer is solved by the unchanged 2D
  solver: once with its sources and loads, and once per via contact with a unit
  current. The via currents then follow from a small system: the barrel law per
  segment, and zero net current on every floating layer. A last solve per layer with
  those currents gives every reported number. One layer without vias is exactly the
  `PowerPlane.solve` of that plane.

## Result

`PlaneStack.solve(**mesh_options)` takes the `PowerPlane.mesh` options, applied to
every layer, and returns a `PlaneStackResult`:

| Field | Content |
|---|---|
| `layers` | per layer: `mesh`, `potential` (V), `current_density` (A/m²), `power_loss` (W), `min_v`, `max_v`, and `contacts`: per source, load and via contact its `mean`, `min`, `max` voltage and `current` into that layer (A) |
| `segments` | per barrel segment: `via`, `upper`, `lower`, `resistance` (Ω), `current` (A, from upper to lower), `voltage` (V) and `power` (W) |
| `loads` | per load: `supply_v`, `return_v` (`None` without a return), `voltage` and `current` |
| `power_loss` | copper loss of every layer plus every barrel (W) |

## Saved document `sipi.ir-drop/2`

`sipi.ir_drop_document.IRDropStackDocument` saves a stack as `sipi.ir-drop/2`. Its fields
are described in the [DC voltage drop guide](../../power-plane-drop.md#several-layers-joined-by-vias).
`sipi run` gives every load's `supply_v`, `return_v`, `voltage_v` and `drop_v` (the
source voltage difference of the supply and return nets minus `voltage_v`, null when a net
has several sources), every layer's voltages, loss, contacts and largest current density,
and every via segment. `output.field` adds each layer's map. A one-layer document without
vias gives the numbers of the same plane in `sipi.ir-drop/1`
(`tests/sipi/test_ir_drop_stack_document.py`). The web app's **DC voltage drop** panel
builds and runs it ([power delivery](../../../workbench/POWER.md#dc-voltage-drop)).

## Validation (`tests/sipi/test_plane_stack.py`)

- **One layer.** The same plane as a one-layer stack gives `PowerPlane.solve` bit for
  bit: potentials, current densities, loss and every terminal value.
- **Two strips through one via.** The drop matches the series resistance
  L1/(σ1 w t1) + R_via + L2/(σ2 w t2) to 10⁻⁹. This holds for the barrel formula and
  for a given resistance, and for a via through three layers.
- **Parallel vias.** One, two and four vias between nearly ideal planes match
  1/Σ(1/R_k) to 10⁻⁶.
- **Conservation.** On every layer the source, load and via currents sum to zero to
  10⁻⁹, and every segment carries V = R i.
- **Symmetric vias.** Two symmetric vias share the current only to about 1e-5,
  and the difference depends on the mesh: the meshes are not mirror images.

The pre-registered study, with mesh convergence and an independent 3D conduction
comparison, is kept with the research records.

## Limits

- DC only. Each layer is a 2D sheet: there is no current spreading through the
  copper thickness or along the barrel wall.
- No temperature: neither the plane temperature model nor via heating is included.
- A contact takes the uniform current of a load, not a pad's actual distribution.
- The 2D model over-estimates the spreading resistance around a via contact. In the
  pre-registered 3D comparisons the spreading beyond the strips and the barrel was 2.24
  times the 3D value (V6) and 1.31 times (V8), because the contact hole removes copper and
  the contact current is spread uniformly around it, and the sheet has no thickness. The
  via barrel resistance and the plane resistance between vias are modelled, so treat a
  via's spreading term as a high estimate, and its share of the current as approximate
  when vias are close to each other or to a load. A real barrel is closer to an
  equipotential than the uniform contact current, which matters when plane current flows
  past a via; the contact hole also removes copper on every layer the via joins.
- A via that passes a layer without joining it needs its clearance (antipad) as a
  cutout of that layer.
- Each extra layer solve per via contact adds time: a layer with n via contacts is
  solved n + 2 times. A stack holds at most 32 layers, 200 via contacts per layer and
  400 segments. Measured on the example above with the vias on a 1 mm grid and the
  default mesh (2026-12-31, Linux, one thread): 25 vias 17 s, 50 vias 51 s, 100 vias
  158 s natively; in the web app's browser engine 25 vias 26 s and 100 vias 225 s, inside
  the workbench's five-minute limit on that computer but close to it.
