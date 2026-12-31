# Bit and statistical eyes (experimental)

[한국어](../../locales/ko/pages/packages/sipi/eye_diagram.md)

`sipi.eye_diagram` builds NRZ and PAM4 eyes from a pulse response of the
[time-domain engine](eye_engine.md): a block-processed bit eye, peak
distortion analysis, a statistical eye with noise and timing jitter,
transmitter FFE, a CTLE transfer function, an ideal DFE and synchronous
crosstalk, and transmitted-edge jitter on a periodic waveform. These
functions are **experimental** and not exported from `sipi`; the saved
[`sipi.eye/1` document](eye_document.md) is the supported way to run them.

## Conventions

- Symbols are `+amplitude` and `-amplitude` volts of source EMF (bits 1 and 0) times the pulse
  response in V per V from `pulse_response`. Heights are in volts at the
  observed terminals; widths and phases are in UI.
- Phases cover two UI: `-samples_per_ui .. samples_per_ui-1` samples around
  the main cursor, the pulse's largest sample, which must be positive. The
  window belongs to the bit whose main cursor it contains.
- `cursors(pulse)` gives `values[phase, j]`, the pulse at lag `j` bits
  (`j > 0` post-cursors). Every lag in the pulse window is used up to
  `MAX_POST_CURSORS = 1000`; pass `post_cursors=` to truncate a longer window.
- Patterns repeat periodically: every bit of one period sees steady-state ISI.
  `prbs(order, bits=None)` gives ITU-T O.150 sequences (orders 7, 9, 11, 15,
  20, 23, 31; all-ones seed).

## Bit eye and peak distortion

`bit_eye(pulse, bits, ...)` evaluates every bit of the pattern as
`y_k(phase) = sum_j a_(k-j) c_j(phase)` plus aggressor terms, in blocks of
`block_bits` (default 4096), so memory grows with the block, not with the
pattern. It returns per-phase heights `min(v | bit 1) - max(v | bit 0)`, the
best phase, height and width (zero crossings interpolated linearly), and a
histogram `histogram[phase, bin]` between `voltage_edges` (at most 1024 bins,
range set by the peak-distortion bound so no sample is clipped).

`peak_distortion(pulse, ...)` is the worst case over all symbol sequences,
`2*(amplitude*c0 - sum |other terms|)` per phase: the BER-0 eye without
noise. A bit eye equals it when the pattern contains each worst combination.

## Statistical eye

`statistical_eye(pulse, noise_sigma=..., rj=..., dj=..., sj=..., target_ber=1e-12)`
treats symbols as independent and equiprobable. Per phase the ISI and
aggressor distribution is built by convolving two-point distributions on a
voltage grid `isi_oversample` (default 16) times finer than the
`voltage_bins` thresholds, rounding each term to the nearest grid point.
Splitting each term linearly between neighbouring points would spread
probability and close eyes pessimistically (in an independent prototype an
RC eye width fell from 0.97 to 0.03 UI), so it is not offered. Then

```
BER(v) = 1/2 P(a c0 + X + N < v) + 1/2 P(-a c0 + X + N > v)
```

with Gaussian noise `N` of rms `noise_sigma` [V] (0 gives the noiseless
step). Sampling-clock jitter averages BER over phase shifts: Gaussian `rj`
(rms UI), dual-Dirac `dj` (peak-to-peak UI) and sinusoidal `sj` (amplitude
UI), integrated over each phase bin; phases beyond the window repeat the edge
value. `height` is the contiguous threshold range around 0 V with
BER <= target at the best phase and `width` the contiguous phase range with
BER(0 V) <= target, resolved to 1/samples_per_ui.

Statistical-eye jitter is sampling-clock jitter. Jitter of the transmitted
edges is `edge_jitter_waveform` (below).

## PAM4

`pam4_symbols(bits)` maps bit pairs (first bit the MSB) with IEEE 802.3 Gray
coding 00, 01, 11, 10 to level indices 0..3; an odd-length pattern is used
twice. `pam4_levels(inner_level=1/3)` gives the normalized levels
`(-1, -e, e, 1)`; `e = 1/3` is equally spaced and other values model level
mismatch (for these symmetric levels RLM = 3e when e <= 1/3).
`pam4_bit_eye`, `pam4_peak_distortion` and `pam4_statistical_eye` take the
same arguments as their NRZ counterparts plus `inner_level`, with symbols at
`amplitude*levels`, and return the lower, middle and upper eyes. In the
statistical eye every ISI and aggressor term takes the four levels, and the
map of threshold i is

```
map_i(v) = [P(L_i c0 + X + N > v) + P(L_(i+1) c0 + X + N < v)] / 8
```

which is that threshold's bit error rate with Gray coding (one of two bits
flips); the three maps at their thresholds add up to the total BER. Without
ISI and with equal spacing `d` this is `Q(d/2 sigma)/4` per threshold, symbol
error rate `1.5 Q(d/2 sigma)` and bit error rate `0.75 Q(d/2 sigma)`. Each
eye's height and width are measured around its level midpoint
`amplitude*c0*(L_i + L_(i+1))/2`. Aggressors carry their own `modulation` and
`inner_level`.

The PAM4 results hold their three eyes in `eyes`. The NRZ results have an
`eyes` attribute too, holding their one eye, so code can read both alike:
`BitEye.eyes` and `PeakDistortion.eyes` are `(metrics,)`, and
`StatisticalEye.eyes` is `(EyeOpening(best_phase, height, width),)`.

## Transmitted-edge jitter

`sipi.eye_diagram.edge_jitter_waveform(grid, spectrum, symbols, jitter, method='exact')`
builds the received periodic waveform of a whole pattern (`grid.window_ui`
equals the symbol count) whose edge into symbol k moves by `jitter[k]` UI.
The exact method gives every edge its own spectral phase
`exp(-j 2 pi f (k + j_k) T)` (cost: edges with a level change times
frequencies, checked against the time budget); `method='linear'` keeps the
first-order term `y0 - sum_k (a_k - a_(k-1)) j_k T h(t - kT)`.
`waveform_eye(waveform, levels, peak)` then measures the NRZ or PAM4 eyes of
that waveform. Without jitter the waveform is the circular sum of the
pulses, so its eyes equal `bit_eye`/`pam4_bit_eye` of the same period.

The linear form's error relative to the jitter effect,
rms(linear - exact)/rms(exact - unjittered), was 1.7, 3.4, 6.7 and 16.6 %
for Gaussian RJ of 0.005, 0.01, 0.02 and 0.05 UI (PRBS7, 30 ps Gaussian
channel), growing linearly with RJ; an independent prototype reported
3-16 %. The exact form is therefore used for eyes.

These functions were in `sipi.eye_edge_jitter`. That module still imports, but
it only re-exports them from `sipi.eye_diagram` and raises a
`DeprecationWarning`; it goes away in the release after next to ship.

## Eye masks

`EyeMask(points)` is a simple polygon of `(time [UI], voltage [V])` points
around the eye centre, which it must strictly contain. A convex mask has one
voltage interval per phase; a non-convex one uses the even-odd rule and can
have several (`EyeMask.intervals`, `EyeMask.convex`);
`EyeMask.hexagon(width_ui, height_v, flat_ui=0.)` is the usual hexagon
(a diamond when `flat_ui = 0`). Pass `mask=` and `mask_centre_ui=` to
`bit_eye`, `pam4_bit_eye`, `statistical_eye` or `pam4_statistical_eye`. The
mask sits `mask_centre_ui` from the main-cursor phase (the DFE phase) and, in
voltage, at the level midpoint of each eye (0 V for NRZ,
`amplitude*c0*(L_i + L_(i+1))/2` for PAM4 with `c0` at the main-cursor phase).
Results gain `mask` (NRZ) or `masks` (PAM4) of `MaskResult`:

- bit eyes count every sample strictly inside (`violations`, exact, inside
  the block loop) and report `margin_v`, the smallest signed vertical distance
  from a sample to the mask edge at its phase (negative is the deepest
  intrusion), so `passed` means `violations == 0` and `margin_v >= 0`;
- statistical eyes report the same signed distance to the threshold voltages
  whose BER exceeds the target, with a resolution of one voltage bin.

Place the mask inside the open part of the eye: at a zero-height mask tip in
a closed region, sampled traces and the BER region can give different
margins.

## Equalization and crosstalk

- `tx_ffe(pulse, taps, main)` returns `sum_i taps[i]*p(t-(i-main)*UI)`;
  shifts are circular in the pulse window and taps are not normalized.
- `ctle_spectrum(f, dc_gain_db=, fz=, fp1=, fp2=)` is
  `(g + j f/fz)/((1 + j f/fp1)(1 + j f/fp2))`, `g = 10**(dc_gain_db/20)`, the
  IEEE 802.3 Annex 93A form; multiply it into the transfer before
  `pulse_response`. With `dc_gain2_db=` and `f_lf=` (both or neither) it gains
  a low-frequency pole-zero pair, `(g2 + j f/f_lf)/(1 + j f/f_lf)` with
  `g2 = 10**(dc_gain2_db/20)`: the DC gain is `g*g2` and the form approaches
  the 93A one well above `f_lf`. `CtleSetting(dc_gain_db, fz, fp1, fp2,
  dc_gain2_db=None, f_lf=None)` holds one setting and its `spectrum(f)`.
- `dfe_taps=n` applies an ideal DFE: the phase-0 post-cursors 1..n
  (`dfe_weights`) times the decided bits are removed over the whole window.
  `dfe_limit=L` (one number, or one per tap, each >= 0; b_max in IEEE 802.3
  Annex 93A) caps each weight: `w_k = clip(c_k, -L_k c_0, +L_k c_0)` with
  `c_0` the phase-0 main cursor, and what is not cancelled stays as ISI.
  The default `None` is the unlimited DFE; a limit of 0 equals no DFE. Every
  eye and `search_equalization` take it (the search applies one number to
  every tap count).
- `aggressors=[Aggressor(pulse, bits, offset=0, amplitude=1.)]` adds
  synchronous crosstalk: the aggressor's pulse at the victim's observation (on
  the same grid, for example from `terminated_transfer` with the aggressor's
  drive), its own repeating bits aligned bit for bit, and a whole-sample edge
  offset.
- `AsyncAggressor(pulse, bits, start=0., amplitude=1.)` is an aggressor at
  its own bit rate: its pulse is on its own `TimeGrid`. The statistical eye
  treats its phase as uniform: the aggressor's samples split into one cursor
  set per sample in its UI, and its ISI distribution is the average over
  those sets, the same at every victim phase. The worst case adds the largest
  set's absolute sum at every phase. The bit eye runs its bits freely from
  `start` [s] and evaluates its exactly superposed waveform at the victim
  sample times by linear interpolation; the interpolation error is second
  order in the aggressor's samples per UI (3.5e-3, 9.0e-4, 2.3e-4 at 8, 16,
  32 for a 0.2 V aggressor).
- Both take `timing_jitter=None` or `(rj, dj, sj)` [UI]: the lane's timing
  relative to the victim's sampling clock, constant over one pulse span and
  independent of the victim's and the other lanes' jitter. Only the
  statistical eyes use it. For an `Aggressor`, at every victim phase its ISI
  distribution is the mixture, over the same kernel as `rj`/`dj`/`sj`
  (integer sample shifts), of its distributions with `offset + shift`; with
  noise 0 and a dual Dirac this equals the closed form exactly. For an
  `AsyncAggressor` it has no effect: the phase is already uniform. The bit
  eye and peak distortion ignore it. Jitter of each transmitted edge of an
  aggressor is a saved-document option of the edge-jitter eye
  ([aggressor jitter](eye_document.md#aggressor-jitter)).

## Equalization search

`search_equalization(make_pulse, ctle_dc_gains_db=..., ffe=[(taps, main), ...], objective=...)`
evaluates every combination of CTLE DC gain (outer loop, in the given order;
`make_pulse(gain)` returns the received pulse before FFE) and FFE setting
(inner loop) and returns all candidates and the best index. `objective` is
`'peak-distortion'` (worst-case height) or `'statistical'` (height at the
target BER, with `statistical=` holding the statistical-eye keywords); for
PAM4 the smallest of the three eyes counts. The first of equal heights wins,
so the result is deterministic. At most `MAX_SEARCH_CANDIDATES = 256`
candidates; the time budget is checked before each one. On the exact RC
pulse, FFE taps `[1, -x]` give `2(1-a) - 2|a-x|` and the search returns
`x = a`.

Instead of `ctle_dc_gains_db`, `ctle=[CtleSetting(...), ...]` searches whole
CTLE settings (zero, poles, either form); `make_pulse(setting)` then receives
each one, and every candidate carries it as `ctle`. `dfe_tap_counts=[n, ...]`
searches ideal DFE tap counts instead of the fixed `dfe_taps`; candidates
carry `dfe_taps`. The loops run CTLE (outer), FFE, then DFE tap count
(inner), each in the given order, and the first of equal heights still wins.
The 256-candidate limit counts the product of all lists; an empty list, a
tap count above `post_cursors` and both `ctle` and `ctle_dc_gains_db` are
refused before any pulse is built. On the exact RC pulse, `n` ideal DFE taps
give `2((1-a) - a^(n+1))`, so the count search returns the largest `n`.

## Limits and budget

`samples_per_ui <= 64`, at most `2**20` bits, `MAX_POST_CURSORS = 1000`
post-cursors and `MAX_VOLTAGE_BINS = 1024` bins; larger inputs raise
`ValueError`. `max_seconds` (default 30) and an optional `should_stop()`
callable are checked between bit blocks and statistical phases; either
raises `EyeCancelled`.

## Result types

`prbs`, `cursors`, `tx_ffe`, `ctle_spectrum`, `bit_eye`, `peak_distortion`,
`statistical_eye` and `EyeMask` are exported from `sipi`; the PAM4 functions, crosstalk
lanes, transmitted-edge jitter and the equalization search stay in `sipi.eye_diagram`
(see the eye document's [Status](eye_document.md#status)). `cursors` returns a `Cursors`
(`values[phase, lag]`), `bit_eye` a `BitEye` (histogram, `metrics`, `dfe_weights`),
`peak_distortion` a `PeakDistortion` and `statistical_eye` a `StatisticalEye`. An
`EyeMetrics` holds the per-phase heights in V with the best phase, height (V) and width
(UI); a `MaskResult` holds a mask's violations and margin in V.

## Example

```python
import numpy as np
from sipi import rlgc_network
from sipi import (TimeGrid, terminated_transfer, gaussian_limit, pulse_response,
                  prbs, tx_ffe, ctle_spectrum, cursors, bit_eye, peak_distortion,
                  statistical_eye)

grid = TimeGrid.from_bit_rate(10e9, samples_per_ui=32, window_ui=128)
f = grid.frequency
line = rlgc_network(f, R=[[20.]], L=[[250e-9]], G=[[2e-3]], C=[[100e-12]],
                    length=0.3, z_ref=50.)
h = terminated_transfer(line, drive={'near:1': 1.}, observe={'far:1': 1.})
spectrum = h.transfer*gaussian_limit(f, 30e-12).spectrum
spectrum = spectrum*ctle_spectrum(f, dc_gain_db=-3., fz=2e9, fp1=8e9, fp2=20e9)
pulse = tx_ffe(pulse_response(grid, spectrum), [1., -0.1], main=0)
table = cursors(pulse, post_cursors=8)        # values[phase, lag], phase 0 at row 32
assert table.values[32, list(table.lags).index(0)] == pulse.values[table.peak]

eye = bit_eye(pulse, prbs(15), amplitude=0.5, dfe_taps=2)
worst = peak_distortion(pulse, amplitude=0.5, dfe_taps=2)
stat = statistical_eye(pulse, amplitude=0.5, dfe_taps=2, noise_sigma=2e-3,
                       rj=0.01, dj=0.05, target_ber=1e-12)
print(eye.metrics.height, eye.metrics.width)      # about 0.745 V, 0.70 UI
print(worst.metrics.height, stat.height, stat.width)  # 0.745 V, 0.63 V, 0.50 UI
assert worst.metrics.height <= eye.metrics.height
```

## Validation

`tests/sipi/test_eye_diagram.py`; gates are set from errors measured on this
implementation with margin.

| Check | Reference | Measured | Gate |
|---|---|---|---|
| PRBS 7, 9, 11, 15 | bit-by-bit LFSR, period, balance | exact | exact |
| RC worst height (tau 0.25, 0.4 UI), PDA and PRBS15 bit eye | `2(1-2a)`, `a = exp(-T/tau)` | 1.6e-15 | 1e-12 |
| RC eye width, tau 0.4 UI | root of `h0 - sum abs(h_k)` (0.965740) | 7.6e-5 (32/UI), 1.8e-5 (64/UI) | 2e-4, 5e-5 |
| Statistical eye vs all 2^K patterns, noise 0.05 V | exact enumeration, BER > 1e-15 | 0.0024-0.0034 in log10 BER | 0.01 |
| No ISI, 0.05 V cursor, 0.01 V noise | `BER(0) = Q(5)` | equal | 1e-12 relative |
| Noiseless statistical eye | peak distortion | width equal, height within 2 bins | |
| Dual-Dirac and sinusoidal jitter | width shrinks by the jitter span | exact | 1e-15 |
| Jitter kernel | mean 0, variance `rj^2 + 1/(12 spui^2)` | 1.2e-12 relative | 1e-9 |
| FFE `[1, -a]` on RC | phase-0 post-cursors 0, height `2(1-a)` | 4e-18 | 1e-15 |
| Ideal DFE, 1-3 taps | `2(1-a-a^(n+1))` | 6.7e-16 | 1e-12 |
| DFE limit on RC, n = 0..5, L = 0, 0.01, 0.05, 1 | `2((1-a) - (1-a) sum max(a^k - L, 0) - a^(n+1))` | 2.2e-16 | 1e-14 |
| DFE limit vs independent clipping of the cursor table | peak-distortion height, best phase, weights | equal | 1e-12 relative, exact |
| CTLE zero on the RC pole | `1/(1+jf/fp)^2`; pulse 2nd order in samples/UI | 2.5e-16; 8.8e-5 at 64/UI | 1e-15; 2e-4 |
| Crosstalk, scaled victim pulse | `2(1-2a-b)`; one-UI offset = pattern delayed one bit | 1e-12 gates | |
| 2^20 bits, 32 samples/UI | traced peak memory | 21 MB, 1.8 s | 64 MB |
| PAM4 without ISI, equal and RLM 0.9 levels | `[Q(..)+Q(..)]/8` at every threshold voltage; total `0.75 Q(d/2 sigma)` | 0 relative; 1e-14 | 1e-12 |
| PAM4 RC worst case, equal and unequal levels | `(L(i+1)-L(i))(1-a) - 2a`; DFE `2/3(1-a) - 2a^(n+1)` | exact | 1e-14 |
| PAM4 PRBS15 bit eye, noiseless statistical eye | worst case | 4.1e-7 above; width equal, height within one bin | 1e-6 |
| NRZ results after the multi-level refactor | previous implementation | bit-identical | exact |
| Edge jitter, none | circular pulse sum; cursor bit eye | 2.4e-15; 2.8e-15 | 1e-13 |
| Exact edge jitter, RJ 0.02 UI | closed-form Gaussian steps | 3.3e-14 | 1e-12 |
| Constant edge jitter 2 samples | 2-sample shift | 2.4e-15 | 1e-13 |
| Linear vs exact edge jitter, RJ 0.005-0.05 UI | ratio bands | 1.7-16.6 % | per-RJ bands |
| Async aggressor bit eye, rate 0.77 and 1.31 | closed-form Gaussian boxes at victim times | 5.2e-11, 4.3e-13 | 1e-9 |
| Async statistical eye | enumeration averaged over aggressor phases | 0.0046 in log10 BER | 0.01 |
| Async worst case | 2 x largest phase-set absolute sum | 1e-14 relative | 1e-14 |
| Mask violations and margin, RC | independent direct sum of the exact pulse | exact count; 1e-12 | exact; 1e-12 |
| Statistical vs bit mask margin, noiseless | worst-case traces | within one voltage bin | one bin |
| FFE search `[1, -x]` on RC | `2(1-a) - 2abs(a-x)`, best `x = a` | 1e-14 | 1e-14 |
| CTLE gain x FFE search, statistical | brute-force statistical eyes | identical | exact |
| CTLE setting x FFE x DFE count search | brute-force peak distortion | identical | exact |
| DFE count search on RC | `2((1-a) - a^(n+1))`, best the largest `n` | 0 | 1e-14 |
| second CTLE form | 93A form at `dc_gain2_db = 0`; hand formula | 2.2e-16; 1.5e-16 | 1e-15; 1e-14 |

An independent prototype measured 0.9657 vs 0.9658 UI for the RC width,
0.004 for the enumeration comparison and 36 MB streamed against 1.8 GB
unblocked for 2^20 bits. No third-party library is used at runtime.

[Saved eye analysis](eye_document.md) · [Time-domain engine](eye_engine.md) · [Terminations](termination.md)
