# COM estimate for one NRZ channel (experimental)

[한국어](../../locales/ko/pages/packages/sipi/com_estimate.md) · [Bit and statistical eyes](eye_diagram.md) · [Time-domain engine](eye_engine.md)

`sipi.com_estimate` computes a channel operating margin **estimate** in the
style of IEEE 802.3 Clause 93 / Annex 93A (100GBASE-KR4) for one differential
thru, optionally with the Annex 93A transmitter and receiver packages and
die terminations, and with NEXT and FEXT crosstalk aggressors. The Python API is **experimental** and is not exported from the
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

## Package model

`Package()` holds the Clause 93 package values from the public COM Quick
Guide:
- die and ball capacitances C_d 2.5e-13 F and C_p 1.8e-13 F per pad;
- die termination R_d 55 Ω, with reference R_0 50 Ω;
- the package line: length z_p (`length_mm`, 12 mm by default), Z_c 78.2 Ω,
  and γ₀, a₁, a₂, τ = 0, 1.734e-3, 1.455e-4, 6.141e-3 in the table units.

Values are (TX, RX) pairs or one value for both. A package needs the
channel's full differential two-port S, [[SDD11, SDD12], [SDD21, SDD22]] with
reference 2R_0, instead of SDD21 alone.

```python
from dataclasses import replace
from sipi.com_estimate import Package

s = net.s[:, :2, :2]                                    # [[SDD11, SDD12], [SDD21, SDD22]]
packaged = com_estimate(f, s, replace(small, package=Package(length_mm=30.)))
print(f'with 30 mm packages: COM {packaged.com_db:.2f} dB')
assert packaged.com_db < result.com_db
```

The package chain is built by `package_transfer`:
- From each die outward: R_d, shunt C_d (C/2 across the pair), the line,
  then shunt C_p. The TX package comes before the channel and the mirrored
  RX package after it.
- The line propagates with `package_gamma`:
  γ(f) = γ₀ + a₁(1 + j)√f + a₂f(1 − j(2/π) ln f) + j2πfτ, with f in GHz,
  per mm.
- The sections are cascaded as ABCD matrices in reference 2R_0.
- The die terminations give Γᵢ = (R_d,i − R_0)/(R_d,i + R_0) and
  H = S21(1 − Γ1)(1 + Γ2)/((1 − S11Γ1)(1 − S22Γ2) − S12S21Γ1Γ2), which is
  twice the load voltage per source EMF.
- Elements of value zero are left out. With R_d = R_0, H is S21, so
  `Package(c_d=0, c_p=0, length_mm=0, r_d=50)` gives the same result as
  SDD21 alone, bit for bit.

**Checks.** These were registered in sipi-lab
`notes/com-extension-2026-12-27/registration-package.md` and run in
`tests/sipi/test_com_estimate.py`:
- the shunt C against the Annex 93A per-pad form, and losslessness;
- a lossless matched line, and a zero-length line;
- Re γ against γ₀ + a₁√f + a₂f;
- the cascade against an independent scattering-matrix cascade;
- the termination closed forms;
- the package switched off, against the result without a package.

All pass to 1e-12 or exactly.

**Reference comparison.** The reference is SiCoPR 1.3.2 with the same
package values and z_p of 12 and 30 mm. Its reported package length, Z_c,
C_d and R_d matched the settings.

| Channel, z_p | COM estimate / reference | ΔCOM | ΔFOM | Same g_DC, c(−1), c(1) |
|---|---|---|---|---|
| 0.3 m, 12 mm | 9.806 / 9.799 dB | +0.007 ✓ | +0.004 ✓ | yes |
| 0.3 m, 30 mm | 9.353 / 9.347 dB | +0.005 ✓ | +0.004 ✓ | yes |
| 0.5 m mismatched, 12 mm | 8.646 / 8.641 dB | +0.005 ✓ | +0.008 ✓ | yes |
| 0.5 m mismatched, 30 mm | 7.618 / 7.882 dB | −0.264 ✗ | +0.017 ✓ | g_DC −4 vs −10 dB (FOM 0.006 dB apart in both tools) |
| 0.5 m and 0.8 m, both z_p | reference failed | — | — | — |

- **Channel transfer:** H·H_r matches the reference's exported channel
  transfer to 3.1e-7 relative up to 40 GHz on all four comparable cases
  (registered: 1e-6).
- **Die-to-die insertion loss:** the registered comparison against
  `IL_db_die_to_die_at_Fnq` fails by 2.4 to 4.2 dB. That column is not the
  die-to-die |H| this package chain gives. |H| at f_b/2 equals the
  reference's `VIP_to_VMP_IL_dB_at_Fnq` within 1e-4 dB.
- **COM on the mismatched channel at 30 mm:** the miss is a FOM near-tie.
  The two settings differ by 0.006 dB in FOM in both tools, but by 0.27 dB
  (here) and 0.29 dB (reference) in COM.
- **0.5 m and 0.8 m:** with packages, the reference rejects every equalizer
  setting on these channels and stops without a result.

## Crosstalk

`com_estimate(..., fext=[...], next=[...])` adds crosstalk aggressors. Each
one is the coupling to the victim's receiver, in the same form as the thru:
SDD21, or the full S when a package is used. Each coupling passes through
the same package, receiver filter and CTLE as the victim.

- **FEXT:** the aggressor uses the victim's transmitter FFE, at amplitude
  `fext_amplitude` (A_fe 0.4 V).
- **NEXT:** the aggressor has no FFE, at amplitude `next_amplitude`
  (A_ne 0.6 V).
- **Phase:** for each aggressor, `crosstalk_phase` takes the sample phase
  whose UI-spaced samples have the largest sum of squares.
- **FOM:** those samples add σ_XT² = Σh² to the FOM. In the search this is
  done with each phase's autocorrelation at lags of 0, 1 and 2 UI, so no
  aggressor is re-filtered per candidate.
- **COM:** the same samples add two-point terms to the A_ni distribution.

`icn` reports the integrated crosstalk noise from the couplings without
packages:

ICN² = 2Δf Σ_{f ≤ f_b} [W_ft |MDFEXT|² + W_nt |MDNEXT|²], where
W = (A²/f_b) sinc²(f/f_b)/(1 + (f/f_b)⁸)/(1 + (f/f_r)⁸).

The 8th power is `icn_order` 4.

```python
xt = com_estimate(f, sdd21, small, fext=[0.03*sdd21], next=[0.01*sdd21])
print(f'with crosstalk: COM {xt.com_db:.2f} dB, sigma_xt {xt.sigma_xt*1e3:.2f} mV, ICN {xt.icn*1e3:.2f} mV')
assert xt.com_db < result.com_db and xt.icn > 0
```

**Checks.** These were registered in sipi-lab
`notes/com-extension-2026-12-27/registration-crosstalk.md` and run in
`tests/sipi/test_com_estimate.py`:
- linearity in A_fe and A_ne;
- σ_XT closed form;
- the worst phase against an exhaustive maximum;
- the FFE quadratic form against direct filtering;
- the distribution with crosstalk terms against 2^K enumeration;
- ICN as a power sum;
- no aggressors, bit for bit.

All pass to 1e-12 or exactly.

**Reference comparison.** The reference is SiCoPR 1.3.2 with `--fext` and
`--next`. The channels are three coupled pairs with victim B, and the
aggressor counts in its log matched the files passed.

| Case | COM estimate / reference | ΔCOM | ΔFOM | ICN | Same g_DC, c(−1), c(1) |
|---|---|---|---|---|---|
| 0.3 m, FEXT A | 8.375 / 8.403 dB | −0.028 ✓ | −0.508 ✗ | −0.14% ✓ | g_DC 0 vs −1 dB |
| 0.3 m, FEXT A, C + NEXT A | 6.274 / 6.273 dB | +0.001 ✓ | −0.661 ✗ | −0.14% ✓ | g_DC 0 vs −1 dB |
| 0.5 m, FEXT A | 1.673 / 0.863 dB | +0.810 ✗ | +1.634 ✗ | −0.04% ✓ | g_DC −1 vs −10 dB |
| 0.5 m, FEXT A, C + NEXT A | −0.343 / −1.984 dB | +1.641 ✗ | +1.963 ✗ | −0.04% ✓ | g_DC −1 vs −10 dB |
| 0.3 m, three aggressors, 12 mm packages | 5.884 / 5.874 dB | +0.010 ✓ | −0.200 ✗ | −0.14% ✓ | g_DC 0 vs −2 dB, FFE differs |

- **Coupling transfers:** the transfers through H_r match the reference
  export to 3.1e-7 (registered: 1e-6).
- **σ_XT:** at the reference's own equalizer setting, σ_XT matches its
  reported value within 0.01% for one aggressor and 0.07–0.10% for three. At
  each tool's chosen setting it differs by 3–19% (registered: 1%) because
  the settings differ.
- **0.3 m FOM:** the reference's FOM counts less crosstalk than its own
  reported σ_XT. Its FOM implies 0.88–0.96× the reported value. That moves its choice of g_DC. Its COM then agrees with
  this estimate within 0.03 dB.
- **0.5 m:** the reference again rejects every g_DC ≥ −8 dB on this channel
  (as in the comparison without crosstalk).
- **ICN:** all cases are 0.04–0.14% low (registered: 1%), consistent with a
  constant normalization difference.

## Saved document and the web app

A COM estimate is also a saved document, `sipi.com-estimate/1`
(`sipi.com_document.ComEstimateDocument`, experimental). It holds the
networks, every parameter and the time budget, so `sipi validate` and
`sipi run` give the same numbers as the Python call, and the web app's
COM estimate panel builds and runs the same document
([workbench guide](../../../workbench/COM.md)). The document calls
`com_estimate` unchanged: its result is the direct call's, number for number.

```python
import json
import numpy as np
from sipi.com_document import ComEstimateDocument, default_parameters
from sipi.execution_request import SavedExecutionRequest

line = dict(kind='rlgc', frequency_hz=[float(x) for x in np.linspace(5e7, 3e10, 61)],
            R=[[5., .5], [.5, 5.]], L=[[3e-7, 3e-8], [3e-8, 3e-7]], G=[[0., 0.], [0., 0.]],
            C=[[1.2e-10, -1e-11], [-1e-11, 1.2e-10]], length_m=.2, reference_ohms=50., names=['p', 'n'])
pairs = dict(tx=['near:p', 'near:n'], rx=['far:p', 'far:n'])
parameters = {**default_parameters(), 'window_ui': 256, 'samples_per_ui': 8, 'pre_ui': 16,
              'ctle_dc_gains_db': [-6., -3., 0.], 'tx_pre_values': [-.1, 0.],
              'tx_post_values': [-.2, 0.], 'dfe_bmax': [1., 1., 1.]}
doc = ComEstimateDocument(dict(network=line, pairs=pairs), parameters=parameters,
                          fext=[dict(name='A', network={**line, 'length_m': .05}, pairs=pairs)])
receipt = SavedExecutionRequest(doc.dumps()).run()
result = receipt['execution']['result']
print(f"COM {result['com_db']:.2f} dB, sigma_xt {result['sigma_xt_v']*1e3:.3f} mV")
assert receipt['execution']['status'] == 'complete' and result['evaluated'] == 12
```

The same text in a file runs with the CLI. A document with Touchstone
networks is usually larger than the CLI's default input limit of 256 KiB;
the error then names the flag that raises it (up to 64 MiB):

```
sipi run com.json --max-input-bytes 8388608 --output result.json
```

| Block | Field | Meaning |
|---|---|---|
| `channel` | `reference_ohms` | single-ended reference R₀ [Ω]. Every network is renormalized to it; the package's r₀ is this value |
| | `thru` | `network` and `pairs`: the victim channel |
| | `fext`, `next` | lists of `name`, `network` and `pairs`: the aggressors' couplings to the victim's receiver |
| `parameters` | see below | every `ComParameters` field, all explicit in the canonical text |
| `package` | `null` or the fields below | Annex 93A packages and die terminations |
| `budgets` | `max_seconds` | time limit of the calculation, (0, 3600] s |

A `network` is a saved Touchstone (`kind: "touchstone"`, with `text`,
`ports` and `port_names`) or RLGC (`kind: "rlgc"`) network of **four
single-ended ports** that share one reference impedance. `pairs` names the
ports: `tx: [p, n]` and `rx: [p, n]`. For an aggressor, `tx` is the
aggressor's transmitter pair and `rx` the victim's receiver pair. The
differential S is [[SDD11, SDD12], [SDD21, SDD22]] of the ports in the order
tx p, tx n, rx p, rx n (`LineNetwork.mixed_mode`, reference 2R₀). Every
aggressor must have the thru's frequencies, which must start above 0 Hz.

The `parameters` names carry their units:

| JSON name | `ComParameters` | | JSON name | `ComParameters` |
|---|---|---|---|---|
| `bit_rate_bps` | `bit_rate` | | `tx_pre_values`, `tx_post_values` | same |
| `samples_per_ui` | same | | `tx_main_min` | same |
| `der0` | same | | `dfe_bmax` | same (0–32 taps) |
| `amplitude_v` | `amplitude` | | `window_ui`, `pre_ui` | same |
| `snr_tx_db` | same | | `voltage_step_v` | `voltage_step` |
| `eta0_v2_per_hz` | `eta0` | | `band_taper` | same |
| `sigma_rj_ui`, `a_dd_ui` | `sigma_rj`, `a_dd` | | `fext_amplitude_v`, `next_amplitude_v` | `fext_amplitude`, `next_amplitude` |
| `rx_filter_ratio` | same | | `icn_order` | same |
| `ctle_dc_gains_db` | same | | `ctle_fz_hz`, `ctle_fp1_hz`, `ctle_fp2_hz` | `ctle_fz`, `ctle_fp1`, `ctle_fp2`; `null` is f_b/4, f_b/4, f_b |

`default_parameters()` and `default_package()` give the Clause 93 tables.
The `package` fields are `c_d_f`, `c_p_f`, `r_d_ohms` and `length_mm` as
[TX, RX] pairs, and `z_c_ohms`, `gamma0_per_mm`, `a1_per_mm_sqrt_ghz`,
`a2_per_mm_ghz` and `tau_ns_per_mm`.

**Size limits.** They are checked when the document is loaded, before any
calculation:

| Item | Limit |
|---|---|
| frequencies per network | 2 to 10,000, none at 0 Hz |
| frequency spacing, with aggressors | even: (largest − smallest step) / mean step at most 1e-9, the rule of `icn`; a thru alone may use any increasing grid |
| aggressors (FEXT and NEXT together) | 8 |
| equalizer settings (CTLE gains × `tx_ffe_grid`) | 4096 |
| `samples_per_ui` | 4 to 64 |
| `window_ui` | 8192; `window_ui` × `samples_per_ui` at most 262,144 |
| `voltage_step_v` | 1e-5 to 1e-2 V |
| amplitudes | 2 V |
| `max_seconds` | (0, 3600] |
| input size | `--max-input-bytes` of the CLI; 8 MiB in the web app |

A document over a limit is refused with a message that names the item and
the limit; nothing is calculated. Two refusals come from the file rather than
the channel. A Touchstone file that starts at 0 Hz is refused: drop that row
(the estimate extrapolates the DC value). With aggressors, a file whose
frequencies are written with 6 or 7 significant digits is usually refused,
because the rounding makes the steps uneven (about 3e-4 to 3e-3 of the step):
export the networks on an evenly spaced grid with full-precision frequencies. Past `max_seconds` the run stops: its
status is `failed` with the error type `EyeCancelled`, and there is no result.
On one Linux computer the defaults took about 10 s natively, and a document at
the limits (4096 settings, a 2^18-sample grid, 8 aggressors) about 41 s.

**Result.** `com_db`, `fom_db`, `signal_v`, `interference_v`, `tx_ffe`
(`pre`, `main`, `post`), `ctle_dc_gain_db`, `dfe_weights`,
`sample_offset_ui`, the noise terms `sigma_tx_v`, `sigma_isi_v`,
`sigma_n_v`, `sigma_jitter_rj_v`, `sigma_jitter_dd_v` and `sigma_xt_v`,
`icn_v`, `evaluated` and `notes`. `pulse` holds the equalized pulse from
8 UI before the sampling point to (DFE taps + 16) UI after it
(`samples_per_ui`, `first_sample` relative to the sampling point,
`values_v`). An infinite COM or FOM is `null`.

**What the number is.** Wherever it is shown, the result is an estimate,
not a compliance result. Against SiCoPR 1.3.2 on the synthetic channels of
this page, COM agreed within 0.1 dB in 8 of 12 comparisons (without
crosstalk, with packages and with crosstalk). All 4 misses were 0.5 m
channels, where the reference tool discarded equalizer settings. On 5
higher-loss cases (0.8 m without packages, and 0.5 m and 0.8 m with 12 mm and
30 mm packages) the reference gave no result, so those are unchecked. Even
where COM agrees, the chosen equalizer can differ from the one the reference
chose. The document and the web app show no pass/fail against a COM threshold.

**In the workbench.** A COM run in the web app or the installed app also
stops at the workbench's five-minute limit, whatever `max_seconds` says; the
user then sees "Calculation exceeded the five-minute limit." and no result.
`sipi run` applies `max_seconds` alone. The installed app accepts COM requests
of up to 24 MiB (other requests keep 256 KiB), so documents up to the 8 MiB
text limit open there as in the browser.

## Limits

- NRZ only (L = 2). There is no PAM4, asynchronous crosstalk or ERL. The
  package is the single-line Clause 93 form; there is no board model (z_bp)
  and no multi-segment package. Clause 162 and later COM features (802.3ck g_DC_HP,
  long FFE, floating DFE) are not modelled.
- The estimate is not a compliance result. Use it to compare channels under
  the same parameters.
- The saved document takes four-port Touchstone or RLGC networks only (no
  field extractions, no ports left over) and refuses inputs above the size
  limits above instead of running them partially.
- The search is exhaustive over `ctle_dc_gains_db` × `tx_ffe_grid` and stops
  at `max_seconds` or when `should_stop()` returns True (`EyeCancelled`).

[Bit and statistical eyes](eye_diagram.md) · [Time-domain engine](eye_engine.md) · [Networks](network.md)
