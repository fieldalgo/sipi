# Saved eye analysis, `sipi.eye/1`

[한국어](../../locales/ko/pages/packages/sipi/eye_document.md)

`sipi.eye/1` saves one NRZ or PAM4 eye analysis: a network, its terminal drive,
observation and terminations, transmitter and receiver equalization, the time
grid and the eyes to compute. `sipi validate` and `sipi run`
([commands](cli.md)), `normalize_saved`/`execute_saved` and
`SavedExecutionRequest` accept it like every other saved schema. The document
calls the [time-domain engine](eye_engine.md) and the
[bit and statistical eyes](eye_diagram.md); those Python functions stay
experimental and are not exported from `sipi`, while this document path is
the supported way to save and run an eye.

## Fields

Every field is explicit in the canonical form (`null` switches an optional
stage off). JSON names carry units; the Python column shows the SI argument
of the experimental function each field becomes.

| Section | JSON field | Meaning, unit | Python argument |
|---|---|---|---|
| `network` | a `sipi.circuit/1` network object | `rlgc`, `touchstone`, `lumped-network`, `transmission-line`, `volume-line`, `network-transform`, `network-assembly`, including the newer nested versions; single-ended ports | `LineNetwork` |
| `signal` | `bit_rate_bps` | bit rate [bit/s]; one bit per UI | `unit_interval = 1/bit_rate_bps` |
| | `modulation` | `"nrz"` or `"pam4"` | NRZ or PAM4 functions |
| | `pam4` | PAM4 only (absent for NRZ): `{"inner_level"}` in (0, 1), 1/3 equally spaced; aggressors use the same modulation | `inner_level` |
| | `samples_per_ui` | 2..64 | `samples_per_ui` |
| | `pattern` | `{"kind": "prbs", "order": 7..31, "bits": null or count}` or `{"kind": "bits", "bits": "0110..."}`, at most 2^20 bits | `prbs(order, bits)` |
| | `swing_v` | peak-to-peak source EMF [V]; symbols are `+-swing_v/2` | `amplitude = swing_v/2` |
| `link` | `drive`, `observe` | real EMF and voltage weights by port name | `drive`, `observe` |
| | `terminations_ohms` | every port, finite passive [ohm]; also the source impedance | `terminations` |
| | `aggressors` | `[{"name", "drive", "pattern", "offset_ui", "swing_v"}]`; offset a whole number of samples | `Aggressor(pulse, bits, offset, swing_v/2)` |
| | aggressor `bit_rate_bps` | optional, absent unless used: the aggressor's own rate; it then runs asynchronously from `offset_ui` (any real, victim UI), on a grid with the victim's samples per UI and the same window and pre-window duration | `AsyncAggressor` |
| | aggressor `edge_jitter` | optional, absent unless used: `{"rj_ui", "dj_ui", "sj_ui", "sj_frequency_hz", "seed"}` as `tx.edge_jitter`, in the aggressor's UI and bit rate; needs `tx.edge_jitter`; each lane its own seed; one draw, so compare seeds ([aggressor jitter](#aggressor-jitter)) | `edge_jitter_waveform` |
| | aggressor `timing_jitter` | optional, absent unless used: `{"rj_ui", "dj_ui", "sj_ui"}`, each 0..1 [UI]; needs `statistical_eye` ([aggressor jitter](#aggressor-jitter)) | `Aggressor(..., timing_jitter=(rj, dj, sj))` |
| `tx` | `model` | `"builtin"` | |
| | `rise` | `{"kind": "gaussian", "t20_80_s"}` [s] | `gaussian_limit(f, t20_80)` |
| | `ffe` | `null` or `{"taps": [...], "main"}` (1..64 taps) | `tx_ffe` |
| | `edge_jitter` | optional, absent unless used: `{"rj_ui", "dj_ui", "sj_ui", "sj_frequency_hz", "seed"}` | `edge_jitter_waveform` |
| `rx` | `ctle` | `null` or `{"dc_gain_db", "fz_hz", "fp1_hz", "fp2_hz"}`; optional `"dc_gain2_db"` and `"f_lf_hz"` (both or neither) add the low-frequency pole-zero pair | `ctle_spectrum` |
| | `dfe` | `null` or `{"taps": n, "phase": "main-cursor"}`; weights are the post-cursors at the main cursor phase. Optional `"limit"`: one number or `taps` numbers (>= 0), each weight's cap relative to the main cursor (b_max); with a `dfe_taps` search list it must be one number | `dfe_taps`, `dfe_limit` |
| `time_domain` | `window_ui`, `pre_ui` | transform period and the part before t = 0 [UI] | `TimeGrid` |
| | `post_cursors` | 0..1000 used post-cursors | `post_cursors` |
| | `dc` | `"given"` when the data have 0 Hz, `"extrapolate"` when not, `"model"` to evaluate the nested model at 0 Hz ([choosing `dc`](#choosing-dc)) | `dc` |
| | `band_taper` | raised-cosine fraction of the data band, [0, 1) | `band_taper` |
| | `causality`, `passivity` | `"report"` only; nothing is repaired | |
| `analysis` | `bit_eye` | `null` or `{"voltage_bins": 2..1024, "block_bits"}` | `bit_eye` |
| | `statistical_eye` | `null` or `{"target_ber", "noise_sigma_v", "rj_ui", "dj_ui", "sj_ui", "voltage_bins", "isi_oversample"}` | `statistical_eye` |
| | `mask` | optional, absent unless used: `{"shape": {"kind": "hexagon", "width_ui", "height_v", "flat_ui"} or {"kind": "polygon", "points": [[ui, v], ...]}, "centre_ui"}`; applied to every requested eye | `EyeMask`, `mask_centre_ui` |
| | `equalization_search` | optional, absent unless used: `{"ctle_dc_gain_db": [..] or null, "ffe": [{"taps", "main"}, ...] or null, "objective": "peak-distortion" or "statistical"}`; a gain list needs `rx.ctle`, the statistical objective needs `statistical_eye`, at most 256 candidates; aggressors are re-equalized with each candidate (every lane shares the CTLE and FFE), so crosstalk is part of the objective. Optional lists `"ctle_dc_gain2_db"`, `"ctle_fz_hz"`, `"ctle_fp1_hz"`, `"ctle_fp2_hz"` (each needs `rx.ctle`; the first needs its second form) search the CTLE as a grid with the gain list (loop order: gain, gain2, fz, fp1, fp2, then FFE), and `"dfe_taps"` (counts 0..`post_cursors`, innermost loop) searches the DFE; the 256 limit counts the product of all lists. The best setting replaces the CTLE, FFE and DFE for every eye | `search_equalization` |
| `budgets` | `max_waveform_samples` | at most 2^25; `bits*samples_per_ui` and `window_ui*samples_per_ui` must fit | |
| | `max_seconds` | (0, 3600]; measured from the start of the analysis (extraction included), checked between bit blocks and statistical phases | `max_seconds` |

## Validation and budgets

Parsing never meshes or solves fields. It rejects duplicate keys,
non-finite numbers, unknown or missing fields, booleans used as numbers,
unknown ports, a `dc` mode that disagrees with the data, aggressor offsets
that are not whole samples and DFE taps beyond `post_cursors`. It checks the
waveform-sample budget and the limits of the eye functions before any
calculation. In common execution a field-extraction network
(`transmission-line`, `volume-line`, transforms, assemblies) also needs its
frequency count within `max_evaluations` before any mesh. The canonical form
(sorted keys, two-space indent, numbers as floats) round-trips byte for byte.

`max_seconds` stops a run between bit blocks or statistical phases. The
execution then has `status: "failed"` and `error.type: "EyeCancelled"`, and
`sipi run` exits with code 1.

## Transmitted-edge jitter

With `tx.edge_jitter` the run also builds the received waveform of one whole
pattern period with every edge moved exactly (spectral phase per edge) and
reports `edge_jitter_eye`. Edge k into symbol k moves by
`rj_ui*z_k + dj_ui/2*s_k + sj_ui*sin(2 pi sj_frequency_hz k/bit_rate_bps)` UI,
where `z_k` are `numpy.random.default_rng(seed).standard_normal(n)` and then
`s_k = 2*rng.integers(0, 2, n) - 1` from the same generator: the same seed
gives the same eye. FFE is applied to the symbol levels and the DFE weights
are those of the other eyes. A synchronous aggressor is superposed exactly on
the same pattern-period grid (its symbol count must divide the victim's, so
that one victim period is a steady state); a free-running one (`bit_rate_bps`)
is evaluated at the victim sample times as in the bit eye. An aggressor moves
its own edges only with its `edge_jitter` ([aggressor jitter](#aggressor-jitter)).
The cost is
(symbols) x (symbols x samples_per_ui / 2) exponentials, limited to 2^30
before work (PRBS7 to PRBS11 fit; PRBS15 does not).

This is different from the statistical eye's `rj_ui`/`dj_ui`/`sj_ui`,
which move the receiver's sampling instant: every sample of the waveform
moves together, so the BER map is averaged over phase shifts. Edge jitter
moves each transmitted transition separately, so the channel filters it
and its effect depends on the pattern and the pulse shape. Without jitter the
edge-jitter eye equals the bit eye when `window_ui` equals the pattern
length.

## Aggressor jitter

An aggressor can carry the same two kinds of jitter as the victim, each used by
one eye. Each lane's jitter is independent of the victim's and of every other
lane's; jitter shared between lanes (a common clock) is not modelled.

- `edge_jitter` moves the aggressor's own transmitted edges in
  `edge_jitter_eye`, drawn exactly as the victim's from
  `numpy.random.default_rng(seed)`, in the aggressor's UI and with its bit
  rate. A synchronous aggressor's edges move by their spectral phase on the
  shared pattern-period grid. A free-running aggressor's waveform is the sum of
  its step responses at the moved edges, interpolated linearly on its own grid
  at the victim sample times; its draws are taken in order from the earliest
  transition that can reach the victim period. Equal seeds on two lanes (the
  victim included) would draw identical jitter, so they are rejected. Without
  `tx.edge_jitter` there is no `edge_jitter_eye`, so the field is rejected;
  all-zero `tx.edge_jitter` gives a jitter-free victim.
  `edge_jitter_eye` is one draw over one pattern period. With a free-running
  aggressor, whose transitions already fall all over the victim's UI, its
  jitter can open or close the measured eye depending on the seed. Over 30
  seeds at RJ 0.05 UI, an NRZ height moved by -10 to +15 mV and went down in
  16 of them. Compare several seeds, and do not read one height as a bound.
  Averaged over seeds, the jitter slightly smooths the aggressor's crosstalk,
  so the mean height can rise a little (about 1 to 2 mV in a PAM4 example at
  RJ 0.15 UI), well below the scatter between seeds.
- `timing_jitter` is the lane's timing relative to the victim's sampling clock,
  constant over one pulse span: the low-frequency part of its transmitter
  jitter. The statistical eye uses it with the same kernel as its own
  `rj_ui`/`dj_ui`/`sj_ui` (integer sample shifts): at every victim phase, a
  synchronous aggressor's ISI distribution is the kernel-weighted mixture of
  its distributions with its offset moved by each shift. A free-running
  aggressor's phase is already uniform over its UI, so its `timing_jitter` has
  no effect. Without `statistical_eye` the field is rejected.

The bit eye and peak distortion carry no jitter for any lane. Per-transition
(high-frequency) aggressor jitter in the statistical eye is not modelled: the
moved edges couple neighbouring symbols, and the exact distribution needs a
trellis over the previous symbol and transition shift. For each aggressor with one of
these fields, `diagnostics.notes` names the eye that uses it, or says that it
has no effect.

## Result

In Python, `EyeDocument.loads(text).analyze()` returns an `EyeResult` that keeps every
stage (network, grid, pulse, cursors, eyes); its `to_dict()` is the `result` below.
`EyeDocument`, `EyeResult` and `EyeCancelled` are exported from `sipi`.

`result` holds:

- `grid`: `unit_interval_s`, `dt_s`, `samples_per_ui`, `window_ui`, `pre_ui`, `nyquist_hz`;
- `diagnostics`: `passivity_max_sigma`, `reciprocity_max`, `dc_value`,
  `dc_method`, `fitted_delay_s`, `data_band_hz`, `nyquist_hz`,
  `band_edge_fraction`, `precursor_energy_fraction`, `precursor_area_fraction`,
  `window_tail_energy_fraction`, `terminal_condition_max`, `max_abs_scd21` and
  `max_abs_sdc21` (for a four-port pair named `near:a, near:b, far:a, far:b`,
  otherwise `null`), `corrections_applied` (always empty: nothing is repaired),
  `notes` and `warnings`;
- `pulse`: `time_s`, `response_v_per_v` (after FFE), `main_cursor_index` and
  the main-phase `cursors`;
- `peak_distortion`, `bit_eye` (with `histogram` and `voltage_edges_v`) and
  `statistical_eye` (with the `ber` map over `phase_ui` x `voltage_v`), each
  with per-phase heights or the BER map, best phase, height [V], width [UI]
  and the DFE weights used [V]; `aggressors` lists their names.
- For PAM4, `peak_distortion` and `bit_eye` hold `eyes` (lower, middle,
  upper, each with the NRZ metric fields), the bit eye adds `symbols` and
  `levels_v`, and `statistical_eye` holds `ber[eye][phase][voltage]` (each
  threshold's Gray-coded bit error rate), `eyes` with best phase, height and
  width at `target_ber`, and `levels_v`. NRZ documents and results are
  unchanged.
- With `analysis.equalization_search`, `equalization_search` lists every
  candidate (`ctle_dc_gain_db`, `ffe_taps`, `ffe_main`, `height_v`,
  `width_ui`) in evaluation order and the `best` index, whose setting the
  other eyes used; the saved input keeps its original values. A search over
  zero, poles or the second form adds each candidate's whole `ctle`, a DFE
  search its `dfe_taps`.
- With `analysis.mask`, `bit_eye` and `statistical_eye` gain `mask` (NRZ)
  or `masks` (PAM4): `centre_phase_ui`, `centre_v`, `violations` (`null` for
  the statistical eye), `margin_v` and `passed`.
- With `tx.edge_jitter`, `edge_jitter_eye` holds `eyes` (one for NRZ, three
  for PAM4, each with the metric fields), `symbols`, `rms_jitter_ui`,
  `peak_jitter_ui` and `method: "exact-edge-phase"`; otherwise it is absent.

`band_edge_fraction` is the shaped transfer's magnitude where the band taper
starts, relative to its maximum. Above 1e-3 a warning says the band edge
rings through the window: a 30 ps Gaussian cut at 20 GHz left 0.16-0.18 and
1.5e-8 of the energy in the window tail, against 5e-25 for the same pair on
the grid and 8.8e-7 with data to 50 GHz.

With `dc: "extrapolate"`, data whose first frequency f0 exceeds 0.02 of the
symbol rate (`EXTRAPOLATED_BAND_WARNING`) add a warning that [0, f0] is
extrapolated, not measured, and that bandpass data cannot represent a
baseband channel. Nothing else in the result changes. The threshold and its
measurements are on the [engine page](eye_engine.md).

## Choosing `dc`

- `"model"` for a model network: the nested model is evaluated at 0 Hz as
  well (one more frequency, counted in `max_evaluations`) and that sample is
  used as given. Available for `rlgc`, `lumped-network`, `volume-line`
  (current diffusion with an exact DC branch: finite-thickness DC
  resistance and DC inductance), transmission lines with a `perfect`
  conductor, ideal junctions, and transformations or assemblies of those.
  Anything else is refused before any calculation, with the path and the
  reason. A list that already starts at 0 Hz gives the same result as
  `"given"`.
- `"given"` for data with a 0 Hz sample.
- `"extrapolate"` for measured data without 0 Hz. DC comes from an even fit
  of the first two samples' real part (see the
  [engine](eye_engine.md)); notes say when it is unreliable or clipped.

Surface-impedance conductors (`surface`, `surface-boundaries`,
`surface-faces`, any roughness) have no DC: Rs grows as sqrt(f) from 0 and
the internal inductance as 1/sqrt(f) without bound, and the skin-depth check
already refuses 35 um copper below about 90 MHz. Such lines are refused by
`"model"`; with `"extrapolate"` a note names the alternatives. When a
time-domain result needs an exact DC, use a `volume-line` of the same cross
section or data with a 0 Hz sample. A DC model for surface conductors
(bridging 0 Hz to the skin-effect region) is a possible follow-up, not part
of this release.

Measured on the coupled microstrip of the real-input table as a
`volume-line` (traces 0.12 mm, gap 0.15 mm, 35 um copper, tan(delta) 0,
1.5 mm box, 5 cm; metal mesh 1.4 um, so the band stops at 1 GHz), 500 Mb/s,
1.2 ns rise, 128-UI window; TDR of the differential near port:

| Data | `dc` | Eye DC transfer | Eye precursor area | TDR final value | Run time |
|---|---|---|---|---|---|
| 40 MHz..1 GHz, 25 freq. | extrapolate | 0.498086 (-8.9e-4) | 2.2e-4 | 0.00384 (+1.8e-3) | 46 s |
| | model | 0.498976 | 1.8e-4 | 0.00205 | 45 s |
| 100 MHz..1 GHz, 10 freq. | extrapolate | 0.496998 (-2.0e-3), unreliable-DC note | 5.2e-5 | 0.00607 (+4.0e-3) | 25 s |
| | model | 0.498976 | 5.6e-4 | 0.00205 | 25 s |

The model's DC does not depend on where the data start; the extrapolated
DC reflection was 1.9 and 3 times the true one. The extra 0 Hz solve cost
about 1.4 s (one diffusion and one capacitance solve), within run-to-run
noise here. `"model"` does not remove the precursor warning: the remaining
precursor comes from linear interpolation across the first data interval,
and on the 100 MHz data the exact DC joined to 100 MHz by a straight line
raised it (5.2e-5 to 5.6e-4). Sample densely near DC as well when the
low-frequency response changes quickly.

## Example

```python
import json
import numpy as np
from sipi.eye_document import EyeDocument
from sipi.execution import execute_saved

network = dict(kind='rlgc', frequency_hz=(np.arange(1, 1001)*50e6).tolist(),
               R=[[8., 1.], [1., 8.]], L=[[300e-9, 60e-9], [60e-9, 300e-9]],
               G=[[1e-3, -1e-4], [-1e-4, 1e-3]], C=[[110e-12, -20e-12], [-20e-12, 110e-12]],
               length_m=0.1, reference_ohms=50., names=['p', 'n'])
doc = EyeDocument(network,
    signal=dict(bit_rate_bps=10e9, modulation='nrz', samples_per_ui=16,
                pattern=dict(kind='prbs', order=9, bits=None), swing_v=0.8),
    link=dict(drive={'near:p': 0.5, 'near:n': -0.5}, observe={'far:p': 1., 'far:n': -1.},
              terminations_ohms={'near:p': 50., 'near:n': 50., 'far:p': 50., 'far:n': 50.},
              aggressors=[]),
    tx=dict(model='builtin', rise=dict(kind='gaussian', t20_80_s=30e-12), ffe=None),
    rx=dict(ctle=dict(dc_gain_db=-3., fz_hz=2e9, fp1_hz=8e9, fp2_hz=20e9),
            dfe=dict(taps=2, phase='main-cursor')),
    time_domain=dict(window_ui=64, pre_ui=4, post_cursors=50, dc='extrapolate',
                     band_taper=0.1, causality='report', passivity='report'),
    analysis=dict(bit_eye=dict(voltage_bins=128, block_bits=4096),
                  statistical_eye=dict(target_ber=1e-12, noise_sigma_v=1e-3, rj_ui=0.01,
                                       dj_ui=0.05, sj_ui=0., voltage_bins=256,
                                       isi_oversample=16)),
    budgets=dict(max_waveform_samples=2**20, max_seconds=30.))
text = doc.dumps()                          # canonical sipi.eye/1 JSON
output = execute_saved(text)                # the same path as `sipi run`
result = output['result']
print(output['status'], result['bit_eye']['height_v'], result['statistical_eye']['width_ui'])
# complete, about 0.628 V and 0.50 UI; result['diagnostics']['warnings'] == []
```

Write `text` to `eye.json`, then:

```sh
sipi validate eye.json --output canonical.json
sipi run eye.json --output receipt.json
```

## Validation

`tests/sipi/test_eye_document.py`: byte-identical round trips and
registration; 34 strict rejections plus duplicate keys and NaN, each before any calculation; a
`transmission-line` network validated with meshing forbidden and its
frequency count rejected by `max_evaluations` before meshing; execution
results bit-identical to the same calculation written with the
experimental functions, with and without an aggressor; mode conversion
reported only for a named pair; the band-edge warning; the request receipt,
`sipi run`/`validate` and the time budget. Every registry-wide test (CLI
validation, requests, records, projects) includes an eye document.

## Real inputs

Measured on Linux (4 cores, Python 3.13, numpy 2.5.3, scipy 1.18.1) with a
coupled microstrip (`coupled_microstrip`, 0.12 mm traces, 0.15 mm gap,
0.1 mm substrate, eps_r 3.7, 35 um copper, 5 cm), `transmission-line/8`
with panel currents, 16 Gb/s, 32 samples per UI, PRBS9, 128-UI window:

| Network | Run time | Warnings | Cause |
|---|---|---|---|
| Field line, rough Cu, tan(delta) 0.01, 32 freq. 0.2-25 GHz, 25 ps rise | 18 s | precursor 5.6e-4, tail 2.9e-7, band edge 0.083; unreliable-DC note | 25 GHz data with a 25 ps rise; 0.8 GHz spacing; constant loss tangent |
| Field line, perfect conductor, tan(delta) 0, 32 freq. from 0.05 GHz, 45 ps | 17 s | tail 2.3e-7 (precursor 8.6e-5), the coarse-spacing and unreliable-DC notes | 0.8 GHz spacing undersamples the reflection ripple |
| Same with 128 frequencies | 59 s | none (1.9e-6, 4.2e-12) | |
| Rough Cu, tan(delta) 0, 125 freq. from 0.2 GHz, 45 ps | 58 s | precursor 1.6e-4, tail 2.0e-8; unreliable-DC note | surface (sqrt f) conductor loss is not even in f near DC, so the DC fit misses it (see below) |
| SIPI-written .s4p of the line with tan(delta) 0.01 (85 kB) | 0.23 s | precursor 1.0e-4, unreliable-DC note | constant loss tangent: noncausal, correctly flagged |
| network-assembly: that .s4p + 5 cm RLGC pair | 0.45 s | none (4.1e-5, 4.8e-9) | |

Run times are from the first measurement. The diagnostics were measured
again after the change of the DC extrapolation rule (`eye_engine`): with
the earlier magnitude-linear rule the rows read precursor 7.8e-4 / tail
2.5e-7; 9.3e-5 / 2.3e-7; 5.3e-6 / 1.8e-11; 1.8e-5 / 1.4e-10 (no warning);
3.2e-4 / 1.3e-8; 3.1e-4 / 5.8e-8. The rough-copper row got worse: a
sqrt(f) resistance has no even expansion at 0 Hz, and on a closed-form
line with R = R0 + Rs sqrt(f) both rules missed DC by 1e-3 to 5e-2, the
even fit about 1.4 times more. Provide 0 Hz data (the DC resistance) for
such channels.

Field extraction dominates (about 0.47 s per frequency here); the eye itself
takes well under a second. `budgets.max_seconds` is measured from the start
of the analysis and includes extraction. Touchstone text larger than the
default `max_input_bytes` (262144) needs a larger limit (`execute_saved(...,
max_input_bytes=...)`, `sipi run --max-input-bytes`). For eye work, use
dielectric models with causal dispersion (for example Debye) rather than a
constant loss tangent, data dense enough for 4 samples per reflection
ripple, and a data band where the rise filter has decayed.

## Performance

Eye stage only (channel already resampled), the same script natively and in
Pyodide 0.29.5 on Node 22 (numpy 2.2.5, scipy 1.14.1), minimum of two runs;
peak is `tracemalloc`:

| Case | Native | Peak | Pyodide | Ratio |
|---|---|---|---|---|
| NRZ bit eye, PRBS15, 32 samples/UI, 100 post-cursors, DFE 2 | 0.049 s | 11.8 MB | 0.079 s | 1.6 |
| NRZ statistical, 300 post-cursors, 512 bins, RJ/DJ | 0.076 s | 4.7 MB | 0.143 s | 1.9 |
| PAM4 bit eye, PRBS15 (32767 symbols) | 0.049 s | 11.7 MB | 0.087 s | 1.8 |
| PAM4 statistical, 100 post-cursors, 512 bins | 0.54 s | 11.0 MB | 0.79 s | 1.5 |
| Exact edge jitter, PRBS9 (511 symbols) | 0.10 s | 42.5 MB | 0.12 s | 1.2 |
| Exact edge jitter, PRBS11 (2047 symbols) | 1.84 s | 44.2 MB | 1.83 s | 1.0 |
| Equalization search, 64 candidates, worst-case objective | 0.021 s | 0.45 MB | 0.046 s | 2.2 |
| Exact edge jitter, PRBS9, with a synchronous aggressor | 0.11 s | 42.5 MB | 0.13 s | 1.2 |
| Exact edge jitter, PRBS9, with a free-running aggressor (0.77x rate) | 0.12 s | 42.5 MB | 0.13 s | 1.1 |
| Equalization search, 64 candidates, with an aggressor | 0.11 s | 0.53 MB | 0.23 s | 2.1 |
| NRZ bit eye, PRBS15, non-convex (I-beam) mask | 0.072 s | 13.3 MB | 0.129 s | 1.8 |
| NRZ bit eye, 2^20 bits (stage-1 measurement) | 1.8 s | 21 MB | | |

The statistical cost grows with the number of non-negligible cursors and
the fine ISI grid; the edge-jitter cost with symbols squared. These numbers
come from one container and are a guide for cost tiers, not guarantees.

## Combinations

Classified as (A) exactly defined and checked against enumeration, closed
forms or an independent path, (B) needing a modelling choice, (C) beyond the
cost budget. (A) is supported; (B) and (C) are rejected before work with the
reason in the message.

| Combination | Class | Status | Check or message |
|---|---|---|---|
| `tx.edge_jitter` with synchronous aggressors | A | supported; aggressor symbols must divide the victim's | zero jitter equals the bit eye with the aggressor (1e-15 level) |
| `tx.edge_jitter` with free-running aggressors | A | supported | zero jitter equals the bit eye; with RJ, closed-form steps/boxes within 1.4e-4 V (aggressor interpolation) |
| `equalization_search` with aggressors | A | supported, aggressors re-equalized per candidate | each candidate equals a document with that setting written in, exactly |
| non-convex (simple polygon) masks | A | supported, even-odd rule | counts equal ray casting; margins to 1e-12 |
| synchronous aggressor whose symbols do not divide the victim's, with edge jitter | B | rejected | no steady state over one victim period; repeat or shorten its pattern, or give it `bit_rate_bps` |
| aggressor `timing_jitter`, synchronous | A | supported, statistical eye | equals the enumerated mixture over offset shifts; Monte Carlo within its 99.9 % interval |
| aggressor `timing_jitter`, free-running | A | accepted, no effect (phase already uniform), noted in the result | statistical eye equal bit for bit |
| aggressor `edge_jitter`, synchronous or free-running | A | supported, `edge_jitter_eye` | equals the direct composition; free-running within the step-interpolation bound of closed-form steps |
| aggressor `edge_jitter` without `tx.edge_jitter`, or `timing_jitter` without `statistical_eye` | B | rejected | no eye would use it |
| equal `edge_jitter` seeds on two lanes, jitter shared between lanes | B | rejected | the lanes would not be independent; give each its own seed |
| per-transition aggressor jitter in the statistical eye | B | not modelled | needs a trellis over the previous symbol and transition shift |
| CTLE gain search without `rx.ctle` | B | rejected | it needs fz/fp1/fp2 |
| CTLE zero, pole or DFE tap-count search | A | supported, each candidate equals a document with that setting written in, exactly | grid search, at most 256 candidates |
| DFE tap-weight limits, adaptive equalization, CDR, COM, IBIS-AMI | - | not modelled | outside this module's scope |
| statistical objective without `statistical_eye` | B | rejected | it needs noise, jitter and target BER |
| mask without any eye | B | rejected | nothing to judge |
| edge jitter over more than 2^30 edge-frequency terms (PRBS15) | C | rejected before work | use a shorter pattern |
| self-intersecting masks, masks with holes | - | rejected | one simple polygon containing the centre |

## Status

The saved `sipi.eye/1` document (`EyeDocument`, `EyeResult`, `EyeCancelled`) and the
stable functions below, with their result types, are the supported interface and are
exported from `sipi`. The other Python names (PAM4 functions, crosstalk lanes, edge
jitter, the equalization search) remain experimental in their modules; promoting them is
a separate decision.

- **Stable in behaviour and names (exported from `sipi`):** `TimeGrid` (with `from_bit_rate`),
  `terminated_transfer`, `resample_transfer` (`dc`, `band_taper`),
  `gaussian_limit`, `pulse_response`, `impulse_response`,
  `network_diagnostics`, `causality_report`, `mode_conversion`, `prbs`,
  `cursors`, `bit_eye`, `peak_distortion`, `statistical_eye`, `tx_ffe`,
  `ctle_spectrum`, `EyeMask`, and the `sipi.eye/1` field set and result
  keys.
- **Likely to change:** the warning thresholds (`PRECURSOR_AREA_WARNING`,
  `WINDOW_TAIL_WARNING`, `BAND_EDGE_WARNING`, `EXTRAPOLATED_BAND_WARNING`) as more measured channels are
  seen; `isi_oversample` default; `AsyncAggressor` bit-eye interpolation
  (linear, second order); `search_equalization`'s callable interface;
  `edge_jitter_waveform` taking jitter in UI only; the result dataclasses'
  optional fields (`mask`/`masks`).
- **Names:** the PAM4 functions keep their names, and the NRZ results read
  like them through `eyes` (one eye); `load_network` replaced `network_input`,
  which warns; `sipi.eye_diagram` holds `edge_jitter_waveform` and
  `waveform_eye`, and the old module `sipi.eye_edge_jitter` only re-exports them
  and warns. The old names go away in the release after next to ship. The
  repository's British spelling (`centre`) used by `mask_centre_ui` stays.

[Bit and statistical eyes](eye_diagram.md) · [Time-domain engine](eye_engine.md) · [Commands](cli.md)
