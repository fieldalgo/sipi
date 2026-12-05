# 1. What is the characteristic impedance of this trace?

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md)

<span id="install-and-compute-a-first-microstrip"></span>
<span id="1-install-and-compute-a-first-microstrip"></span>

[Tutorials](README.md) · Next: [2. Differential pair](02-differential-pair.md)

Calculate the impedance of a single PCB trace, then change just its width. By the
end you will have a result you can explain and an input you can run again. Choose
the workbench or Python route below; both describe the same lossless cross-section.

To run the same cross-section without installing SIPI, follow [the browser exercise](../../../getting-started.md).

## Install

Complete [the first-run installation](../../../local-install.md#install-the-development-build)
first. It creates an isolated Python environment, checks out both repositories,
installs the matching engine commit from `dependencies.json`, and builds SIPI's
local workbench. Keep that environment active. This tutorial uses the installed
package; running a script does not require being inside the source repository.

## A first microstrip

The trace is 0.35 mm wide, with 35 µm copper, on 0.20 mm of dielectric above a
ground plane. The example relative permittivity, 4.3, is illustrative FR-4-like
data; use your supplier's appropriate material data for a real board.

![Labeled microstrip cross-section and calculated impedance when the width changes from 0.35 to 0.50 mm.](../../../figures/first-microstrip-en.svg)

The figure shows a cross-section perpendicular to the trace. It is a schematic;
the calculation box extends farther above and to the sides. There is no line
length or frequency in this first, quasi-static calculation.

| Input | Workbench value | Python value | Meaning |
| --- | --- | --- | --- |
| Width `w` | `0.35` mm | `0.35e-3` m | Signal trace width |
| Substrate height `h` | `0.20` mm | `0.20e-3` m | Dielectric thickness from ground to trace bottom |
| Thickness `t` | `0.035` mm | `35e-6` m | Copper thickness, 35 µm |
| Relative permittivity `eps_r` | `4.3` | `4.3` | Dimensionless dielectric constant |

**Python lengths are in metres; workbench length fields are in millimetres.**
In particular, 35 µm is `0.035` mm in the workbench, not `35`.

### Workbench route

1. Run `python -m sipi gui --no-browser --port 0`. Follow the
   [local workbench launch steps](../local_ui.md#open-the-module-workbench) to open
   `/sipi.html` with the printed session token. The initial module is **Impedance & stackup**.
2. Click **Add any cross-section**, then choose **microstrip** in **Cross-section**.
   Enter the four values in the table. Leave **Tan δ** at `0` and the optional
   fields, including **Box width**, **Air height**, and **Top width**, at **Automatic**.
3. Click **Check geometry** and look for **Geometry checked by the engine; no field
   solve** above the form. In this local build, the catalog preview can remain hidden
   after a successful check. Compare your dimensions with the labeled diagram above;
   the success status confirms geometry validation, not an impedance calculation.
4. Click **Calculate impedance**. The characteristic impedance should be about
   **50.66 Ω**. Expand **Calculation details & resolved mesh** to inspect the result.
5. Click **Save design** and keep the downloaded JSON as `microstrip-035.json`.
   This saves editable inputs and the resolved mesh. **Export calculation record**
   separately saves the result of this calculation.
6. Change only **Width** to `0.50` mm. The old result becomes **Out of date**;
   calculate again to obtain about **41.11 Ω**. Save it under a different name if needed.
7. Use **Open design** to reopen `microstrip-035.json`. Confirm that Width is back
   to `0.35` mm, then calculate again. Reopening inputs alone does not restore a result.

The catalog uses `sipi.template-section/2` for a new design. Its inputs and units
are the same ones used by the Python template below. For more on saved inputs and
result records, continue to [tutorial 5](05-saved-inputs-and-receipts.md).

### Python route

Save this complete block as `first_microstrip.py` in your working folder, then run
`python first_microstrip.py` in the active environment. Do not name your script
`sipi.py`, which would hide the installed package.

```python
from sipi import microstrip

section = microstrip(width=0.35e-3, substrate_height=0.20e-3, eps_r=4.3,
                     thickness=35e-6)
line = section.analyze()
print(f"Z0 = {line.z0:.2f} ohm, eps_eff = {line.eps_eff:.3f}, "
      f"delay = {line.delay * 1e9:.3f} ns/m")
print(f"C = {line.C[0, 0] * 1e12:.2f} pF/m; "
      f"L = {line.L[0, 0] * 1e9:.2f} nH/m")
assert 49 < line.z0 < 52

wider_section = microstrip(width=0.50e-3, substrate_height=0.20e-3, eps_r=4.3,
                           thickness=35e-6)
wider = wider_section.analyze()
print(f"Wider trace: Z0 = {wider.z0:.2f} ohm, "
      f"eps_eff = {wider.eps_eff:.3f}, delay = {wider.delay * 1e9:.3f} ns/m")
print(f"Change in Z0 = {wider.z0 - line.z0:.2f} ohm")
assert wider.z0 < line.z0
```

Expected output, rounded from an executed run:

```text
Z0 = 50.66 ohm, eps_eff = 3.125, delay = 5.897 ns/m
C = 116.39 pF/m; L = 298.75 nH/m
Wider trace: Z0 = 41.11 ohm, eps_eff = 3.250, delay = 6.013 ns/m
Change in Z0 = -9.55 ohm
```

The reference run used the SIPI 0.1.0 development build and the OpenPhysics engine commit
`0514fce834e87db5a5b63162217f66e8e9061626`, with the default v2 box and mesh.
Small last-digit differences may occur across environments. These rounded
checkpoints verify the exercise; they are not manufacturing tolerances.

### Read the result

| Output | Interpretation |
| --- | --- |
| `z0`, Ω | Characteristic impedance of this single-conductor line model. Increasing only its width lowered it by about 9.55 Ω. |
| `eps_eff`, no unit | Effective relative permittivity. Here it lies between air (1) and the substrate (4.3), because the field occupies both. |
| `delay`, s/m | Propagation delay per metre; multiply by line length in metres for this model's flight time. The script displays ns/m. |
| `C`, F/m; `L`, H/m | Per-metre matrices, each 1 × 1 for this single signal trace. The script displays pF/m and nH/m. |

Widening the conductor increases its capacitance to ground and lowers its
characteristic impedance. This result does not give insertion loss, connector
reflections, an eye diagram, or a board's compliance. Those require additional
models, frequency or time inputs, and stated source/load conditions.

## What the template built

The section is an ordinary `CrossSection`: layers stacked above a bottom ground,
a trace with a position, and a finite box around them. To inspect it, append this
to `first_microstrip.py` and run the file again:

```python
print([(layer.name, layer.thickness, layer.eps_r) for layer in section.layers])
print("box", section.width, "m wide,", section.height, "m high;",
      "walls:", section.bottom, section.top, section.sides)
print("mesh:", section.mesh_settings())
```

`analyze()` meshes the section and solves the electrostatic field with its
dielectrics and in vacuum. The bottom is a ground boundary; the top and side
walls are open (insulating). This template's v2 default is a box 80 substrate
heights wide with at least 40 substrate heights of air above the trace; the
reported box for this exercise is 16 mm wide and 8.34 mm high. Check the actual
resolved dimensions rather than assuming the schematic is the domain.

A finite box and a finite mesh affect the answer. Before accepting an impedance
for a design, follow [tutorial 6](06-reading-accuracy.md) to vary them and compare
results. The first successful solve alone does not demonstrate convergence.

## Your own stackup

Change one input at a time and record what stays fixed. For a first continuation,
restore the 0.35 mm width, change substrate height, and predict the direction of
impedance change before calculating. Use material data that matches your board.

For geometries outside this template, the [overview](../overview.md) shows how to
construct `CrossSection`, `Layer`, and `Trace`; the [template reference](../design.md)
lists built-in choices. Continue to [a differential pair](02-differential-pair.md)
when the model has two coupled signal traces.
