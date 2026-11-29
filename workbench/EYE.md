# Eye & signal quality module

[한국어](EYE.ko.md)

Tab 3 of the application shell (`#/eye`) runs a saved NRZ eye analysis,
`sipi.eye/1`, on a channel from tab 2. The engine terminates the channel, forms
the pulse response with the transmitter rise and equalization, simulates the bit
eye and the statistical eye and reports diagnostics; the page builds the document,
draws the returned arrays and lists the warnings. Causality and passivity are
reported, never repaired.

- **Channel**: any network of tab 2. A Touchstone file is used as opened; a model
  line or cascade is passed as the engine's own Touchstone text of its
  single-ended network (17 significant digits), so the eye does not solve the line
  again. **Low-frequency data** must match the data: `given` when they include
  0 Hz, `extrapolate` when not (chosen from the channel; the engine refuses a
  mismatch).
- **Link**: drive weights (source EMF per port), observation weights (the observed
  voltage is their weighted sum) and a termination for every port. A
  `near:*`/`far:*` pair starts differential (drive ±0.5, observe ±1); two ports
  start end to end. Aggressors are kept unchanged from an opened file but are not
  edited here.
- **Signal**: bit rate, samples per UI, PRBS (order and optional length) or
  explicit bits, peak-to-peak swing.
- **Transmitter & receiver**: Gaussian 20–80 % rise, optional FFE taps, CTLE
  (DC gain, zero, two poles) and DFE taps at the main-cursor phase.
- **Time grid, jitter & analysis**: window and pre-window in UI, post-cursors,
  band taper; bit eye (voltage bins, block length); statistical eye (target BER,
  noise σ, RJ, DJ, SJ, voltage bins, ISI oversampling); waveform-sample and time
  budgets (default 30 s).

Results: peak-distortion, bit-eye and statistical-eye height and width with the
best phase and DFE weights; the pulse response; the bit-eye histogram (counts per
phase and voltage bin); the statistical-eye BER map in bands with the target-BER
outline; bathtub curves, which are a row (voltage nearest 0 V) and a column (best
phase) of the engine's BER map; engine warnings in the engine's own words above the
results; diagnostics and notes. BER 0 is drawn at 1e-30. A result goes out of date
when any input changes.

**Calculate eye** runs the document as `sipi run` does; **Export result** writes the
same `sipi.execution-receipt/1` bytes and **Save eye analysis** writes the document.
**Open eye analysis or result…** reopens either; a receipt is checked against its
own input, not run again. **Cancel calculation** stops the browser engine (it reloads
for the next calculation); the engine's time budget stops a run between bit blocks
or statistical phases (`EyeCancelled`). Phones and small touch devices do not run an
eye: the shell offers to save `sipi-eye.json` for a computer. Inputs over 256 KiB
record an 8 MiB input limit; run them with `sipi run FILE --max-input-bytes 8388608
--output result.json`.

Not included: aggressor editing, PAM4, measured jitter decomposition, compliance
masks, and saving eyes in projects. The eye functions are experimental in the
engine; `sipi.eye/1` is the supported path.

Adapter actions: `eye-document` (canonical document text and controls), `eye-run`
(the `sipi run` receipt) and `eye-open` (document or receipt). Checks:

| Check | Needs | Time | Confirms |
|---|---|---|---|
| `node --test workbench/tests/eye-analysis.test.mjs workbench/tests/jobs.test.mjs` | Node | < 1 s | explicit document in SI units, refusals before the engine, saved documents reopen to the same document, bathtubs and outline are selections of the BER map, eye runs are heavy and saved as `sipi-eye.json` |
| `python -m pytest -q workbench/tests/test_eye_adapter.py` | SIPI import | about 5 s | the receipt equals `sipi run` byte for byte; engine Touchstone text of a channel gives the same eye as the network; reopen and edit detection; time budget; refusals before calculation |
| `node workbench/tests/eye-browser.mjs STAGED_DIR` | staging, Chrome | about 2 min | channel and link preset; calculation and drawings; out of date; export, save, reopen; time budget; cancel; phone hand-off and 390 px; Korean |
