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
| `python -m pytest -q workbench/tests/test_pdn_adapter.py` | SIPI importable (the run uses the `cavity` method, no mesh) | canonical documents, controls for `direct`, refused requests, the receipt equal to `sipi run` byte for byte on the same platform, reopening and edit detection |
| `node workbench/tests/power-browser.mjs STAGED_DIR` | staged workspace, Chrome | the form, calculate, tables and engine notes, export and reopen, an edited receipt, out-of-date marking, Korean, the 390 px hand-off |
