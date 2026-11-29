# 15. Adding crosstalk aggressors

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/15-crosstalk-aggressors.md)

[Tutorials](README.md) · Previous: [14. Equalization](14-equalization.md) ·
Next: [16. Saved eye documents](16-saved-eye-documents.md)

> **Experimental.** See [tutorial 12](12-channel-pulse-response.md).

Crosstalk enters an eye as an aggressor: the pulse that a neighbouring line's
bit produces at the victim's receiver, with that neighbour's own bit pattern.
This tutorial treats the two traces of a coupled pair as a single-ended victim
and aggressor, 0.2 m long at 10 Gb/s, and compares a microstrip with a
stripline.

## Victim and aggressor pulses

For each section the victim pulse goes from the victim's near end to its far
end. Far-end crosstalk (FEXT) comes from an aggressor transmitting in the same
direction (driven at its near end); near-end crosstalk (NEXT) from one
transmitting the other way (driven at its far end, next to the victim's
receiver):

```python
import numpy as np
from sipi import CrossSectionDocument, coupled_microstrip, rlgc_network
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric
from sipi.templates import coupled_stripline
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer,
                             gaussian_limit, pulse_response)
from sipi.eye_diagram import prbs, statistical_eye, Aggressor

coarse = np.geomspace(0.1e9, 40e9, 20)
fine = np.arange(1, 401) * 100e6
grid = TimeGrid.from_bit_rate(10e9, samples_per_ui=16, window_ui=102, pre_ui=8)
tx_edge = gaussian_limit(grid.frequency, 40e-12).spectrum

def channel_pulses(section):
    materials = {layer.name: WidebandDielectric(eps_ref=3.8, tan_delta_ref=0.01, reference_hz=1e9)
                 for layer in section.layers if layer.name != "air"}
    line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(section), coarse.tolist(),
        materials=materials,
        conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                       relative_permeability=1.0, roughness=dict(kind="smooth")),
        length=0.2).analyze()
    on_fine = lambda m: np.stack([[np.interp(fine, coarse, m[:, i, j]) for j in range(2)]
                                  for i in range(2)]).transpose(2, 0, 1)
    network = rlgc_network(fine, R=on_fine(line.R), L=on_fine(line.L), G=on_fine(line.G),
                           C=on_fine(line.C), length=0.2, z_ref=50., names=["victim", "aggressor"])
    def pulse(drive):
        h = terminated_transfer(network, drive={drive: 1.}, observe={"far:victim": 1.})
        return pulse_response(grid, resample_transfer(h.frequency, h.transfer, grid,
                                                      dc="extrapolate").transfer * tx_edge)
    return pulse("near:victim"), pulse("near:aggressor"), pulse("far:aggressor")
```

## Eyes with and without aggressors

`Aggressor(pulse, bits, amplitude=)` adds the aggressor's pulse with its own
repeating bits, aligned bit for bit with the victim. Shifted copies of the
PRBS9 pattern stand in for unrelated data:

```python
bits = prbs(9)
sections = {
    "microstrip": coupled_microstrip(width=0.15e-3, gap=0.3e-3, substrate_height=0.1e-3,
                                     eps_r=3.8, thickness=35e-6),
    "stripline": coupled_stripline(width=0.12e-3, gap=0.25e-3, plane_spacing=0.4e-3,
                                   eps_r=3.8, thickness=35e-6),
}
for name, section in sections.items():
    victim, fext, next_ = channel_pulses(section)
    fext_aggressor = Aggressor(fext, np.roll(bits, 100), amplitude=0.4)
    next_aggressor = Aggressor(next_, np.roll(bits, 200), amplitude=0.4)
    print(f"{name}: victim peak {victim.values.max():.3f}, FEXT peak {abs(fext.values).max():.3f},"
          f" NEXT peak {abs(next_.values).max():.3f} V/V")
    for label, aggressors in (("alone", []), ("+ FEXT", [fext_aggressor]),
                              ("+ NEXT", [next_aggressor])):
        stat = statistical_eye(victim, amplitude=0.4, noise_sigma=2e-3, rj=0.01, dj=0.05,
                               aggressors=aggressors, voltage_bins=256)
        print(f"   {label:7s} height {stat.height:.3f} V, width {stat.width:.3f} UI")
```

| Section | Victim alone | + FEXT | + NEXT |
|---|---|---|---|
| microstrip (gap 0.3 mm) | 0.099 V, 0.500 UI | closed | 0.079 V, 0.438 UI |
| stripline (gap 0.25 mm) | 0.182 V, 0.625 UI | 0.182 V, 0.625 UI | 0.165 V, 0.562 UI |

In the microstrip the far-end crosstalk pulse is almost half the victim's and
closes the eye. The even and odd modes of a microstrip travel at different
speeds, so far-end coupling builds up along the line. In the stripline the
dielectric surrounds both traces uniformly, the two modes travel together and
FEXT nearly cancels (0.001 V/V); NEXT is small in both. This is why long,
fast single-ended routes are often buried in stripline.

Aggressors are synchronous with the victim here; `offset=` shifts an
aggressor by whole samples. The pulses must share the victim's time grid
([eye functions](../eye_diagram.md#equalization-and-crosstalk)).
