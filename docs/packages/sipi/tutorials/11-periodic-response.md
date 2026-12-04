# 11. Calculate a clock waveform and its delay

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/11-periodic-response.md)

<a id="periodic-time-response"></a>
<a id="11-periodic-time-response"></a>

[Tutorials](README.md) · Previous: [10. Connect channel parts](10-cascading-a-channel.md) ·
Next: [12. Check the channel pulse](12-channel-pulse-response.md)

Send a 100 MHz clock through a 0.3 m microstrip and calculate the received
voltage, edge rounding and delay. The example builds the line's S-parameters
and the clock samples, then checks the received crossing against the line's
propagation delay; `response` also contains current and voltage at every port.

`periodic_response` evaluates the repeating signal represented by those
samples. It uses DC and every harmonic up to the chosen highest frequency,
without interpolation, extrapolation or windowing. The result is exact for
that sampled network and signal; the highest harmonic still limits the
waveform detail. This clock workflow can be used independently of the eye
analysis in the later tutorials.

## Sample the line at the harmonics

A 100 MHz clock (10 ns period) with harmonics up to 5 GHz needs samples at
0, 0.1, 0.2, …, 5 GHz. The line model gives the samples from 0.1 GHz up. The
surface-loss model does not apply at DC, so the DC sample is supplied by hand
here: the trace's DC resistance, no dielectric conductance, and L and C taken
from the lowest harmonic. That is a modelling choice you make and should state:

```python
import numpy as np
from sipi import CrossSectionDocument, microstrip, rlgc_network, periodic_response
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

fundamental = 100e6
harmonics = fundamental * np.arange(1, 51)
line = DefaultPanelTransmissionLineDocument(
    CrossSectionDocument(microstrip(width=0.35e-3, substrate_height=0.2e-3,
                                    eps_r=4.3, thickness=35e-6)),
    harmonics.tolist(),
    materials={"substrate": WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.3)
ac = line.analyze()
r_dc = 1 / (5.8e7 * 0.35e-3 * 35e-6)  # trace only, ohm/m
frequency = np.concatenate([[0.0], harmonics])
network = rlgc_network(frequency,
    R=np.concatenate([[[[r_dc]]], ac.R]), L=np.concatenate([ac.L[:1], ac.L]),
    G=np.concatenate([[[[0.0]]], ac.G]), C=np.concatenate([ac.C[:1], ac.C]),
    length=0.3, z_ref=50)
```

## Drive it with a clock

One period is sampled at `N = 2F − 1` points, where F is the number of
frequency samples. The inputs are incident power waves; a matched 50 Ω source
with open-circuit voltage v(t) sends `a = v / (2 √50)`:

```python
count = 2 * len(frequency) - 1
phase = np.arange(count) / count
source = np.clip(np.minimum(phase, 0.5 - phase) / 0.03 + 0.5, 0, 1)
incident = np.zeros((count, 2))
incident[:, 0] = source / (2 * np.sqrt(50))
response = periodic_response(network, incident)
far = response.voltage[:, 1]

def crossing(wave, level):
    i = np.argmax((wave[:-1] < level) & (wave[1:] >= level))
    return (i + (level - wave[i]) / (wave[i + 1] - wave[i])) * response.dt

delay = crossing(far, 0.25) - crossing(source / 2, 0.25)
print(f"dt {response.dt * 1e12:.0f} ps, far-end high {far.max():.3f} V, delay {delay * 1e9:.2f} ns")
assert abs(delay - 0.3 * np.sqrt(ac.L[10, 0, 0] * ac.C[10, 0, 0])) < response.dt
```

The source is a 0/1 V trapezoid, so the matched near end sees 0.5 V and the
far end, terminated in 50 Ω, a delayed and slightly rounded copy. The 50 %
crossing arrives 1.79 ns later, the line's delay `length · √(LC)`.
`response.voltage` and `response.current` hold every port; `response.time`
gives the sample times.

Limits to keep in mind: the response is that of the periodic signal, not of a
single edge; the shortest feature is limited by the highest harmonic; and the
ports here are matched. For sources and loads other than the reference
impedance use [periodic terminations](../periodic_termination.md); the full
contract is in [periodic response](../periodic.md).
