# 18. Check how the material model changes the eye

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/18-materials-and-the-eye.md)

<a id="material-models-and-the-eye"></a>
<a id="18-material-models-and-the-eye"></a>

[Tutorials](README.md) · Previous: [17. Compare NRZ and PAM4](17-pam4.md)

> **Experimental.** See [tutorial 12](12-channel-pulse-response.md).

If the pulse diagnostics report a precursor, check the material model before
trusting the eye. Solve the channel from [tutorial 12](12-channel-pulse-response.md)
twice: once with constant tan δ = 0.02, and once with a causal wideband model
calibrated to the same εr and tan δ at 1 GHz. Compare their precursor area,
warnings and equalized eye height and width.

Holding both εr and a nonzero tan δ constant over frequency, as this model
does, is not causal ([tutorial 3](03-materials-and-loss.md)). Its time
response can precede the bit that caused it. The example holds the geometry and equalizer settings
fixed; agreement of the material values at one frequency does not make the
two wideband channels equivalent.

```python
import numpy as np
from sipi import CrossSectionDocument, coupled_microstrip, rlgc_network
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import ConstantDielectric, WidebandDielectric
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer, gaussian_limit,
                             pulse_response, causality_report, impulse_response)
from sipi.eye_diagram import statistical_eye, ctle_spectrum

coarse = np.geomspace(0.1e9, 40e9, 20)
fine = np.arange(1, 401) * 100e6
pair = coupled_microstrip(width=0.15e-3, gap=0.2e-3, substrate_height=0.1e-3,
                          eps_r=3.8, thickness=35e-6)
grid = TimeGrid(unit_interval=40e-12, samples_per_ui=16, window_ui=256, pre_ui=8)
tx_edge = gaussian_limit(grid.frequency, 24e-12).spectrum
ctle = ctle_spectrum(grid.frequency, dc_gain_db=-3., fz=4e9, fp1=25e9, fp2=50e9)

def study(material):
    line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(pair), coarse.tolist(),
        materials={"substrate": material},
        conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                       relative_permeability=1.0, roughness=dict(kind="smooth")),
        length=0.2).analyze()
    on_fine = lambda m: np.stack([[np.interp(fine, coarse, m[:, i, j]) for j in range(2)]
                                  for i in range(2)]).transpose(2, 0, 1)
    network = rlgc_network(fine, R=on_fine(line.R), L=on_fine(line.L), G=on_fine(line.G),
                           C=on_fine(line.C), length=0.2, z_ref=50., names=["p", "n"])
    h = terminated_transfer(network, drive={"near:p": 0.5, "near:n": -0.5},
                            observe={"far:p": 1., "far:n": -1.})
    channel = resample_transfer(h.frequency, h.transfer, grid, dc="extrapolate").transfer
    report = causality_report(impulse_response(grid, channel * tx_edge))
    stat = statistical_eye(pulse_response(grid, channel * tx_edge * ctle), amplitude=0.4,
                           noise_sigma=2e-3, rj=0.01, dj=0.05, dfe_taps=1, voltage_bins=256)
    return report, stat

models = {"constant tan(delta)": ConstantDielectric(3.8, 0.02),
          "wideband (causal)": WidebandDielectric(eps_ref=3.8, tan_delta_ref=0.02, reference_hz=1e9)}
for name, material in models.items():
    eps = material.permittivity(np.array([1e9, 10e9, 40e9]))
    report, stat = study(material)
    print(f"{name}: eps_r {np.round(eps.real, 3)}, precursor area {report.precursor_area_fraction:.1e},"
          f" eye {stat.height:.3f} V / {stat.width:.3f} UI")
    print("   precursor warning:", any("precursor" in w for w in report.warnings))
```

| Material model | εr at 1, 10, 40 GHz | Precursor area | Eye at BER 1e-12 |
|---|---|---|---|
| constant tan δ | 3.8, 3.8, 3.8 | 4.5e-4 (warning) | 0.137 V, 0.438 UI |
| wideband (causal) | 3.8, 3.689, 3.621 | 2.1e-5 | 0.174 V, 0.500 UI |

The constant model leaves 4.5e-4 of the pulse area before t = 0 and trips the
precursor warning; the causal model, 2.1e-5, does not. The eyes differ by
about a fifth in height: the causal model's permittivity falls with
frequency, which changes both the delay and the loss at high frequencies. The
two models agree at 1 GHz only.

Use a causal model for eye work:

- `WidebandDielectric(eps_ref, tan_delta_ref, reference_hz)` needs only the
  data-sheet pair at one frequency;
- with measured samples, fit a passive Debye model
  ([dielectric fitting](../dielectric_fit.md));
- a precursor warning from `causality_report` (tutorial 12) or in a saved
  eye's diagnostics is the sign to check the material and conductor models
  first.
