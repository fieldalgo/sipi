# Power delivery (module 4)

[한국어](POWER.ko.md)

Module 4 (`#/power`) gives the impedance a load sees on one power/ground plane
pair with decoupling capacitors and a regulator connected, and judges it against
a target impedance. It builds a saved `sipi.pdn/1` document and runs it in the
engine ([engine documentation](../docs/packages/sipi/pdn.md), [plane-pair
model](../docs/packages/sipi/plane_pair.md)). The engine module is
**experimental**: its names, defaults and schema may change. Every number comes
from the engine.

When a load exceeds its target, the layout shows the target in mΩ and the first and last violating frequency samples for each band. Select a band to focus the impedance graph, highlight the interval and emphasize that load. A single violating sample appears as one frequency.

## Inputs

| Group | Fields |
|---|---|
| Plane pair | outline and holes in millimetres (`x, y` lines, `circle x y r [segments]`, `rect x0 y0 x1 y1`, `polygon x1 y1 …`), separation (µm), dielectric (wideband, causal; or a constant tan δ), copper conductivity (empty: lossless planes), thickness and model (`finite` thickness or `skin` depth) |
| Ports | name, role (`load`, `decap`, `vrm`, `open`), a square or circular patch (centre and size in mm); a capacitor's C, ESR, ESL and mounting inductance; a regulator's R and L |
| Target | from the supply ripple (V × ripple / current step) or an impedance, over a band or the whole sweep; or none |
| Frequencies and method | logarithmic grid; `modal` (default), `cavity` (rectangle with rectangular ports, no mesh) or `direct` (one factorization per frequency, a check of `modal`); refinement limit and peak tolerance; resonance seeds; dip refinement |
| Mesh, output and budgets | port edge, largest edge, grade, mode ratio, cells per wavelength, cavity lobes; whether the result holds the plane network and the violation details; the engine budgets (nodes ≤ 50,000, modes ≤ 400, ports ≤ 100, frequencies ≤ 5,000); the reference of the plane network |

A **new** document has `refinement.seed_resonances: true`, `refinement.minima:
true` and `output: {plane_network: false, violation_details: true}`: seeds keep a
peak that no sample hints at from being missed, minima split violation bands at
dips, and without the plane network the result stays small. An **opened**
document keeps its own values, including absent optional fields, and every
number it holds: where the form still shows a saved value (12 significant
digits), the saved number itself is written back, so saving an unedited
document gives the same bytes and the same request identity. Shapes the form
cannot edit (a port patch that is neither a centred square nor a circle), a
dielectric other than constant or wideband, and a frequency list that is not a
logarithmic grid are kept as they are. **Open material…** and **Save material…**
under the plane outline read and write the plane-pair dielectric as one
`sipi.dielectric/1` file (`plane-pair.sipi-dielectric.json`, the engine's
canonical text; see [layer materials](CHANNEL.md)): a constant or wideband file
fills the fields and is saved again with its own numbers, other kinds (Debye,
table) are kept as opened, and `/2` or `/3` files are refused because a plane
pair takes one scalar material.

## Results

- **|Z(f)|** of every load on log–log axes, with the target drawn over its band.
- **Checks**: per load the largest |Z|, its frequency, the margin and whether
  the target is met at every sample.
- **Bands above the target**: from, to and, with violation details, the sample
  count, the widest relative gap, the smallest |Z| and the engine's `dips`
  label (`refined` or `unsearched`) as written.
- **Engine notes and diagnostics**: the target notes and the warnings in the
  engine's own words, each followed by a guidance line in the interface
  language (passivity, Kramers–Kronig mismatch of the dielectric, skin depth
  above the copper thickness, port patch size against the wavelength, samples
  only); the passivity, Kramers–Kronig, skin-depth and per-port values as the
  engine reports them.

The judgement covers the samples (given, band ends and added), not a continuous
band; the result says `coverage: "frequency-samples-only"`.

## Bare plane network

With **Plane network in the result** checked (under Mesh, output and budgets), a
result also shows the plane pair alone, between its ports, with no capacitor,
regulator or load connected: **Bare plane network** draws |Z(f)| of each port on
the bare planes, and **Download Touchstone** writes `sipi-plane-pair.sNp` (N the
port count), the Touchstone 2.0 S at the reference impedance. For the bare planes
only, set every port to `open` and the target to None. The engine writes the
file (`LineNetwork.touchstone`), as `PlanePair.impedance(...).touchstone(reference)`
does in Python for the same planes, and the adapter adds it beside the receipt,
which stays the `sipi run` receipt. A reopened receipt gives the same file; an
out-of-date result cannot be saved.

## Files

**Save PDN analysis** writes `sipi-pdn.json`; the message names the `sipi run`
options the file needs (`--max-evaluations` for the `direct` method, which
counts one evaluation per frequency, given, band ends and added; the adapter
records that count in the receipt controls). **Export result** writes the
`sipi.execution-receipt/1` receipt. **Open PDN analysis or result…** opens
either; a receipt is checked against its own input and not run again. The
receipt's request is byte-identical to the one `sipi run` builds for the same
file; on the same platform the result is too, while the browser (WebAssembly)
and a native run agree in the numbers to about 1e-11 rather than byte for
byte. An edited input marks the result out of date and stops its export.

## Cost on phones

The engine's own limits are shown and kept: a run is refused before meshing
when ports² × the most frequencies it may hold exceeds 12,500,000, or 500,000
with the plane network in the result. On phones, small touch screens and
browsers reporting at most 4 GB, a heavy run is not started and is saved for a
computer as `sipi-pdn.json`. Heavy means any of:

- more than 1.2 wavelengths across the outline at the highest frequency
  (not for `cavity`, which has no mesh);
- the `direct` method with more than 100 factorizations;
- 30 ports or more;
- an explicit largest edge under half the default (outline extent / 30);
- a run the engine would refuse for its size.

The 1.2-wavelength line lies between two measured Pyodide runs (engine
documentation): the 5-port example (100 × 80 mm to 1 GHz, εr 4.2, 0.68
wavelengths, 5,822 nodes, 14 modes) took 1.3–1.8 s; the same pair to 3 GHz (2.05
wavelengths, 31,246 nodes, 103 modes, 400 frequencies) took 5.0 s to mesh and
15.9 s for modes and sweep with a 0.58 GB WebAssembly heap. Mesh and mode count
grow with the square of the electrical size. The rule is a guide, not a
measurement of your device.

## Checks

| Command | Needs | Covers |
|---|---|---|
| `node --test workbench/tests/power.test.mjs` | Node | the new document and its switches, exact reopening (absent fields, numbers from other programs, kept shapes), shape text, size limits, cost class and the phone hand-off, result reading, Korean |
| `python -m pytest -q workbench/tests/test_pdn_adapter.py` | SIPI importable (the run uses the `cavity` method, no mesh) | canonical documents, controls for `direct`, refused requests, the receipt equal to `sipi run` byte for byte on the same platform, reopening and edit detection; the bare planes' Touchstone text equal to the engine's own and their Z within 1e-9 relative, the same from a reopened receipt |
| `node workbench/tests/power-browser.mjs STAGED_DIR` | staged workspace, Chrome | the form, calculate, tables and engine notes, export and reopen, an edited receipt, out-of-date marking, Korean, the 390 px hand-off |
| `node workbench/tests/plane-pair-browser.mjs STAGED_DIR` | staged workspace, Chrome, SIPI importable | the bare plane network: every port open and no target, calculate in the browser engine, the Touchstone file against the native adapter of the same saved document (1e-9 relative or 1e-12 absolute) and the receipt against `sipi run`, the same file from a reopened receipt, out-of-date marking, Korean |

## DC voltage drop

Below the PDN panel, **DC voltage drop (IR drop)** (`#/power/irdrop` opens it)
gives the steady DC voltage on one copper plane fed by regulators and loaded by
devices. It builds a saved `sipi.ir-drop/1` document and runs it in the engine
([guide](../docs/power-plane-drop.md#save-the-analysis-and-run-it-again), [plane
model](../docs/packages/sipi/overview.md#power-planes-dc-voltage-drop-ir-drop)).
Every number comes from the engine.

| Group | Fields |
|---|---|
| Plane | outline and cutouts in millimetres (the shape text of the PDN panel), copper thickness (µm) and conductivity (S/m) |
| Terminals | name, role (`source` at a voltage, `sink` drawing a current), contact in millimetres: a pad (`circle x y r [segments]`, `rect x0 y0 x1 y1`, `polygon x1 y1 …`), `edge x0 y0 x1 y1` (a straight piece of the outline) or `outline`, and the voltage (V) or current (A) |
| Mesh and output | terminal edge and largest edge (mm; empty takes the engine defaults), grade, smallest angle; whether the result holds the drop map |

A new document is the plane of the guide (60 × 40 mm, 35 µm copper, a slot, a
1 V regulator, 10 A and 3 A loads) with the drop map. An opened document keeps
every number it holds, as in the PDN panel, so saving it unedited gives the
same bytes. The result shows the largest drop, the copper loss, the largest
current density and the mesh size; the drop map (the drop from the highest
voltage on the plane, in mV); and per terminal the mean, lowest and highest
contact voltage, its current, and a sink's drop and resistance (none with
several sources).

**Save voltage drop analysis** writes `sipi-ir-drop.json` (`sipi run FILE
--output result.json` runs it); **Export result** writes the receipt; **Open
voltage drop analysis or result…** opens either, a receipt checked against its
own input and not run again. An edited input marks the result out of date and
stops its export. The calculation is light (the guide's plane: about 3,300 mesh
nodes, under a second natively) and is not handed to a computer on phones; the
mesher's 300,000-point limit applies.

| Command | Needs | Covers |
|---|---|---|
| `node --test workbench/tests/irdrop.test.mjs` | Node | the new document in SI units, contact text, exact reopening, map colours, Korean |
| `python -m pytest -q workbench/tests/test_irdrop_adapter.py` | SIPI importable | canonical documents, refused requests, the receipt equal to `sipi run` byte for byte on the same platform, reopening and edit detection, the reopened document run again gives the same receipt |
| `node workbench/tests/irdrop-browser.mjs STAGED_DIR` | staged workspace, Chrome, the CLI | the form, the browser's file equal to `sipi validate` output, calculate, table and map, the exported receipt against `sipi run` of the saved file (`compare_receipts.py`: request byte for byte, numbers within 1e-9 relative or 1e-12 absolute), reopen and run again, an edited receipt, out-of-date marking, Korean |

**Several layers and vias** (under the terminals) turns the plane into a stack of
copper layers joined by vias ([multilayer model](../docs/packages/sipi/plane_stack.md)).
The plane above is the first layer, with a name and a height. **Other layers** have a
name, height (mm), thickness (µm), conductivity and, when they differ from the first
layer's, an outline and cutouts (`;` between shapes). **Vias** have a name, a contact
(a pad or `edge`), the layers they join in order, and a drill (mm) and plating (µm),
or given segment resistances (mΩ). A terminal names its layer, and a sink can name a
return layer: its current then returns on that layer (a ground plane), through its
**Return contact** or, when that is empty, the same contact. With other layers, vias or
a return the panel saves `sipi.ir-drop/2`; otherwise it saves `sipi.ir-drop/1` exactly
as before, and either version opens. A `sipi.ir-drop/2` file that the form would write
back differently (a layer name with a comma, for example) is refused with a message
instead of being changed; run it with `sipi run` or in Saved analysis. The
result then lists every load (current, supply, return, voltage across it and drop),
every layer (lowest and highest voltage, copper loss) and every via segment (current,
resistance), and draws the map of the layer chosen under **Map of layer**.

Each layer is solved once per via contact plus twice, so many vias take time: on the
multilayer guide's board with the default mesh, 25 vias took 26 s and 100 vias 225 s in
the browser (2026-12-31, Linux), inside the five-minute limit there but close to it; a
slower computer can reach it. The spreading resistance around a via contact is a high
estimate, 2.24 and 1.31 times an independent 3D model in two checks
([limits](../docs/packages/sipi/plane_stack.md#limits)).

| Command | Needs | Covers |
|---|---|---|
| `node --test workbench/tests/irdrop.test.mjs` | Node | also: other layers, vias and a return give `sipi.ir-drop/2`, written back exactly |
| `python -m pytest -q workbench/tests/test_irdrop_adapter.py` | SIPI importable | also: a stack document through the same actions, its receipt equal to `sipi run` byte for byte, `sipi.ir-drop/1` still opening as before |
| `node workbench/tests/irdrop-stack-browser.mjs STAGED_DIR` | staged workspace, Chrome, the CLI | Add layer and Add via save `sipi.ir-drop/2`; the multilayer guide's stack opened, calculated, its tables and per-layer map; the exported receipt against `sipi run` (`compare_receipts.py`: request byte for byte, numbers within 1e-9 relative or 1e-12 absolute; the same via segments); Korean |

On 2026-12-31 (Linux, Pyodide 0.29.5, engine `51fa5e89`) the multilayer guide's stack
(three layers, four vias, a ground return) in the browser and a native `sipi run`
agreed in 352,311 numbers with the largest relative difference 4.2e-12.

On 2026-12-24 (Linux, Pyodide 0.29.5, engine `38b01574`) the guide's plane in
the browser and a native `sipi run` agreed in 34,614 numbers with the largest
relative difference 4.4e-12; the mesh was the same.
On macOS the native mesh differs and the check fails, a known difference (macOS native mesh,
Qhull near-tie of a circle pad's vertices, first divergence at Delaunay call 0, run 51570484317;
[browser drivers](BROWSER_DRIVERS.md#known-platform-mesh-difference-macos-native));
the criterion is recorded as not met there.

## Decoupling capacitor selection

Below the voltage drop, **Decoupling capacitor selection** (`#/power/decap` opens
it) picks decoupling capacitors from a small parts list so that the impedance a
load sees stays at or below a target at every frequency sample. It builds a saved
`sipi.decap-selection/1` document and runs it in the engine, which tries every
combination ([model and ranking](../docs/packages/sipi/decap_selection.md)). The model
is one lumped node: placement, via inductance and plane spreading inductance are not
in it. Every number comes from the engine.

| Group | Fields |
|---|---|
| Band and target | start and stop (Hz) and the number of log-spaced points; the target as one value (mΩ) or a table of `frequency_Hz, impedance_mΩ` lines, interpolated in log f and log Z |
| Regulator and planes | regulator resistance (mΩ) and inductance (nH), both empty for no regulator; plane capacitance (nF) |
| Candidate parts | name, C (µF), ESR (mΩ), ESL (nH), mounting L (nH), the most of that part, and the cost of one (empty for every part: no cost); the most parts in a combination |
| Capacitors already on the board | the same values with a count, always placed |

A new document is the example of the guide (a 1.0 V rail with 3 % ripple and a
1.2 A step, 25 mΩ from 10 kHz to 20 MHz, a 1 mΩ + 20 nH regulator, 5 nF of plane
capacitance and four parts). Units are converted by moving the decimal point, so
0.1 µF is saved as 1e-7 exactly as written, and an opened document keeps every
number it holds, so saving it unedited gives the same bytes. The result shows
whether the target is met, the parts, cost, margin (largest |Z| / target) and where
it occurs, the number of combinations tried, the count of each part, and |Z| of the
chosen parts against the target. When no combination meets the target, the same
lines show the closest combination.

**Save decap selection** writes `sipi-decap-selection.json` (`sipi run FILE
--output result.json` runs it); **Export result** writes the receipt; **Open decap
selection or result…** opens either, a receipt checked against its own input and
not run again. An edited input marks the result out of date and stops its export.
The calculation is light (the example: 1,385 combinations at 121 frequencies, well
under a second) and is not handed to a computer on phones. The engine refuses a
search above 16 parts or 1,000,000 combinations before calculating.

| Command | Needs | Covers |
|---|---|---|
| `node --test workbench/tests/decap.test.mjs` | Node | the new document in SI units, the target table, exact unit conversion and reopening, the summary, Korean |
| `python -m pytest -q workbench/tests/test_decap_selection_adapter.py` | SIPI importable | canonical documents, refused requests, the receipt equal to `sipi run` byte for byte on the same platform, reopening and edit detection, Saved analysis on the same document |
| `node workbench/tests/decap-browser.mjs STAGED_DIR` | staged workspace, Chrome, the CLI | the form, the browser's file equal to `sipi validate` output, select, the parts, summary and plot, the exported receipt against `sipi run` of the saved file (`compare_receipts.py`: request byte for byte, numbers within 1e-9 relative or 1e-12 absolute; the status and counts exactly the same), reopen and run again, an edited receipt, a target no combination meets, out-of-date marking, Korean |

On 2026-12-27 (Linux, Pyodide 0.29.5, engine `51fa5e89`) the example in the
browser and a native `sipi run` agreed in 404 numbers with the largest relative
difference 4.5e-16, and chose the same parts. The Browser drivers run 52046772656
on main `af5f140c` passed the same check on all three systems, with 404 numbers each
and the same parts: Linux 4.5e-16, macOS 3.8e-16 and Windows 2.6e-16 largest relative
difference. The model uses no mesh, so the macOS mesh difference above does not apply.
