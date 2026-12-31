# Eye analysis time-domain engine (experimental)

[한국어](../../locales/ko/pages/packages/sipi/eye_engine.md) · [TDR/TDT built on this engine](tdr.md)

`sipi.eye_engine` turns a sampled network into pulse responses on a uniform
time grid, the first stage of eye analysis. Its Python API remains
**experimental** and is not exported from the `sipi` namespace. Use the
supported [saved `sipi.eye/1` document](eye_document.md) to save and run a
calculation; [tutorial 16](tutorials/16-saved-eye-documents.md) includes a
downloadable input and a plot of its results. [Bit and statistical eyes,
equalization and jitter](eye_diagram.md) build on these pulse responses.
This engine reports causality and passivity diagnostics without repairing
the supplied network.

## Terminated transfer function

`terminated_transfer(network, drive=..., observe=..., terminations=...)` takes a
single-ended `LineNetwork` (2N ports for N conductors) and terminates **every**
terminal with its own finite passive impedance in ohms (default: the port
reference). That impedance is also the series impedance of the port's
Thevenin source. `drive` gives real EMF weights and `observe` real weights of
terminal voltages, keyed by port name; omitted ports weigh zero. The result is
the observed voltage per volt of EMF, `transfer[f]` (V/V).

| Signal | `drive` | `observe` |
|---|---|---|
| Differential through | `{near:p: 0.5, near:n: -0.5}` | `{far:p: 1, far:n: -1}` |
| Differential to common | `{near:p: 0.5, near:n: -0.5}` | `{far:p: 0.5, far:n: 0.5}` |
| Near-end crosstalk | `{near:p: 1}` | `{near:n: 1}` |
| Far-end crosstalk | `{near:p: 1}` | `{far:n: 1}` |

The terminal circuit is solved directly with the existing `terminate_network`
(condition-number gate 1e12, residual gate 1e-10), so mode conversion and
terminations that differ from the mixed-mode references are included. Sdd21
alone gives the differential answer only when every wire is terminated by the
mode references (for 50 ohm ports, 100 ohm differential and 25 ohm common);
then `transfer = Sdd21/2` even with mode conversion. With asymmetric
terminations it does not. `load_network(data)` reads one saved
`sipi.circuit/1` network object (RLGC, Touchstone, lumped, line extraction
and the other circuit kinds) and returns its `LineNetwork`; line extraction
objects mesh and solve fields when read. Its old name `network_input` still
works but raises a `DeprecationWarning`; it goes away in the release after next
to ship.

## Time grid, resampling and band limit

`TimeGrid(unit_interval, samples_per_ui, window_ui, pre_ui=4)` has
`count = window_ui*samples_per_ui` samples, `dt = unit_interval/samples_per_ui`
[s] and period `window_ui*unit_interval`. Its `time` starts at
`-pre_ui*unit_interval` so energy that arrives early is visible instead of
wrapping onto the end. `frequency` is the real-FFT grid in Hz and `nyquist`
its highest frequency, `samples_per_ui/(2*unit_interval)`.
`TimeGrid.from_bit_rate(bit_rate, samples_per_ui, window_ui)` sets
`unit_interval = 1/bit_rate` (one bit per UI).

`resample_transfer(frequency, transfer, grid, dc=..., band_taper=0.1)`:

1. fits a linear phase (a delay) to samples above 1e-6 of the maximum
   magnitude and removes it. Unwrapping needs less than half a turn of
   remaining phase between neighbouring samples;
2. `dc='given'` requires a 0 Hz sample and uses its real part (a nonzero
   imaginary part is dropped and noted). `dc='extrapolate'` requires data
   without 0 Hz. A real impulse has an even real part, so the real part of
   the first two delay-removed samples is fitted by a + b f^2 and
   DC = a = (f1^2 x0 - f0^2 x1)/(f1^2 - f0^2). The value is noted. When
   samples 2 and 3 give a DC more than `DC_SPREAD_NOTE = 1e-3` away, a note
   says the extrapolation is unreliable and asks for a 0 Hz sample; a DC
   beyond max(1, max |H|) in magnitude is clipped with a note;
3. interpolates the real and imaginary parts linearly, applies a raised-cosine
   window over the top `band_taper` fraction of the data band, sets zero above the
   data band and re-applies the delay. Out-of-band data is not invented, and
   the notes say when the grid Nyquist frequency is above or below the data,
   and when the window is shorter than 1/(data spacing), where slowly
   decaying tails can wrap around.

The result holds `transfer`, `fitted_delay` [s], `data_band` and `nyquist`
[Hz], `dc_value`, `dc_method` and `notes`.

The DC rule was chosen from closed forms at 0 Hz (lines of 30–100 ohm in
50 ohm, 0.5–2.5 ns, with and without loss; a 1 nH series inductor; a 1 pF
shunt capacitor; a coupled pair) with data from 10 MHz in 10 MHz steps.
The earlier rule extended |H| linearly with the sign of the first real
part. It suits a monotonic S21 but bends wrongly where a reflection passes
near 0: its DC error was -2.5e-3 to -1.7e-2 for lossy-line S11 and up to
1.5e-3 for S21. The even real-part fit gave 1.3e-6 to 7.3e-5 for S11 and
1.2e-7 to 1.6e-5 for S21; series L and shunt C, 3e-13 and 2e-11. Complex
linear extrapolation (-8e-4 to -7.7e-3) and scikit-rf's magnitude-and-phase
rule (like the earlier rule, except 1.5e-10 for lossless S11) did worse.
A first sample's noise reaches DC with gain 1.37 against 2.24 for the
linear rules. When the data start at a sizeable part of a reflection
ripple period (the 1 ns, 60 ohm line from 0.1 GHz in 0.1 GHz steps), no
two-sample rule recovers DC: errors were 1e-3 to 4e-2 for every rule
(this one 3.0e-2 for S11). There the DC from samples 2-3 differs by 0.133,
and the note asks for a 0 Hz sample. While the data resolve the ripple,
that spread was about 8 times the true error; much coarser data can alias
it small, so 0 Hz data stays the reliable input. The fit assumes Re H is
smooth (even) at 0 Hz. A resistance growing as sqrt(f) down to DC is not:
on a closed-form line with R = R0 + Rs sqrt(f) both the earlier rule and
this one missed DC by 1e-3 to 5e-2 (this one about 1.4 times more), with
the unreliable-DC note in most cases. Give such channels a 0 Hz sample.

When extrapolated data start at f0 above `EXTRAPOLATED_BAND_WARNING = 0.02`
of the symbol rate (f0 * unit interval), a note says that [0, f0] is
extrapolated, not measured, and that bandpass data cannot represent a
baseband channel; `sipi.eye/1` repeats it as a warning. Values are
unchanged. A random symbol stream has about 2 f0 T of its power below f0.
Linear DC extrapolation changed the pulse of a mismatched lossy line (100 ohm
ends, R 20 ohm/m, 0.15 m, 30 ps rise) by 6.9e-4 of its peak at f0 T = 0.0125,
1.4e-3 at 0.02, 6.5e-3 at 0.03 and 2.7e-2 at 0.05; a matched line stayed
below 3e-7. The threshold sits before that rise and above the field solves
documented for `sipi.eye/1` (0.2 GHz data at 16 Gb/s, 0.0125); data from
1 GHz at 10 Gb/s (0.1) and the waveguide example below (1.5) are flagged.

`gaussian_limit(frequency, t20_80, delay=None)` is a unit-DC-gain Gaussian
whose step has a 20-80 % rise of `t20_80` [s]:
`sigma = t20_80/1.6832`. The default delay of `5*sigma` leaves
`Phi(-5) = 2.9e-7` of its impulse before its own delay, so the filter is
effectively, not exactly, causal.

## Pulse responses

`pulse_response(grid, spectrum)` samples the continuous response to a one-UI
rectangular EMF. The rectangle's spectrum `T*sinc(f*T)*exp(-j*pi*f*T)`
multiplies the transfer analytically, so the samples are exact when the
product is band limited below the grid Nyquist frequency and the response
fits in the window. `impulse_response(grid, spectrum)` gives the discrete
circular impulse weights, which sum to the DC transfer. For an even `count`
the real inverse transform drops the imaginary part of the Nyquist bin; band
limit the spectrum so that bin is negligible.

```python
import numpy as np
from sipi import rlgc_network
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer,
                             gaussian_limit, pulse_response, causality_report,
                             impulse_response)

grid = TimeGrid(unit_interval=100e-12, samples_per_ui=16, window_ui=64)
data_f = np.arange(1, 5001)*20e6           # 20 MHz .. 100 GHz, no DC sample
line = rlgc_network(data_f, R=[[5.]], L=[[250e-9]], G=[[1e-3]], C=[[100e-12]],
                    length=0.1, z_ref=50.)
h = terminated_transfer(line, drive={'near:1': 1.}, observe={'far:1': 1.},
                        terminations={'near:1': 40., 'far:1': 60.})
resampled = resample_transfer(h.frequency, h.transfer, grid, dc='extrapolate')
spectrum = resampled.transfer*gaussian_limit(grid.frequency, 30e-12).spectrum
pulse = pulse_response(grid, spectrum)      # V per V, on pulse.time [s]
report = causality_report(impulse_response(grid, spectrum))
assert report.warnings == ()
```

## Diagnostics

`network_diagnostics(network)` reports, per frequency, the largest singular
value of S (`sigma_max`; a passive power-wave network has `sigma_max <= 1`)
and `max |S - S^T|` (zero for a reciprocal network with real references).
`passivity_max_sigma` and `reciprocity_max` are the largest values;
`passive(tolerance=1e-9)` compares the largest `sigma_max` with `1+tolerance`,
and `warnings` reports a sampled network that is not passive.
`mode_conversion(network)` gives Scd21 and Sdc21 of a four-port pair at the
mixed-mode references (`max_abs_scd21`, `max_abs_sdc21`); the terminated
conversion for other terminations comes from `terminated_transfer`.

`causality_report(response)` gives the energy and area fractions before
t = 0 and the energy in the last 1/16 of the window, with warnings:

- a precursor area fraction above `PRECURSOR_AREA_WARNING = 1e-4` warns of a
  noncausal model. Frequency-independent loss tangent with constant
  capacitance, and resistance growing as sqrt(f) without its matching internal
  inductance, are common examples. A tail wrapped by a short window, data
  with the delay removed, or a too-short `pre_ui` can also cause it;
- a tail energy fraction above `WINDOW_TAIL_WARNING = 1e-8` warns that the
  response may wrap around; lengthen `window_ui` to at least 1/(data spacing).

Measured precursor area fractions for a 0.1 m, 50 ohm line through a 30 ps
Gaussian, 16 samples per UI, evaluated on the grid: constant RLGC 3.4e-16;
constant tan(delta) = 0.02 1.1e-3; R = 1e-3*sqrt(f) ohm/m 1.8e-3; both
together 2.9e-3. Resampling coarse data also raises the fraction of a causal
model: the example above (constant RLGC, 40/60 ohm ends, 0.1 m) gives 6.3e-5,
9.8e-6 and 2.6e-6 from 50, 20 and 10 MHz data. For a 0.3 m line resampled
from 10 MHz..50 GHz data (32 samples/UI, 1024-UI window), a causal model
(sqrt(f) R with its internal inductance, Debye dielectric) gives 5.4e-6 and
constant tan(delta) = 0.02 gives 2.1e-3. A 128-UI window wraps the causal
model's slow tail: precursor area 2.6e-4 with tail energy 1.1e-7, so both
warnings appear. The thresholds separate these cases; they are not a proof of
causality. A threshold of 1e-3 would leave constant tan(delta) alone on the
0.1 m line (1.1e-3) only 10 % above it, so 1e-4 is used.

## Result types

These names are exported from `sipi` (the stable list in the eye document's
[Status](eye_document.md#status)). `terminated_transfer` returns a `TerminatedTransfer`
(`transfer` in V/V on the network's frequencies), `resample_transfer` a `ResampledTransfer`
(the transfer on the grid, the fitted delay in s, the DC value and notes), `gaussian_limit` a
`GaussianLimit` (`spectrum`, `sigma` and `delay` in s), `pulse_response` and
`impulse_response` a `TimeResponse` (`time` in s and `values`), `network_diagnostics` a
`NetworkDiagnostics`, `causality_report` a `CausalityReport` and `mode_conversion` a
`ModeConversion`. All are frozen dataclasses with read-only arrays.

## Validation

`tests/sipi/test_eye_engine.py` compares with closed forms and independent
calculations. Tolerances are set from errors measured on this implementation
with roughly ten times margin:

| Check | Reference | Measured | Gate |
|---|---|---|---|
| Lossless matched line, pulse | delayed Gaussian-filtered rectangle | 1.0e-15 | 1e-14 |
| 25/150 ohm mismatched line, on grid | reflection series | 5.9e-14 | 1e-12 |
| Same, resampled from 1 MHz data without DC | reflection series; second order in spacing | 1.10e-6 | 2e-6 |
| Lossy line, extrapolated vs given DC (2 MHz data) | same data with DC | 1.65e-12 | 1e-7 |
| S11 and S21 DC, 30–80 ohm lines in 50 ohm, 10 MHz..20 GHz data | closed form at 0 Hz | 1.2e-7..7.3e-5 | 10 x measured |
| RC (shunt C between 100 ohm ends) | Gaussian-filtered RC closed form (erfc) | 2.2e-16 | 1e-14 |
| RC 50 % pulse width, 64 samples/UI | closed form on a fine grid | 5e-7 UI | 5e-6 UI |
| Impulse vs `periodic_impulse` and `periodic_response` | existing periodic transform, odd grid | 4.9e-17 | 1e-15 |
| Differential, mode conversion, NEXT, FEXT | independent impedance-matrix solve | relative 1e-12 gate | |
| Prototype lossless 0.1 m, 50/50 and 30/80 ohm, 32 samples/UI | reflection series | 7.5e-16, 1.2e-15 | 1e-14 |
| Prototype 10 MHz..50 GHz data without DC, 10 % band taper | delayed Gaussian rectangle | 4.70e-9 | (1e-9, 1e-8) |
| RC pulse without band limit, 16..128 samples/UI | exact RC pulse, t >= 0 | 1.58e-2 .. 1.98e-3, ratio 2 | ratio 2 +- 0.05 |
| Prototype 0.3 m causal / tan(delta) / short window | precursor area | 5.4e-6 / 2.1e-3 / 2.6e-4 | warning bands |

An independent prototype measured 6.7e-16, 2.8e-8, 4.7e-9, 1.6e-2..2.0e-3,
5.3e-6 and 2.1e-3 for the prototype cases and 5.6e-16 for the periodic match.
No third-party library is used at runtime. These checks verify the
transforms and the terminal solve; they say nothing about the accuracy of a
given S-parameter file or extracted line model.

## Independent comparison (scikit-rf)

`tests/sipi/test_eye_crosscheck_skrf.py` compares the engine with scikit-rf
2.2.0 (BSD-3-Clause, https://github.com/scikit-rf/scikit-rf). scikit-rf is
pinned in the `sipi[test]` extra only and imported inside the test module;
it is never a runtime dependency. Locally the tests skip when it is missing,
and CI (`OPENPHYSICS_REQUIRE_CROSSCHECK=1`) fails instead. Each test prints a
comparison record (tool, version, license, what was and was not matched).

Matched conditions: DC included, the same uniform frequency grid and
transform length, no window, low-pass transform. Both tools use the NumPy
FFT, so the agreement checks grids, normalization and the time origin, not
the transform itself. The closed-form checks above stay the acceptance
references. scikit-rf conventions that differ from `TimeGrid`:

- `impulse_response` returns fftshift(irfft(S, n)), with lag 0 at sample
  n//2; it is compared with SIPI by lag (SIPI lag l is index l + pre_samples).
- Its time labels are linspace(-dt (n//2), dt (n//2), n). They are exact for
  odd n; for even n the spacing is n/(n-1) dt (9.8e-4 too long at n = 1024).
- `step_response` is the cumulative trapezoid of the impulse in sample units
  (no dt factor), starting at lag -n//2.

| Check | Measured | Gate |
|---|---|---|
| SIPI lossy line S21 and all 16 coupled-pair entries, impulse by lag, n = 1024 and 201 | 0.0 | 1e-15 |
| Time labels, odd n = 201 | 3.3e-14 dt | 1e-11 dt |
| Time label spacing, even n = 1024 | n/(n-1), relative 9.8e-4 | reported (convention) |
| Step S21, trapezoid rule written out over the full period | 0.0 | 1e-14 |
| `ntwk1.s2p` extended to DC by scikit-rf, same input: resampled S21 | 1.6e-16 | 1e-14 |
| Same, impulse S21 by lag | 2.5e-17 | 1e-14 |
| `ntwk1.s2p` DC: SIPI 0.952118 (even real-part fit) vs scikit-rf 0.963159 (magnitude and phase linear), both from 1 GHz | 1.1e-2 | reported |
| Impulse change from that DC difference (peak 0.54) | 5.8e-4 | reported |

The gates have the measured 0.0 or 1e-16 level plus room for one rounding
per sample; they are not loosened to make a case pass.

### Bundled Touchstone files

scikit-rf ships example Touchstone files in its distribution (`skrf/data`,
same BSD-3-Clause license). The tests read them from the installed package
and do not copy them into this repository. The distribution has no four-port
file and no two-port labelled as a measured baseband channel (only a
one-port is labelled measured):

| File | Content | Use here |
|---|---|---|
| `ntwk1.s2p` | 1–10 GHz, 91 points, no DC, provenance not stated; σmax 1 + 7.6e-10; spacing rounded at 2.9e-6 Hz | through channel, same-input comparison |
| `line.s2p` | 75–110 GHz waveguide band, ideal line (S11 = 0, abs S21 = 1) | through channel (see below) |
| `ring slot.s2p`, `wr1p5*`, `wr2p2*` | 75–110 and 330–750 GHz waveguide bands | not run: bandpass, same as `line.s2p` |
| `ind.s2p`, `open.s2p`, `short.s2p` | 10-point simulated circuit blocks | not run: no channel |

`sipi.eye/1` runs from those files (NRZ, PRBS9, 32 samples/UI, 64-UI
window, 50 ohm ends, linear DC extrapolation, 10 % band taper), with the
cause of each warning:

| File, rate, 20–80 % rise | Status, time | Warning | Value | Cause |
|---|---|---|---|---|
| `ntwk1.s2p`, 2.5 Gb/s, 100 ps | complete, 0.04 s | data start at 1 GHz (0.4 of the symbol rate) | | 0–1 GHz has no data and is filled by linear extrapolation from 1 and 1.1 GHz |
| | | precursor area | 8.8e-4 | the same filled band |
| | | band edge | 0.002 | data stop at 10 GHz while a 100 ps rise still passes 0.2 % there |
| `line.s2p`, 50 Gb/s, 10 ps | complete, 0.07 s | data start at 75 GHz (1.5 of the symbol rate) | | 0–75 GHz has no data; a waveguide passes nothing below cutoff |
| | | precursor area | 1.9e-2 | the same invented band |
| | | window tail | 9.4e-7 | 1.28 ns window shorter than 1/spacing = 5.7 ns (also a note) |
| | | band edge | 0.0041 | data stop at 110 GHz |

The `ntwk1.s2p` eye is 0.378 V (bit eye, width 0.999 UI) and 0.360 V
(statistical, 1e-12). With the earlier magnitude-linear DC rule it was
0.378 V and 0.363 V, with precursor 3.0e-3 and a window-tail warning
(1.23e-8); the even fit removed that warning (5.6e-9). The `line.s2p` run
completes with a 0.07 V eye (0.27 V with the earlier rule), and neither has
physical meaning: the band below 75 GHz is invented by DC extrapolation,
which the extrapolated-band warning states, and the unreliable-DC note
appears (samples 2-3 give a DC 2.6e-3 away). There is no
measured-channel validation yet: the distribution has no measured four-port
or two-port baseband channel.

[Saved eye analysis](eye_document.md) · [Bit and statistical eyes](eye_diagram.md) · [Periodic response](periodic.md) · [Terminations](termination.md) · [Networks](network.md)
