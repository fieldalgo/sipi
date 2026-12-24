# Loss & channel module

[한국어](CHANNEL.ko.md)

Tab 2 of the application shell (`#/channel`) shows networks the engine
calculates or reads. Every number comes from the engine; the page draws the
returned arrays.

- **Model line from the current design** builds a `sipi.transmission-line/8`
  document from the active design's cross-section (as the engine resolves it, so
  automatic boxes follow the design's version), with a frequency grid of 2–201
  points or the exact grid of an opened network, a length, a reference impedance
  and one surface metal (conductivity, smooth or Hammerstad roughness, ground
  thickness). It shows R, L, G and C per metre at each frequency and the line's
  S-parameters. The cross-section model is quasi-TEM; check its validity at the
  highest frequency. A trace much wider than its substrate height is outside the
  fast loss path ([wide lines](COST.md#wide-lines)): the engine's refusal is shown
  as written with a guidance line.
- **Layer materials** (under the model line form) lists the layers and local
  regions of the current design, as the engine names them. Each keeps its section
  value (constant εr and tan δ) unless a `sipi.dielectric` material is chosen:
  constant tan δ, wideband (Djordjevic–Sarkar), multi-term Debye or an
  interpolated table, edited in the form; a saved principal-axis (`/2`) or tensor
  (`/3`) model is kept as opened. **Open material…** and **Save material…** read
  and write one material file (`<layer>.sipi-dielectric.json`) in the engine's
  canonical form; an opened number the form shows to 12 digits is saved unchanged.
  **Show values** gives the engine's εr and tan δ at the grid ends. The chosen
  materials become the line document's `materials`; the line's label names them,
  and TDR, eye and comparison use the line as before. A form whose list was never
  opened builds `materials: {}` as before. The engine refuses a table sampled
  outside its frequencies and every other invalid material.
- **Touchstone file** reads an `.sNp` file with the engine's strict parser. The
  port count comes from the file name and the port names are entered in the
  file's own order; naming does not rewire a fixture. Nothing is interpolated or
  renormalised.
- **View**: |S| in dB and phase for chosen entries; with four ports in an
  explicit near +, near −, far +, far − order and equal references, the engine's
  mixed-mode S (`d_near`, `d_far`, `c_near`, `c_far`) and NEXT/FEXT from the
  near + port. **Change reference** renormalises only when asked. Magnitudes
  below −300 dB are drawn at that floor; exported S is not clipped.
- **Export .sNp** writes the engine's Touchstone 2.0 text of the single-ended
  network shown (after a requested reference change). The suggested file name is
  the network's name with the extension of the exported port count, added once:
  `원본.s2p` and `측정.s2p` keep their names, `coupon.S4P` becomes `coupon.s4p`.
  Letters and digits of any script stay; other characters, including path
  separators and control characters, become `_`, and a name without a letter or
  digit becomes `network`. The browser can still change the saved path.
- **Cascade** joins networks in order through explicit port pairs as a
  `sipi.network-assembly/2` document. Frequencies must match exactly and joined
  ports need identical references; the engine refuses anything else. Remaining
  ports get explicit unique names.

- **Group delay** of the chosen entries (single-ended or mixed-mode) is the
  engine's `sipi.group_delay`: τg = −dφ/dω by second-order differences on the
  stored samples, without smoothing or interpolation. Samples where |S| is at or
  below the entered floor (default 0: only exact zeros) are undefined and not
  drawn; the phase must change by less than π between samples.
- **Measured vs model** builds a `sipi.network-comparison/1` document from an
  opened Touchstone file (measured, with a label, optional instrument, date and
  notes, and the SHA-256 of its text) and any network of this module (model line,
  Touchstone file or cascade). Every port is paired explicitly; references must be
  equal or are changed for both on request; per-port delays can be removed like a
  port extension; the frequency grid (model or measured samples), interpolation
  (none, or linear inside the data) and what happens to grid points without data
  (refuse or leave out) are chosen explicitly; nothing is extrapolated. Quantities
  (magnitude dB, phase, complex |ΔS|, group delay with its own floor) can carry a
  limit on |model − measured|; named bands get maximum and RMS summaries. The
  result shows a table, band summaries, measured/model and difference plots and
  the engine's raw passivity and reciprocity diagnostics (no tolerance applied).
  **Compare** runs the document as `sipi run` does: **Export result** writes the
  `sipi.execution-receipt/1` receipt, and **Save comparison** writes the
  document. The receipt's request part is byte-identical to the one `sipi run` builds for the same
  file. On the same platform the results are byte-identical too; between this browser
  (WebAssembly) and a native `sipi run` the numbers agree to about 1e-11 relative (last-digit
  differences of the numerical libraries, largest measured 1.4e-11), so the files differ in
  those digits. **Open comparison or result…** reopens either; a receipt is checked
  against its own input, not run again, and an edited one is reported. A result
  goes out of date when any input changes, including an input changed while the
  comparison runs: its result arrives already out of date.

The comparison does not fit, de-embed fixtures, estimate measurement uncertainty
or judge passivity; see the engine's comparison document. A comparison of more
than 256 KiB (a large measured file) records an 8 MiB input limit; run it with
`sipi run FILE --max-input-bytes 8388608 --output result.json`. The
[TDR and TDT](TDR.md) panel below the comparison runs `sipi.tdr/1` on these networks. Not included:
saving channel networks in projects.

Adapter actions: `network-view` (display arrays), `network-group-delay`
(engine group delay of chosen entries), `comparison-document` (canonical
document text), `comparison-run` (the `sipi run` receipt), `comparison-open`
(document or receipt), and for materials `material-names` (the design's layer
materials), `material-document` (canonical document and text, optional sampled
values) and `material-open` (a saved material file, checked strictly). Check with `node --test workbench/tests/channel.test.mjs
workbench/tests/network-comparison.test.mjs workbench/tests/materials.test.mjs`,
`node workbench/tests/channel-browser.mjs STAGED_DIR`,
`node workbench/tests/network-comparison-browser.mjs STAGED_DIR` (about 1 min) and
`python -m pytest -q workbench/tests/test_network_view.py
workbench/tests/test_network_comparison_adapter.py workbench/tests/test_material_adapter.py` (no field solve, about 4 s).
