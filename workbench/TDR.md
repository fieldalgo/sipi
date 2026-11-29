# TDR and TDT in the loss & channel module

[한국어](TDR.ko.md)

The **TDR and TDT** panel of tab 2 (`#/channel`) runs a saved `sipi.tdr/1`
analysis on any network of the tab: a model line or cascade (passed as the
engine's own 17-digit Touchstone text, without solving again) or an opened
Touchstone file. The engine forms the step response of one S entry; the page
builds the document, draws the returned arrays and shows the engine's notes.

- **Measurement**: TDR (reflection ρ(t) at a port, with
  Z(t) = Zref·(1 + ρ)/(1 − ρ)) or TDT (transmitted step from an input to an
  output port); single-ended, or mixed-mode for a four-port near +, near −,
  far +, far − network (ports `d_near`, `d_far`, `c_near`, `c_far`; a
  differential profile reads Zdiff with reference 2·Zref).
- **Edge and time grid**: Gaussian 20–80 % rise, time step, window, time before
  the edge, low-frequency data (below) and band taper.
- **Low-frequency data** (engine field `dc`): **Automatic** (new forms) applies the
  engine's rules when you calculate or save, without any field solve: `given` when
  the data start at 0 Hz; `model` when every nested model has a 0 Hz response
  (`sipi.model_dc.with_dc_sample` accepts it: RLGC, lumped networks, volume lines,
  perfect-conductor lines and their assemblies), so the engine evaluates the model
  at 0 Hz; otherwise `extrapolate`. The line beside the choice says what was
  chosen and why; when `model` is refused, the engine's reason follows in its own
  words with a guidance line. Any value can be chosen instead, and an opened
  document keeps its own. Lines and cascades from module 2 arrive as Touchstone
  text, which holds no model, so Automatic gives `given` or `extrapolate` for them.
  The engine's DC notes (extrapolated value, unreliable or clipped extrapolation,
  extrapolated band, surface-impedance copper without DC) keep their words and get
  a guidance line in the interface language.
- **Window rule**: the window must be at least 1/Δf of the data (Δf the
  frequency spacing), otherwise the response wraps around the window. The page
  shows 1/Δf next to the inputs, starts from 1/Δf rounded up to a whole
  nanosecond and marks a shorter window. The engine documentation measured a
  60 Ω line with 100 MHz data reading 1.09 Ω low with a 4 ns window and within
  5e-6 Ω with 10 ns (= 1/Δf); its wraparound note is shown as written.
- **Distance**: none, or from a velocity or εeff that you enter
  (x = v·t/2 for TDR, v·t for TDT); nothing is estimated. **Horizontal axis**
  switches the plots between time and distance.
- **Layer-peeled profile** (TDR only, engine field `layer_peeling`): adds the
  profile of a lossless layered line that reproduces the band-limited
  reflection, which removes multiple reflections; loss still reads as an
  impedance change.
- **Budgets**: time samples and seconds; the engine stops a run with
  `TdrCancelled`.

Results: ρ(t) or the transmitted step, Z(t) as a first-order reading and, when
asked, the peeled Z, against time or distance; a summary line; and the engine's
notes in its own words, each followed by a guidance line in the interface
language for the first-order reading, layer peeling, the window, passivity and
causality. **Z(t) is a first-order reading**: exact up to the first
discontinuity only; behind it, multiple reflections and path loss are not
corrected (every TDR result carries this note).

**Calculate TDR/TDT** runs the document as `sipi run` does; **Export result**
writes the `sipi.execution-receipt/1` receipt and **Save TDR analysis** the
document; **Open TDR analysis or result…** reopens either, checking a receipt
against its own input without running it. The receipt's request part is byte-identical to the one `sipi run` builds for the same
file. On the same platform the results are byte-identical too; between this browser
(WebAssembly) and a native `sipi run` the numbers agree to about 1e-11 relative (last-digit
differences of the numerical libraries, largest measured 1.4e-11), so the files differ in
those digits. A result goes out of date when any
input changes. On phones and small touch devices a TDR with more than 131072 time
samples, more than 4096 peeling layers or a field-solving channel is saved as
`sipi-tdr.json` for a computer instead of running.

Not included: a loss-compensated profile (proposed only in the engine), and
saving TDR results in projects.

Adapter actions: `tdr-document`, `tdr-run` (the `sipi run` receipt) and
`tdr-open`. Checks:

| Check | Needs | Time | Confirms |
|---|---|---|---|
| `node --test workbench/tests/tdr-analysis.test.mjs workbench/tests/jobs.test.mjs` | Node | < 1 s | window rule and defaults; explicit document in SI units (peeling and distance only when chosen) that reopens unchanged; default ports; note kinds; device cost |
| `python -m pytest -q workbench/tests/test_tdr_adapter.py` | SIPI import | about 5 s | receipt equals `sipi run` byte for byte on the same platform; Z inside a 60 Ω line; distance = v·t/2; TDT; layer peeling; reopen and edit detection; the window rule (4 ns off by more than 0.5 Ω, 10 ns within 5e-6 Ω); refusals |
| `node workbench/tests/tdr-browser.mjs STAGED_DIR` | staging, Chrome | about 1 min | window rule beside the inputs; TDR of a 60 Ω line; distance axis; short window flagged and the wrap note; peeling; TDT; mixed-mode refusal in the engine's words; out of date; export, save, reopen; Korean; phone hand-off and 390 px |
