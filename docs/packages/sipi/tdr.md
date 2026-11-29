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
- Data are interpolated linearly in frequency; for samples spaced Δf the
  response at time t is scaled by roughly 1 − (π·t·Δf)²/3, so dense data are
  needed for long times.
- A proposed follow-up, not implemented: layer peeling to remove multiple
  reflections, and a loss-compensated profile.

## Checked against closed forms

Tests compare: a matched line (Z(t) = Z0 within 1e-9 Ω); a 50→75 Ω step
(ρ = 0.2 within 1e-9, arrival at twice the one-way delay within 1e-14 s, the
reflected edge keeping the incident 20–80 % rise); a series L and a shunt C
(ρ(t) equals the Gaussian-smoothed exponential exp(σ²/2τ² − t/τ)·Φ(t/σ − σ/τ),
τ = L/2Z0 or Z0C/2, within 5e-5 at dt = 0.5 ps with second-order convergence;
a slower edge lowers the peak); a coupled pair (Zdiff = 90 Ω and Zcomm = 30 Ω
plateaus, Sdd21 arrival at the line delay); the multiple-reflection levels of a
short section and its resolution with a 10 ps and a 200 ps edge; and TDT of a
matched line (50 % at the delay, final value 1).
