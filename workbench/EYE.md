# Eye & signal quality module

[한국어](EYE.ko.md)

Tab 3 of the application shell (`#/eye`) runs a saved NRZ or PAM4 eye analysis,
`sipi.eye/1`, on a channel from tab 2. The engine terminates the channel, forms
the pulse response with the transmitter rise and equalization, simulates the bit
eye and the statistical eye and reports diagnostics; the page builds the document,
draws the returned arrays and lists the warnings. Causality and passivity are
reported, never repaired.

- **Channel**: any network of tab 2. A Touchstone file is used as opened; a model
  line or cascade is passed as the engine's own Touchstone text of its
  single-ended network (17 significant digits), so the eye does not solve the line
  again.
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
- **Link**: drive weights (source EMF per port), observation weights (the observed
  voltage is their weighted sum) and a termination for every port. A
  `near:*`/`far:*` pair starts differential (drive ±0.5, observe ±1); two ports
  start end to end.
- **Aggressors**: name, drive weights ("port=weight, …"; the victim drive is the
  starting value), PRBS or explicit bits, offset in victim UI and swing. Without
  their own bit rate they are synchronous (offset a whole number of samples);
  with one they run asynchronously. Combinations the engine does not support yet
  (for example edge jitter with a synchronous aggressor whose symbol count does
  not divide the victim's) are not blocked by the page: the engine refuses them
  and its message is shown as written. An equalization search and edge jitter
  work with aggressors. Each aggressor's folded **Jitter** fields are empty (no
  jitter) unless filled in. Edge RJ, DJ, SJ, SJ frequency and seed move that
  aggressor's own transitions in the edge-jitter eye; they need the victim's edge
  jitter and a seed different from every other lane's. Timing RJ, DJ and SJ are
  that lane's timing against the victim's clock; only the statistical eye uses
  them, and an aggressor with its own bit rate is unchanged by them because its
  phase is already uniform. A group with any value filled in is saved, its empty
  numbers as 0; the result's notes say which eye uses each group.
- **Signal**: bit rate, NRZ or PAM4 (Gray-coded levels; the inner level is 1/3
  for equal spacing, other values model level mismatch), samples per UI, PRBS
  (order and optional length) or explicit bits, peak-to-peak swing.
- **Transmitter & receiver**: Gaussian 20–80 % rise, optional FFE taps, CTLE
  (DC gain, zero, two poles, and an optional second gain with its low-frequency
  pole-zero) and DFE taps at the main-cursor phase with an optional tap limit
  (b_max, one number or one per tap, relative to the main cursor).
- **Transmitter from IBIS** (experimental, [IBIS buffer data](../docs/packages/sipi/ibis.md)):
  **Open .ibs…** reads the non-AMI content of an IBIS file in the engine and shows its
  version, components, models and the keywords it does not read. For a model, corner
  (typ, min, max), source ([Ramp] or a waveform table) and edge, the line shows the
  engine's 20–80 % edges and pulldown/pullup resistance. **Use this edge as the rise
  time** sets the Gaussian rise from `eye_tx_draft`; the saved document keeps the
  engine's exact seconds while the field still shows them. The eye stays a Gaussian
  edge: the IBIS buffer itself is not simulated. **Save package draft…** writes the
  `sipi.network-assembly/1` of `package_draft` (die C_comp, package or pin R/L, C) for a
  component and optional pin, on the chosen channel's frequency grid, with its review
  notes; open it in Saved analysis to check and run it.
- **Time grid, jitter & analysis**: window and pre-window in UI, post-cursors,
  band taper; bit eye (voltage bins, block length); statistical eye (target BER,
  noise σ, RJ, DJ, SJ, voltage bins, ISI oversampling); waveform-sample and time
  budgets (default 30 s).

- **Edge jitter, mask & equalization search** (optional engine blocks, absent from
  the document unless switched on):
  - *Transmitted-edge jitter*: RJ, DJ, SJ and SJ frequency of the transmitted
    edges with a seed; the engine moves every edge exactly and adds an
    edge-jitter eye (same seed, same eye). This differs from the statistical
    eye's RJ/DJ/SJ, which move the sampling instant.
  - *Eye mask*: a hexagon (width, height, flat top) or a simple polygon of
    "UI, mV" points (non-convex shapes allowed, edges must not cross), centred at a phase from the main cursor and at each eye's
    level midpoint; the engine reports, for the bit eye and the statistical eye
    (each PAM4 eye), the centre, the bit-eye violations, the margin and
    pass/fail, and the page draws the mask on both maps.
  - *Equalization search*: a CTLE DC-gain list and FFE candidates (one per line,
    "taps | main tap"), and optional lists of second CTLE gains, CTLE zeros, first
    and second poles and DFE tap counts; objective peak distortion or statistical
    eye. The CTLE lists form one grid, then the FFE candidates, then the DFE
    counts; the engine
    tries every combination (at most 256) and uses the best for the eyes. The
    table lists every candidate with its height and width; **Use this setting**
    writes a candidate's CTLE gain and FFE into the form (the result is then out
    of date). The saved input keeps its own settings.

Results: peak-distortion, bit-eye and statistical-eye height and width with the
best phase and DFE weights (PAM4: lower, middle and upper eye each); the pulse
response with the main-phase cursors marked; the bit-eye histogram (counts per
phase and voltage bin); the statistical-eye BER map in bands with the target-BER
outline (PAM4: one map per eye, chosen with **Eye shown**); bathtub curves, which
are a row (voltage nearest the eye's threshold: 0 V for NRZ, the midpoint of the
two levels for a PAM4 eye) and a column (the eye's best phase) of the engine's BER
map, with the target BER and the engine's width and height; diagnostics and notes.
Map cells are pixels of a canvas under SVG axes, outlines and masks: at every
grid size measured the canvas was no slower than one SVG rectangle per cell and
at 1024 voltage bins about five times faster (Chromium, median of 5, layout and
two animation frames included):

| Cells | SVG rectangles | Canvas | DOM nodes (SVG → canvas) |
|---|---|---|---|
| 32 × 64 | 32.7 ms | 33.1 ms | 1 807 → 15 |
| 32 × 256 | 49.6 ms | 33.2 ms | 7 297 → 15 |
| 64 × 256 | 115.9 ms | 33.1 ms | 14 603 → 15 |
| 32 × 1024 | 177.4 ms | 33.3 ms | 29 235 → 15 |
| 64 × 1024 | 294.2 ms | 33.1 ms | 58 535 → 15 |

About 33 ms is the two-frame floor of the measurement, so the canvas is used at
every size. A real PAM4 result with 1024 bit-eye and 1024 statistical voltage
bins has 599 DOM nodes in the whole results panel (306 of them target-BER
outline segments) and redraws an eye in 33.2 ms. Engine warnings
(passivity, causality, window length, band edge) are shown above the results in
the engine's own words, each followed by a guidance line in the interface
language. BER 0 is drawn at 1e-30. A result goes out of date when any input
changes.

**Calculate eye** runs the document as `sipi run` does; **Export result** writes the
`sipi.execution-receipt/1` receipt and **Save eye analysis** writes the document. The receipt's request part is byte-identical to the one `sipi run` builds for the same
file. On the same platform the results are byte-identical too; between this browser
(WebAssembly) and a native `sipi run` the numbers agree to about 1e-11 relative (last-digit
differences of the numerical libraries, largest measured 1.4e-11), so the files differ in
those digits.
**Open eye analysis or result…** reopens either; a receipt is checked against its
own input, not run again. The time budget counts from the start of the analysis,
field extraction included. **Cancel calculation** stops the browser engine (it reloads
for the next calculation); the engine's time budget stops a run between bit blocks
or statistical phases (`EyeCancelled`). On phones and small touch devices an eye is heavy,
and the shell offers to save `sipi-eye.json` for a computer, when its pattern
times samples per UI exceeds 262144 waveform samples, its statistical grid
(voltage bins times ISI oversampling) exceeds 16384, or its channel solves fields
(transmission line, volume line, assembly, transform). A search multiplies the
waveform work by its candidates (and the statistical grid for the statistical
objective); edge jitter costs symbols² × samples per UI / 2 and is heavy above
2^22. The default PRBS7 eye runs. Inputs over 256 KiB
record an 8 MiB input limit; run them with `sipi run FILE --max-input-bytes 8388608
--output result.json`.

Not included in the page:
measured jitter decomposition, compliance
masks, and saving eyes in projects. The eye functions are experimental in the
engine; `sipi.eye/1` is the supported path.

Adapter actions: `eye-document` (canonical document text and controls), `eye-run`
(the `sipi run` receipt), `eye-open` (document or receipt), and for IBIS `ibis-open`,
`ibis-tx` and `ibis-package`. Checks:

| Check | Needs | Time | Confirms |
|---|---|---|---|
| `node --test workbench/tests/eye-analysis.test.mjs workbench/tests/jobs.test.mjs` | Node | < 1 s | explicit document in SI units (PAM4, mask, search and edge-jitter blocks only when used; reopened unchanged), mask outlines like the engine hexagon, search lists, refusals before the engine, saved documents reopen to the same document, bathtubs and outline are selections of each eye's BER map, warning kinds, the size-based hand-off and `sipi-eye.json` |
| `node --test workbench/tests/ami.test.mjs` | Node | < 1 s | IBIS-AMI panel: no storage is read or written; the browser app answers AMI disabled with its reason and starts no engine; the desktop transport sends only the AMI endpoints and starts a run with confirm; parameter values, confirmation rows and the eye of an AMI result |
| `python -m pytest -q tests/sipi/test_desktop_ami.py` | SIPI import, a C compiler | about 15 s | IBIS-AMI on the local host: off without `--allow-native-code` (also with `--ami-ibs`, a URL or any request); no path accepted from the page; prepare shows the path, SHA-256 and statement; one-use, expiring confirmation; a changed library or an edited `.ami` refused at confirm and again in the job; a build without the AMI module answers disabled; Host/Origin/token; end to end equal to `sipi ami-eye`; cancel ends the model process within 5 s |
| `python -m pytest -q workbench/tests/test_eye_adapter.py` | SIPI import | about 5 s | the receipt equals `sipi run` byte for byte on the same platform (NRZ, PAM4, and with mask, search and edge jitter); the best candidate is the highest; synchronous and asynchronous aggressors; refusals for an inconsistent search or mask and the engine's own message for a search with aggressors; engine Touchstone text of a channel gives the same eye as the network; reopen and edit detection; time budget; refusals before calculation |
| `python -m pytest -q workbench/tests/test_ibis_table_adapter.py` | SIPI import | about 2 s | IBIS: the summary's edges and resistances and the tx draft equal `sipi.ibis`, the package draft equals `sipi validate` output (the synthetic files of the IBIS tests and the example of the IBIS page; vendor models are licensed and not included); also the CSV tables of Saved analysis |
| `node workbench/tests/ibis-browser.mjs STAGED_DIR` | staging, Chrome, `SIPI_PYTHON` | about 1 min | through the panel: summary, each model's ramp and waveform edge as the rise time with the exact seconds in the saved eye document, a missing edge refused, the package draft equal to native `package_draft` and `sipi validate`; Korean labels |
| `node workbench/tests/eye-browser.mjs STAGED_DIR` | staging, Chrome | about 2 min | channel and link preset; calculation, canvas maps, cursors, bathtub width and warning guidance; PAM4 eyes; mask table and outlines, search table and applying a candidate, edge-jitter eye, in English and Korean; synchronous and asynchronous aggressors and the engine's refusal of a search with aggressors; out of date; export, save, reopen; time budget; cancel; a light eye on a phone, a large one handed off, 390 px; Korean |
