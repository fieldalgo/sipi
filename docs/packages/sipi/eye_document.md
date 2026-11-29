# Saved eye analysis, `sipi.eye/1`

[한국어](../../locales/ko/pages/packages/sipi/eye_document.md)

`sipi.eye/1` saves one NRZ eye analysis: a network, its terminal drive,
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
| `tx` | `model` | `"builtin"` | |
| | `rise` | `{"kind": "gaussian", "t20_80_s"}` [s] | `gaussian_limit(f, t20_80)` |
| | `ffe` | `null` or `{"taps": [...], "main"}` (1..64 taps) | `tx_ffe` |
| | `edge_jitter` | optional, absent unless used: `{"rj_ui", "dj_ui", "sj_ui", "sj_frequency_hz", "seed"}` | `edge_jitter_waveform` |
| `rx` | `ctle` | `null` or `{"dc_gain_db", "fz_hz", "fp1_hz", "fp2_hz"}` | `ctle_spectrum` |
| | `dfe` | `null` or `{"taps": n, "phase": "main-cursor"}`; weights are the post-cursors at the main cursor phase | `dfe_taps` |
| `time_domain` | `window_ui`, `pre_ui` | transform period and the part before t = 0 [UI] | `TimeGrid` |
| | `post_cursors` | 0..1000 used post-cursors | `post_cursors` |
| | `dc` | `"given"` when the data have 0 Hz, `"extrapolate"` when not | `dc` |
| | `band_taper` | raised-cosine fraction of the data band, [0, 1) | `band_taper` |
| | `causality`, `passivity` | `"report"` only; nothing is repaired | |
| `analysis` | `bit_eye` | `null` or `{"voltage_bins": 2..1024, "block_bits"}` | `bit_eye` |
| | `statistical_eye` | `null` or `{"target_ber", "noise_sigma_v", "rj_ui", "dj_ui", "sj_ui", "voltage_bins", "isi_oversample"}` | `statistical_eye` |
| | `mask` | optional, absent unless used: `{"shape": {"kind": "hexagon", "width_ui", "height_v", "flat_ui"} or {"kind": "polygon", "points": [[ui, v], ...]}, "centre_ui"}`; applied to every requested eye | `EyeMask`, `mask_centre_ui` |
| | `equalization_search` | optional, absent unless used: `{"ctle_dc_gain_db": [..] or null, "ffe": [{"taps", "main"}, ...] or null, "objective": "peak-distortion" or "statistical"}`; a gain list needs `rx.ctle`, the statistical objective needs `statistical_eye`, at most 256 candidates, no aggressors yet. The best setting replaces the CTLE gain and FFE for every eye | `search_equalization` |
| `budgets` | `max_waveform_samples` | at most 2^25; `bits*samples_per_ui` and `window_ui*samples_per_ui` must fit | |
| | `max_seconds` | (0, 3600]; checked between bit blocks and statistical phases | `max_seconds` |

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
gives the same eye. FFE is applied to the symbol levels, the DFE weights are
those of the other eyes, and aggressors are not yet allowed. The cost is
(symbols) x (symbols x samples_per_ui / 2) exponentials, limited to 2^30
before work (PRBS7 to PRBS11 fit; PRBS15 does not).

This is different from the statistical eye's `rj_ui`/`dj_ui`/`sj_ui`,
which move the receiver's sampling instant: every sample of the waveform
moves together, so the BER map is averaged over phase shifts. Edge jitter
moves each transmitted transition separately, so the channel filters it
and its effect depends on the pattern and the pulse shape. Without jitter the
edge-jitter eye equals the bit eye when `window_ui` equals the pattern
length.

## Result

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
  other eyes used; the saved input keeps its original values.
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

[Bit and statistical eyes](eye_diagram.md) · [Time-domain engine](eye_engine.md) · [Commands](cli.md)
