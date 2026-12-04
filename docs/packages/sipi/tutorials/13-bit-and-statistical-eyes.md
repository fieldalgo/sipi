# 13. Compare bit and statistical eye margins

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/13-bit-and-statistical-eyes.md)

<a id="bit-and-statistical-eyes"></a>
<a id="13-bit-and-statistical-eyes"></a>

[Tutorials](README.md) · Previous: [12. Check the channel pulse](12-channel-pulse-response.md) ·
Next: [14. Compare equalizer settings](14-equalization.md)

> **Experimental.** The eye functions are in `sipi.eye_diagram` and are not
> exported from `sipi`; see [tutorial 12](12-channel-pulse-response.md).

Use the same channel to answer three different questions: how much opening a
repeating PRBS9 pattern leaves, how much the worst bit sequence leaves, and
how much remains at a target BER after adding receiver noise and jitter.
You will obtain eye height, width and a BER map over sampling phase and
decision threshold.

The channel and pulse from [tutorial 12](12-channel-pulse-response.md) are
repeated below so this page runs on its own. That tutorial explains the
frequency grid and pulse diagnostics; [tutorial 16](16-saved-eye-documents.md)
shows how to retain the inputs and results as a saved calculation.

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

## Bit eye and worst case

A bit eye adds up the pulse for every bit of a repeating pattern and measures
the opening: the gap between the lowest received "1" and the highest received
"0", at the best sampling phase. Peak distortion gives the worst case over
every possible bit sequence:

```python
from sipi.eye_diagram import prbs, bit_eye, peak_distortion, statistical_eye

swing = dict(amplitude=0.4)              # +-0.4 V source EMF: 0.8 V peak to peak
bits = prbs(9)
eye = bit_eye(pulse, bits, **swing)
worst = peak_distortion(pulse, **swing)
print(f"PRBS9 bit eye: height {eye.metrics.height:.3f} V, width {eye.metrics.width:.2f} UI")
print(f"worst case (peak distortion): height {worst.metrics.height:.3f} V")
```

The PRBS9 eye is 0.102 V high and 0.77 UI wide; the worst case, 0.086 V, is
lower because PRBS9 does not contain the most damaging sequence. Both are
noiseless.

## Statistical eye and BER contours

A statistical eye treats the bits as random and adds receiver noise and
sampling-clock jitter: 2 mV rms noise, 0.01 UI rms random jitter and 0.05 UI
peak-to-peak deterministic jitter. It returns a bit-error-rate map over
sampling phase and decision threshold, and the height and width of the region
where the BER stays below a target:

```python
for target in (1e-6, 1e-12):
    stat = statistical_eye(pulse, **swing, noise_sigma=2e-3, rj=0.01, dj=0.05,
                           target_ber=target, voltage_bins=256)
    print(f"BER {target:.0e}: height {stat.height:.3f} V, width {stat.width:.3f} UI")
print("BER map:", stat.ber.shape, "(phases x voltage thresholds)")
best = stat.ber[list(stat.phase).index(stat.best_phase)]
print(f"BER at 0 V, best phase: {best[np.argmin(abs(stat.voltage))]:.1e}")
```

| Target BER | Height | Width |
|---|---|---|
| 1e-6 | 0.081 V | 0.500 UI |
| 1e-12 | 0.061 V | 0.375 UI |

A lower target BER needs more margin, so the eye shrinks. `stat.ber` is the
full map (32 phases × 256 thresholds here). Contours at 1e-6, 1e-9 and 1e-12
show the statistical eye opening in phase and voltage. A horizontal bathtub
curve is a different view: BER versus phase at a fixed decision threshold;
a vertical bathtub curve shows BER versus threshold at a fixed phase.
Widths here come in steps of 1/16 UI because the grid has 16 samples per UI.

Noise sigma and jitter are inputs you choose for your receiver; the eye says
nothing about them by itself. The full contract, including PAM4 maps and
transmitted-edge jitter, is in [bit and statistical eyes](../eye_diagram.md).
