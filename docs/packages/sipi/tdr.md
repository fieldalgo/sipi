# TDR/TDT and impedance profiles

[한국어](../../locales/ko/pages/packages/sipi/tdr.md) · [Eye analysis time-domain engine](eye_engine.md) · [Network connection](connection.md)

`sipi.tdr` gives the step responses an SI engineer usually looks at first when
S-parameters arrive: the reflection ρ(t) at a port with its impedance profile
Z(t) = Zref·(1 + ρ)/(1 − ρ) (TDR), and the transmitted step (TDT), including
differential and common-mode entries.

```python
import numpy as np
from sipi import rlgc_network
from sipi.connection import cascade_networks
from sipi import tdr, tdt

v = 1.5e8                                     # m/s, for the lines below
f = np.arange(0, 100e9 + 1, 0.1e9)
def line(z0, delay):
    return rlgc_network(f, R=[[0.]], L=[[z0/v]], G=[[0.]], C=[[1/(z0*v)]], length=delay*v,
                        names=['s'])

board = cascade_networks(line(50., 0.3e-9), line(75., 1e-9), port_names=('near', 'far'))
board = board.renormalized([50., 75.])        # far end matched
profile = tdr(board, 'near', t20_80=20e-12, dt=1e-12, duration=4e-9, velocity=v)
late = profile.time > 1e-9
assert np.allclose(profile.impedance[late & (profile.time < 2e-9)], 75.0)
assert any(note.startswith('Z(t) is a first-order') for note in profile.notes)
through = tdt(board, 'near', 'far', t20_80=20e-12, dt=1e-12, duration=4e-9, velocity=v)
# The transmitted power-wave step across the 50/75 ohm junction is 2 sqrt(50*75)/125.
assert np.allclose(through.values[through.time > 2e-9], 2*np.sqrt(50*75)/125)
```

## Inputs

- `tdr(network, port, *, t20_80, dt, duration, pre_time=0, dc='given',
  mixed_mode=False, band_taper=0.1, velocity=None, eps_eff=None)` and
  `tdt(network, input_port, output_port, ...)` take a `LineNetwork`: an RLGC
  or extracted line network, a Touchstone file read with `loads_touchstone`, a
  cascade or assembly result.
- The incident step comes from a source matched to the port reference and has
  a Gaussian 20–80 % rise `t20_80`. `dt` and `duration` set the uniform time
  grid and `pre_time` of it lies before t = 0, which is the 50 % point of the
  incident step at the port.
- `mixed_mode=True` converts a four-port near+, near−, far+, far− network with
  `LineNetwork.mixed_mode` first; ports are then `d_near`, `d_far`, `c_near`,
  `c_far`, and the reference is 2·Zref (differential) or Zref/2 (common), so a
  differential profile reads Zdiff directly.
- Distance is given only when you pass `velocity` [m/s] or `eps_eff`
  (v = c/√εeff): x = v·t/2 for TDR and v·t for TDT. Nothing is estimated.

## Saved document `sipi.tdr/1`

`TdrDocument` (`sipi.tdr_document`) saves one TDR or TDT so it can be
validated, run and reopened like `sipi.eye/1`: `sipi validate`, `sipi run`
and `SavedExecutionRequest` accept it, and the receipt holds the result.
In Python, `TdrDocument.loads(text).analyze()` returns a `TdrResult` (the evaluated network
and the `StepResponse`) whose `to_dict()` is that result. `TdrDocument`, `TdrResult` and
`TdrCancelled` are exported from `sipi`.

```python
import json
import numpy as np
from sipi.execution import execute_saved
from sipi.tdr_document import TdrDocument

v = 1.5e8
line = dict(kind='rlgc', frequency_hz=(np.arange(0, 401)*0.1e9).tolist(), length_m=0.15,
            reference_ohms=50.0, names=['s'], R=[[0.]], L=[[60/v]], G=[[0.]], C=[[1/(60*v)]])
doc = TdrDocument(line,
    measurement=dict(kind='tdr', basis='single-ended', port='near:s'),
    rise=dict(kind='gaussian', t20_80_s=30e-12),
    # duration = 1/(data spacing) = 10 ns, so the response does not wrap around
    time_domain=dict(dt_s=2e-12, duration_s=10e-9, pre_time_s=0.2e-9, dc='given', band_taper=0.1),
    distance=dict(velocity_m_per_s=v),
    budgets=dict(max_waveform_samples=2**16, max_seconds=30.0))
result = execute_saved(doc.dumps())['result']
assert result['model'] == 'first-order-reflection'
assert abs(result['impedance_ohms'][300] - 60.0) < 1e-6        # t = 0.4 ns, inside the 60 ohm line
```

- `network`: a `sipi.circuit/1` network object, as in `sipi.eye/1` (RLGC,
  Touchstone, lumped, line extraction, transforms, assemblies). Field
  extraction frequencies count against `max_evaluations`, checked first.
- `measurement`: `kind` `tdr` with `port`, or `tdt` with `input_port` and
  `output_port`; `basis` `single-ended` or `mixed-mode` (then the network
  must have four ports and the ports are `d_near`, `d_far`, `c_near`, `c_far`).
- `rise`: `kind` `gaussian` and `t20_80_s`.
- `time_domain`: `dt_s`, `duration_s`, `pre_time_s` (< duration),
  `dc` (`given` needs a 0 Hz sample, `extrapolate` needs data without one,
  `model` evaluates the nested model at 0 Hz; see [choosing `dc`](eye_document.md#choosing-dc))
  and `band_taper` in [0, 1).
- `distance`: `null`, or exactly one of `velocity_m_per_s` and `eps_eff`.
- `layer_peeling` (optional, TDR only): `{"peel_until_s": t}` adds
  `peeled_impedance_ohms`; the layer count is checked before calculation.
  Documents without it keep their bytes.
- `budgets`: `max_waveform_samples` (the time-grid sample count must fit) and
  `max_seconds`; running out gives a failed receipt with `TdrCancelled`.

All fields are explicit, unknown fields and other schema versions are
refused before any calculation, and the canonical text reopens byte for byte.
The result has `time_s`, `values` (ρ or the transmitted step),
`impedance_ohms` (TDR), `distance_m` (or null), `reference_ohms`,
`data_band_hz` and `notes`; `model` is `first-order-reflection` or
`transmitted-step`. When a reflection has (near) zero net area, as for a line
without a DC reflection, the precursor area check is replaced by a note with
the precursor energy fraction.

## How it is computed

Nothing new is transformed here: the eye engine's `resample_transfer` moves
the S entry onto the grid (DC `given` from a 0 Hz sample or `extrapolate`d,
raised-cosine taper of the top `band_taper` of the data band, zero above it,
notes about wraparound), `gaussian_limit` applies the rise, `impulse_response`
gives the discrete impulse weights and `causality_report` checks them. The
step is the trapezoidal running sum of the weights (half of each sample's
weight lies after it), which is second order in `dt`. Passivity warnings from
`network_diagnostics`, resampling notes and causality warnings are returned in
`notes`.

## Limits

- **Z(t) is a first-order reading.** Multiple reflections, the loss of the path
  to a discontinuity and the transmission through earlier discontinuities are
  not corrected, so Z(t) is exact only up to the first discontinuity. Behind a
  50–75–50 Ω section, for example, ρ settles to 0.008 and then 0.00032, so the
  profile shows about 50.8 Ω where the line is 50 Ω. Every TDR result carries
  this note.
- **Resolution** is set by the edge: features closer than about the rise time
  (in round-trip time) merge; a slower edge also lowers L and C peaks.
- **Window.** Make `duration` at least 1/Δf, the inverse of the data's
  frequency spacing; otherwise the response wraps around the window (a note
  says so). Measured for a 60 Ω line with 100 MHz data and a 30 ps edge: a
  4 ns window read the line 1.09 Ω low, while 10 ns (= 1/Δf) and 20 ns agreed
  within 5e-6 Ω. A coupled pair with 10 MHz data was 0.0055 Ω off with a 6 ns
  window and 4e-6 Ω with 100 ns.
- Out of scope, proposed only: a loss-compensated profile. Layer peeling
  (below) removes multiple reflections but assumes a lossless line.

## Layer peeling (lossless assumption)

`tdr(..., peel_until=t)` adds `peeled_impedance`: the profile of a lossless
line of uniform layers dt/2 long that reproduces the band-limited reflection
exactly, found layer by layer (Schur recursion: k = b[0]/a[0] at each
interface, waves carried across with the lossless power-wave relations, the
reflected wave advanced one sample). It removes multiple reflections and the
transmission loss through earlier steps that the first-order reading keeps.
It runs from the first sample to `peel_until`, at most 16384 layers (0.39 s
in one measurement); a |k| ≥ 1 layer stops it with a note. Every peeled result
carries the note that loss is read as impedance change.

```python
import numpy as np
from sipi import rlgc_network
from sipi.connection import cascade_networks
from sipi.tdr import tdr

v = 1.5e8
f = np.arange(0, 150e9 + 1, 0.05e9)
def line(z0, delay):
    return rlgc_network(f, R=[[0.]], L=[[z0/v]], G=[[0.]], C=[[1/(z0*v)]], length=delay*v,
                        names=['s'])

board = cascade_networks(cascade_networks(line(50., 0.2e-9), line(75., 50e-12), port_names=('a', 'b')),
                         line(50., 0.5e-9), port_names=('near', 'far'))
r = tdr(board, 'near', t20_80=10e-12, dt=1e-12, duration=20e-9, peel_until=1.2e-9)
behind = (r.time > 0.53e-9) & (r.time < 0.57e-9)
print(r.impedance[behind].mean(), r.peeled_impedance[behind].mean())   # about 50.8 and 50.0
```

Measured on synthetic lossless and lossy lines (`tests/sipi/test_tdr.py`
fixes these with about three times margin):

| Case | First-order Z(t) error | Peeled error |
|---|---|---|
| Behind a 50–75–50 Ω section (100 ps round trip), 10 ps edge | 0.806 Ω | 0.006 Ω |
| Further behind it (0.75–1.1 ns) | 1.3e-3 Ω | 7.6e-5 Ω |
| Four steps 65/40/80/55 Ω, 0.3 ns each, 10 ps edge | up to 5.28 Ω | ≤ 0.0035 Ω |
| Same, 20 ps edge | up to 5.28 Ω | 0.002, 0.015, 0.20, 0.24 Ω (grows along the line) |

The peeled profile is that of the edge-smoothed line, so its bias grows with
the rise time and with the number of steps crossed.

**Loss.** On a lossy 75 Ω line both readings drift by about +R·Δx (series
loss) and −G·Z0²·Δx (shunt loss) over the distance Δx travelled; peeling does
not remove it:

| Loss of the 75 Ω line | Drift over 0.12 m, peeled | Small-loss estimate |
|---|---|---|
| R = 10 Ω/m | +1.20 Ω | +1.20 Ω |
| R = 40 Ω/m | +4.80 Ω | +4.80 Ω |
| G = 2 mS/m | −1.32 Ω | −1.35 Ω |

**Noise.** Complex Gaussian noise added to each S11 sample, behind the
section above (0.75–1.1 ns):

| Noise per sample | 10 ps edge: first-order / peeled | 40 ps edge: first-order / peeled |
|---|---|---|
| 0 | 0.0013 / 0.00008 Ω | 0.0018 / 0.0017 Ω |
| 1e-5 | 0.0015 / 0.0003 Ω | 0.0020 / 0.0015 Ω |
| 1e-4 | 0.0041 / 0.0041 Ω | 0.0035 / 0.0041 Ω |
| 1e-3 | 0.018 / 0.019 Ω | 0.0053 / 0.0058 Ω |

Within 1.2 ns, peeling did not amplify this noise beyond the first-order
reading; a slower edge averages more of it.

**Resolution.** Peeling does not sharpen the edge. Largest Z of a 75 Ω
section (20 ps edge):

| Section round trip / rise | 0.25 | 0.5 | 1 | 2 | 4 |
|---|---|---|---|---|---|
| Peeled max Z | 53.6 Ω | 57.2 Ω | 63.8 Ω | 72.1 Ω | 74.95 Ω |
| First-order max Z | 53.6 Ω | 57.2 Ω | 63.8 Ω | 72.2 Ω | 74.98 Ω |

## Checked against closed forms

Tests compare: a matched line (Z(t) = Z0 within 1e-9 Ω); a 50→75 Ω step
(ρ = 0.2 within 1e-9, arrival at twice the one-way delay within 1e-14 s, the
reflected edge keeping the incident 20–80 % rise); a series L and a shunt C
(ρ(t) equals the Gaussian-smoothed exponential exp(σ²/2τ² − t/τ)·Φ(t/σ − σ/τ),
τ = L/2Z0 or Z0C/2, within 5e-5 at dt = 0.5 ps with second-order convergence;
a slower edge lowers the peak); a coupled pair (Zdiff = 90 Ω and Zcomm = 30 Ω
plateaus within 1e-5 Ω, Sdd21 arrival at the line delay); the window rule above; the multiple-reflection levels of a
short section and its resolution with a 10 ps and a 200 ps edge; and TDT of a
matched line (50 % at the delay, final value 1).

## Independent comparison with scikit-rf

`tests/sipi/test_tdr_crosscheck.py` compares the step responses with
scikit-rf 2.2.0 (`Network.step_response`, BSD-3-Clause, a test-only
dependency) under matched conditions: uniform data from 0 Hz (100 MHz to
19.9 GHz), a window of 1/(data spacing) = 10 ns so the grid frequencies are the
data samples, no band taper and no scikit-rf window, the same Gaussian rise
multiplied into the S data on both sides, the same sample count n = 10000 and
`pre_time` = half the window so both integrations start at −n/2·dt.

| Case | Raw max difference, 20 ps / 60 ps edge | After the start convention |
|---|---|---|
| Matched 50 Ω line S11 | 9.1e-20 / 1.7e-19 | ≤ 4e-31 |
| 60 Ω line S11 | 1.05e-6 / 6.9e-11 | ≤ 2.6e-16 |
| 50–75–50 Ω section S11 | 4.7e-7 / 3.1e-11 | ≤ 5.0e-16 |
| 60 Ω line S21 (TDT) | 1.16e-5 / 2.5e-9 | ≤ 4.0e-15 |
| Coupled pair Sdd11 | 6.0e-7 / 3.9e-11 | ≤ 1.2e-16 |

Conventions that differ and are accounted for:

- **Start of the integral.** scikit-rf's step is `cumulative_trapezoid` in
  sample units, which subtracts half of the first sample; ours does not, so
  ours equals scikit-rf's plus y[0]/2. That is the whole raw difference
  (larger with the 20 ps edge, whose band edge at 20 GHz rings to the window
  start). The test checks the raw difference equals |y[0]|/2 and that the
  remainder is below 1e-13.
- **Time labels.** For even n, scikit-rf labels samples from −n/2·dt to
  +n/2·dt with n points, a spacing n/(n−1) times dt (1.0001 here); samples are
  compared by index.
- **Mixed mode.** scikit-rf 2.2.0 `se2gmm(p=2)` pairs ports (1, 2) and (3, 4)
  and orders d1, d2, c1, c2, the same as `LineNetwork.mixed_mode` for
  near+, near−, far+, far−; S agrees within 4.4e-16 and the references are
  100/100/25/25 Ω.
- **Missing DC.** Not part of the matched comparison. The eye engine fits
  the real part of the first two delay-removed samples by a + b f^2
  ([details](eye_engine.md)); for the 60 Ω line without its 0 Hz sample
  (data from 0.1 GHz, a fifth of its 0.5 GHz reflection ripple) that gave a
  DC reflection of 0.0303 (true 0; the earlier magnitude-linear rule 0.0425;
  scikit-rf's linear `extrapolate_to_dc` 4.6e-4), which shifts the whole
  step by about 0.0303. No two-sample rule recovers DC from data this
  coarse: samples 2-3 give a DC 0.133 away, and a note says the
  extrapolation is unreliable. Provide a 0 Hz sample for TDR.


## Status

The saved `sipi.tdr/1` document (`TdrDocument`, `TdrResult`, `TdrCancelled`) and the
functions `tdr`, `tdt` with their `StepResponse` are the supported interface and are
exported from `sipi`.

- **Stable in behaviour and names:** `tdr(network, port, ...)` and
  `tdt(network, input_port, output_port, ...)` with `t20_80`, `dt`, `duration`, `pre_time`,
  `dc`, `mixed_mode`, `band_taper`, `velocity` and `eps_eff`; the first-order impedance
  reading Z = Zref (1 + rho)/(1 - rho); time zero at the incident 50 % point; and the
  `sipi.tdr/1` field set and result keys.
- **Likely to change:** `peel_until` and `peeled_impedance` (lossless uniform layers only,
  at most `MAX_PEEL_LAYERS`); the wording of `FIRST_ORDER_NOTE`, `PEELING_NOTE` and the other
  notes; `StepResponse.entry` and `notes` as plain tuples.
- **Not modelled:** loss correction of the path to a discontinuity, and multiple
  reflections in the first-order profile; a distance without a given velocity or
  effective permittivity.
