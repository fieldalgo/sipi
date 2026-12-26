# COM estimate for one NRZ channel (experimental)

[한국어](../../locales/ko/pages/packages/sipi/com_estimate.md) · [Bit and statistical eyes](eye_diagram.md) · [Time-domain engine](eye_engine.md)

`sipi.com_estimate` computes a channel operating margin **estimate** in the
style of IEEE 802.3 Clause 93 / Annex 93A (100GBASE-KR4) for one differential
thru. It has no crosstalk, no package model and no transmitter or receiver
die model. The Python API is **experimental** and is not exported from the
`sipi` namespace. It is called an estimate because it was written from public
descriptions of the method and compared with one reference implementation on
a few channels. It has not been checked against the standard's text. The
comparison below includes the cases that do not agree.

## Use

`com_estimate(frequency, sdd21, parameters)` takes the differential
insertion loss SDD21 (V/V, complex) on increasing frequencies above 0 Hz.
`ComParameters()` holds the Clause 93 parameter table. The defaults search
13 CTLE settings × 155 transmitter FFE settings, which takes a few seconds.
The example below uses a smaller search.

```python
import numpy as np
from sipi import rlgc_network
from sipi.com_estimate import ComParameters, com_estimate

f = np.round(np.arange(5, 4001)*1e7)                    # 0.05-40 GHz, 10 MHz step
L = np.array([[300e-9, 30e-9], [30e-9, 300e-9]])
C = np.array([[120e-12, -10e-12], [-10e-12, 120e-12]])
r = np.hypot(5., 1.72e-3*np.sqrt(f))                    # DC plus skin-effect resistance
R = np.array([[[x, .1*x], [.1*x, x]] for x in r])
G = np.array([2*np.pi*fi*.015*C for fi in f])          # loss tangent 0.015
net = rlgc_network(f, R=R, L=L, G=G, C=C, length=.3, names=['p', 'n']).mixed_mode()
sdd21 = net.s[:, 1, 0]

small = ComParameters(window_ui=512, pre_ui=32, ctle_dc_gains_db=(-8., -4., 0.),
                      tx_pre_values=(-.1, 0.), tx_post_values=(-.2, -.1, 0.))
result = com_estimate(f, sdd21, small)
print(f'COM {result.com_db:.2f} dB, FOM {result.fom_db:.2f} dB, '
      f'g_DC {result.ctle_dc_gain_db:g} dB, FFE {result.tx_ffe}')
assert result.com_db > 0
```

`result` also holds A_s (`signal`) and A_ni (`interference`) in volts, and the
noise terms `sigma_tx`, `sigma_isi`, `sigma_n`, `sigma_jitter_rj` and
`sigma_jitter_dd`. It also holds the DFE taps, the sampling point
(`sample_index`, and `sample_offset_ui` from the pulse peak) and the
equalized pulse. `notes` carries the resampling notes of
[`resample_transfer`](eye_engine.md), such as DC extrapolation.

## Method

1. SDD21 is resampled onto a periodic grid of `window_ui` UI at M = 32
   samples per UI. DC is extrapolated and the transfer is zero above the last
   data frequency (`band_taper` 0).
2. The receiver filter H_r is a 4th-order Butterworth at f_r = 0.75 f_b
   (`rx_filter_spectrum`, |H_r|² = 1/(1 + (f/f_r)⁸)). It multiplies SDD21
   together with the Annex 93A CTLE (`ctle_spectrum`, reused unchanged from
   the eye module).
3. The pulse for amplitude A_v is the impulse response summed over M
   consecutive samples, a one-UI box on the sample grid.
   `eye_engine.pulse_response` uses the continuous rectangle instead, which
   is half a sample later. On the reference comparison that half sample
   moved h(+1) by about 4%.
4. The transmitter FFE grid is c(0) = 1 − |c(−1)| − |c(1)| ≥ 0.62 (`tx_ffe_grid`).
5. The sampling point t_s follows the modified Mueller-Muller rule
   h(t_s − T) = h(t_s + T) − b(1)h(t_s). Of the two samples on either side
   of the sign change within one UI of the peak, it takes the one closer to
   zero.
6. The DFE has N_b = 14 taps: b(n) = clip(h(n)/h(0), ±b_max(n)) (`dfe_weights`).
7. FOM = 10 log10(A_s²/(σ_TX² + σ_ISI² + σ_J² + σ_N²)), where:
   - A_s = h(t_s);
   - σ_TX = A_s·10^(−SNR_TX/20);
   - σ_J² = (σ_RJ² + A_DD²)·Σh′(n)², with h′ the central-difference slope
     in V/UI;
   - σ_N² = η₀∫₀^Nyquist |H_r H_CTLE|² df (`rx_noise_sigma`).

   The search keeps the highest FOM.
8. COM is computed for that setting only: COM = 20 log10(A_s/A_ni). A_ni
   (`interference_amplitude`) is the level whose lower-tail probability is
   DER₀. The distribution behind it has two parts:
   - the residual ISI and a two-point dual-Dirac term ±A_DD·h′(n) per
     cursor, binned to `voltage_step` and convolved (`interference_pmf`);
   - Gaussian noise with variance σ_TX² + σ_N² + σ_RJ²·Σh′(n)².

   The mixture tail is solved by bracketing.

| Parameter (Clause 93) | `ComParameters` field | Default |
|---|---|---|
| f_b | `bit_rate` | 25.78125e9 Bd |
| M | `samples_per_ui` | 32 |
| DER₀ | `der0` | 1e-5 |
| A_v | `amplitude` | 0.4 V |
| SNR_TX | `snr_tx_db` | 27 dB |
| η₀ | `eta0` | 5.2e-17 V²/Hz (5.2e-8 V²/GHz) |
| σ_RJ, A_DD | `sigma_rj`, `a_dd` | 0.01 UI, 0.05 UI |
| f_r/f_b | `rx_filter_ratio` | 0.75 |
| g_DC | `ctle_dc_gains_db` | −12 to 0 dB, step 1 |
| f_z, f_p1, f_p2 | `ctle_fz`, `ctle_fp1`, `ctle_fp2` | f_b/4, f_b/4, f_b |
| c(−1), c(1), c(0) min | `tx_pre_values`, `tx_post_values`, `tx_main_min` | −0.18:0.02:0, −0.38:0.02:0, 0.62 |
| N_b, b_max(n) | `dfe_bmax` | 14 taps of 1 |

## Checks

The component checks were registered before the implementation in sipi-lab
`notes/com-estimate-2026-12-26/registration.md` and run in
`tests/sipi/test_com_estimate.py`.

| Check | Result |
|---|---|
| H_r | \|H_r(f_r)\|² = 1/2 to 1e-12; ∫\|H_r\|² df = π f_r/(8 sin(π/8)) to 1e-6 |
| CTLE | the eye module's `ctle_spectrum`, bit identical |
| TX FFE grid | 155 settings, the hand count Σ_{i=0}^{9}(20 − i) |
| DFE | clip exact |
| ISI PDF | equal to 2^K enumeration (K ≤ 10 terms) to 1e-12 |
| A_ni | Gaussian only: σ·Q⁻¹(DER₀) to 1e-9 relative; dual-Dirac only: Σ\|a_k\| to 1e-9 V |
| σ_N | H_r only: √(η₀ π f_r/(8 sin(π/8))) to 1e-6 |

**Reference comparison.** The reference is SiCoPR 1.3.2 (BSD-3-Clause), run
as a black box with its default 4p18p0 emulation, a zero-length package and
the same workbook and Touchstone files. The channels are synthetic coupled
RLGC pairs. The registered tolerances are |ΔCOM| ≤ 0.1 dB, |ΔFOM| ≤ 0.1 dB
and the same equalizer choice.

| Channel (IL at f_b/2) | COM estimate / reference | ΔCOM | ΔFOM | Same g_DC, c(−1), c(1) |
|---|---|---|---|---|
| 0.3 m (14.4 dB) | 11.040 / 11.053 dB | −0.013 ✓ | +0.025 ✓ | no: g_DC −5 vs −4 dB |
| 0.5 m (24.0 dB) | 4.004 / 4.192 dB | −0.188 ✗ | +0.618 ✗ | no: g_DC −2 vs −10 dB |
| 0.5 m mismatched (16.3 dB) | 10.516 / 10.505 dB | +0.011 ✓ | +0.013 ✓ | yes |
| 0.8 m (38.4 dB) | −3.56 dB / reference failed | — | — | — |

Two causes explain the disagreements:
- **Rejected candidates.** The reference rejects some equalizer settings by a
  rule that its documentation does not describe. On the 0.5 m channel it
  rejects every g_DC ≥ −8 dB, and on the 0.8 m channel every setting, so it
  stops without a result. Where it keeps a setting, the two FOM values agree
  within 0.003 dB. The estimate does not copy the inferred rule.
- **Sampling ties.** On the 0.3 m channel at g_DC −5 dB, the two samples
  around the sign change are close to a tie: |d| is 0.574 and 0.580 mV in the
  reference, 0.603 and 0.547 mV here. The tools pick neighbouring samples,
  and one sample at M = 32 moves FOM by 0.26 dB there.

## Limits

- NRZ only (L = 2). There is no PAM4, crosstalk (NEXT/FEXT), package, die
  termination or ERL. Clause 162 and later COM features (802.3ck g_DC_HP,
  long FFE, floating DFE) are not modelled.
- The estimate is not a compliance result. Use it to compare channels under
  the same parameters.
- The search is exhaustive over `ctle_dc_gains_db` × `tx_ffe_grid` and stops
  at `max_seconds` or when `should_stop()` returns True (`EyeCancelled`).

[Bit and statistical eyes](eye_diagram.md) · [Time-domain engine](eye_engine.md) · [Networks](network.md)
