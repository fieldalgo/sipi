# TDR/TDT and impedance profiles (experimental)

[한국어](../../locales/ko/pages/packages/sipi/tdr.md) · [Eye analysis time-domain engine](eye_engine.md) · [Network connection](connection.md)

`sipi.tdr` gives the step responses an SI engineer usually looks at first when
S-parameters arrive: the reflection ρ(t) at a port with its impedance profile
Z(t) = Zref·(1 + ρ)/(1 − ρ) (TDR), and the transmitted step (TDT), including
differential and common-mode entries.

```python
import numpy as np
from sipi import rlgc_network
from sipi.connection import cascade_networks
from sipi.tdr import tdr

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
  `dc` (`given` needs a 0 Hz sample, `extrapolate` needs data without one)
  and `band_taper` in [0, 1).
- `distance`: `null`, or exactly one of `velocity_m_per_s` and `eps_eff`.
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
- A proposed follow-up, not implemented: layer peeling to remove multiple
  reflections, and a loss-compensated profile.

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
