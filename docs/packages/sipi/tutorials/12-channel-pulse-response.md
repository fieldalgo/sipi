# 12. From a channel to a pulse response

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/12-channel-pulse-response.md)

[Tutorials](README.md) · Previous: [11. Periodic time response](11-periodic-response.md) ·
Next: [13. Bit and statistical eyes](13-bit-and-statistical-eyes.md)

> **Experimental.** Tutorials 12 to 18 use the eye-analysis functions in
> `sipi.eye_engine` and `sipi.eye_diagram`. They are not exported from `sipi`
> and their names can still change; the saved [`sipi.eye/1`](../eye_document.md)
> document (tutorial 16) is the supported way to keep an eye calculation.

An eye starts from the channel's response to one bit. This tutorial builds a
differential channel from a line model, terminates it, turns it into a pulse
response and reads the diagnostics that say whether that pulse can be trusted.

## The channel

A 0.2 m coupled microstrip with a causal laminate model and copper loss
([tutorial 9](09-mixed-mode-and-crosstalk.md)). An eye needs the network on a
fine, even frequency grid up to well beyond the Nyquist frequency. Field solves
at hundreds of frequencies are slow, but R, L, G and C change smoothly with
frequency, so the line is solved at 20 frequencies and its RLGC interpolated
onto a 100 MHz grid up to 40 GHz; `rlgc_network` then gives the exact
S-parameters of the uniform line on that grid. The S-parameters themselves
must not be interpolated: their phase turns many times across the band.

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

The surface-loss model needs the skin depth below a fifth of the copper
thickness, so the first solve is at 0.1 GHz and the fine grid starts there;
the DC value is extrapolated below.

## Terminated transfer and pulse

The time grid fixes the unit interval (40 ps, 25 Gb/s NRZ), the samples per UI
and the window. `terminated_transfer` drives the near end differentially
(±0.5 V EMF through 50 Ω on every wire) and observes the far-end differential
voltage. `resample_transfer` moves it onto the grid's frequencies, adds the DC
value and band-limits it; a Gaussian transmitter edge with a 24 ps 20–80 %
rise sets the bandwidth of the bits:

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

`pulse.values` is the received voltage per volt of EMF for one isolated bit,
sampled at `pulse.time`.

## Read the diagnostics

```python
from sipi.eye_engine import (network_diagnostics, mode_conversion,
                             causality_report, impulse_response)

checks = network_diagnostics(network)
print("passive:", checks.passive(), "max sigma", round(checks.passivity_max_sigma, 4),
      "reciprocity", f"{checks.reciprocity_max:.1e}")
print("Scd21 max", f"{mode_conversion(network).max_abs_scd21:.1e}")
resampled = resample_transfer(transfer.frequency, transfer.transfer, grid, dc="extrapolate")
for note in resampled.notes:
    print("note:", note)
peak = int(np.argmax(pulse.values))
print(f"pulse peak {pulse.values[peak]:.3f} V/V at {pulse.time[peak] * 1e9:.3f} ns")
report = causality_report(impulse_response(grid, channel * tx_edge))
print(f"precursor area {report.precursor_area_fraction:.1e}, "
      f"tail energy {report.window_tail_energy_fraction:.1e}")
for warning in report.warnings:
    print("warning:", warning[:60], "...")
```

What each line says:

- **Passivity and reciprocity** come from the S-parameters themselves: the
  largest singular value is 0.993 (≤ 1, passive) and S equals its transpose to
  roundoff. A measured file that fails either check needs attention before any
  eye is computed ([eye engine](../eye_engine.md#diagnostics)).
- **Mode conversion** Scd21 is about 1e-4: the pair is symmetric, so the
  differential signal barely leaks into the common mode.
- **Resampling notes** say how DC was obtained and that above the 40 GHz data
  band the transfer is set to zero; nothing above the data is invented.
- **The pulse** peaks at 0.30 V/V, about 1.14 ns after the bit is sent: the
  line delay. A lossless matched channel would give 0.5 V/V.
- **Causality**: the response before t = 0 is 5e-5 of its area, below the
  1e-4 warning level. **Window tail**: 1.1e-8 of the energy is in the last
  sixteenth of the window, just above the 1e-8 warning. A 512-UI window gives
  the same eyes here, so this small tail does not matter for this channel;
  the next block shows the warning when the window really is too short.

```python
short = TimeGrid(unit_interval=40e-12, samples_per_ui=16, window_ui=32, pre_ui=8)
short_channel = resample_transfer(transfer.frequency, transfer.transfer, short,
                                  dc="extrapolate").transfer
short_report = causality_report(impulse_response(
    short, short_channel * gaussian_limit(short.frequency, 24e-12).spectrum))
print(f"32-UI window: tail energy {short_report.window_tail_energy_fraction:.1e}")
assert any("window tail" in w for w in short_report.warnings)
```

A 32-UI window (1.3 ns) cannot hold the line's 1.1 ns delay plus its slow
tail, and the tail fraction rises to about 2e-6. Lengthen `window_ui` to at
least the inverse of the data spacing (here 10 ns) when you see it. The
other common warning, a precursor, appears with a non-causal material model;
tutorial 18 shows it.
