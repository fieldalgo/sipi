# 14. Compare FFE, CTLE and DFE settings

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/14-equalization.md)

<a id="opening-the-eye-with-ffe-ctle-and-dfe"></a>
<a id="14-opening-the-eye-with-ffe-ctle-and-dfe"></a>

[Tutorials](README.md) · Previous: [13. Compare eye margins](13-bit-and-statistical-eyes.md) ·
Next: [15. Compare NEXT and FEXT](15-crosstalk-aggressors.md)

> **Experimental.** See [tutorial 12](12-channel-pulse-response.md).

Compare five equalization choices for the same 25 Gb/s, 0.2 m channel while
holding the signal swing, receiver noise and jitter fixed. The unequalized
eye is 0.061 V high at BER 1e-12; the table below shows how FFE, CTLE and
one or two DFE taps change both height and width. The code rebuilds the
channel and pulse from [tutorial 12](12-channel-pulse-response.md).

These are chosen settings to compare, not an automatic equalizer search.
The three equalizer models act at different points:

- **TX FFE** (feed-forward equalizer) subtracts a scaled, delayed copy of each
  bit at the transmitter: `tx_ffe(pulse, taps, main)`.
- **RX CTLE** (continuous-time linear equalizer) boosts high frequencies
  relative to DC; its transfer function multiplies the channel before the
  pulse is formed: `ctle_spectrum(f, dc_gain_db=, fz=, fp1=, fp2=)`.
- **RX DFE** (decision-feedback equalizer) subtracts the post-cursor
  interference of bits already decided: `dfe_taps=n` (an ideal DFE).

```python
import numpy as np
from sipi import CrossSectionDocument, coupled_microstrip, rlgc_network
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

coarse = np.geomspace(0.1e9, 40e9, 20)   # field solves
fine = np.arange(1, 401) * 100e6         # 0.1 .. 40 GHz network samples
pair = coupled_microstrip(width=0.15e-3, gap=0.2e-3, substrate_height=0.1e-3,
                          eps_r=3.8, thickness=35e-6)
line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(pair), coarse.tolist(),
    materials={"substrate": WidebandDielectric(eps_ref=3.8, tan_delta_ref=0.01,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.2).analyze()

def on_fine(matrix):
    return np.stack([[np.interp(fine, coarse, matrix[:, i, j]) for j in range(2)]
                     for i in range(2)]).transpose(2, 0, 1)

network = rlgc_network(fine, R=on_fine(line.R), L=on_fine(line.L), G=on_fine(line.G),
                       C=on_fine(line.C), length=0.2, z_ref=50., names=["p", "n"])
```

```python
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer,
                             gaussian_limit, pulse_response)

grid = TimeGrid(unit_interval=40e-12, samples_per_ui=16, window_ui=256, pre_ui=8)
differential = dict(drive={"near:p": 0.5, "near:n": -0.5},
                    observe={"far:p": 1., "far:n": -1.})
transfer = terminated_transfer(network, **differential)
channel = resample_transfer(transfer.frequency, transfer.transfer, grid,
                            dc="extrapolate").transfer
tx_edge = gaussian_limit(grid.frequency, 24e-12).spectrum
pulse = pulse_response(grid, channel * tx_edge)
```

```python
from sipi.eye_diagram import statistical_eye, tx_ffe, ctle_spectrum

def opening(p, dfe_taps=0):
    stat = statistical_eye(p, amplitude=0.4, noise_sigma=2e-3, rj=0.01, dj=0.05,
                           dfe_taps=dfe_taps, voltage_bins=256)
    return f"height {stat.height:.3f} V, width {stat.width:.3f} UI"

ffe = tx_ffe(pulse, [1., -0.2], main=0)
ctle = ctle_spectrum(grid.frequency, dc_gain_db=-3., fz=4e9, fp1=25e9, fp2=50e9)
ctle_pulse = pulse_response(grid, channel * tx_edge * ctle)
print("no equalization:  ", opening(pulse))
print("TX FFE [1, -0.2]: ", opening(ffe))
print("RX CTLE:          ", opening(ctle_pulse))
print("CTLE + 1-tap DFE: ", opening(ctle_pulse, dfe_taps=1))
print("CTLE + 2-tap DFE: ", opening(ctle_pulse, dfe_taps=2))
```

| Equalization | Height | Width |
|---|---|---|
| none | 0.061 V | 0.375 UI |
| TX FFE [1, −0.2] | 0.126 V | 0.625 UI |
| RX CTLE (−3 dB DC, zero 4 GHz, poles 25 and 50 GHz) | 0.191 V | 0.500 UI |
| CTLE + 1-tap DFE | 0.235 V | 0.562 UI |
| CTLE + 2-tap DFE | 0.252 V | 0.562 UI |

The CTLE does most of the work on this channel and the DFE adds a little
more, with diminishing returns per tap. The settings are a reasonable start,
not an optimum; SIPI does not adapt or optimize equalizer settings, so sweep
them yourself and [save the chosen settings for another run](16-saved-eye-documents.md).
The DFE here is ideal: it assumes correct decisions and has no error
propagation.
