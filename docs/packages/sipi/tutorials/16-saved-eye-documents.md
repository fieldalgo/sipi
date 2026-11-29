# 16. Saving an eye as `sipi.eye/1`

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/16-saved-eye-documents.md)

[Tutorials](README.md) · Previous: [15. Crosstalk aggressors](15-crosstalk-aggressors.md) ·
Next: [17. PAM4](17-pam4.md)

The eye functions are experimental, but a saved `sipi.eye/1` document is the
supported way to keep an eye calculation. It records the network, the drive,
observation and terminations, the transmitter edge and FFE, the CTLE and DFE,
the time grid, the eyes to compute and the time budget, and it runs with
`sipi run` like every other saved input ([tutorial 5](05-saved-inputs-and-receipts.md)).

## Build the document

The channel of tutorial 12, carried as Touchstone text so that the document
holds the actual S-parameters; the equalization of tutorial 14 (CTLE and a
1-tap DFE):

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
import json
from pathlib import Path
from sipi.eye_document import EyeDocument

network_input = dict(kind="touchstone", text=network.touchstone(), ports=4,
                     port_names=list(network.port_names))
document = EyeDocument(network_input,
    signal=dict(bit_rate_bps=25e9, modulation="nrz", samples_per_ui=16,
                pattern=dict(kind="prbs", order=9, bits=None), swing_v=0.8),
    link=dict(drive={"near:p": 0.5, "near:n": -0.5}, observe={"far:p": 1., "far:n": -1.},
              terminations_ohms={port: 50. for port in network.port_names}, aggressors=[]),
    tx=dict(model="builtin", rise=dict(kind="gaussian", t20_80_s=24e-12), ffe=None),
    rx=dict(ctle=dict(dc_gain_db=-3., fz_hz=4e9, fp1_hz=25e9, fp2_hz=50e9),
            dfe=dict(taps=1, phase="main-cursor")),
    time_domain=dict(window_ui=256, pre_ui=8, post_cursors=200, dc="extrapolate",
                     band_taper=0.1, causality="report", passivity="report"),
    analysis=dict(bit_eye=dict(voltage_bins=128, block_bits=4096),
                  statistical_eye=dict(target_ber=1e-12, noise_sigma_v=2e-3, rj_ui=0.01,
                                       dj_ui=0.05, sj_ui=0., voltage_bins=256,
                                       isi_oversample=16)),
    budgets=dict(max_waveform_samples=2**20, max_seconds=30.))
Path("eye.json").write_text(document.dumps(), encoding="utf-8")
print(json.loads(Path("eye.json").read_text(encoding="utf-8"))["schema"],
      f"{Path('eye.json').stat().st_size / 1e6:.2f} MB")
```

Every field is explicit and JSON field names carry their units
(`bit_rate_bps`, `swing_v`, `t20_80_s`, `fz_hz`, …). `swing_v` is peak to
peak, so 0.8 V is the ±0.4 V of the earlier tutorials. `dc="extrapolate"` is
required because the data have no 0 Hz sample. The field list is in
[saved eye analysis](../eye_document.md#fields).

## Run it and read the result

The document is 0.28 MB, larger than the command's default 256 KiB input
limit, so `--max-input-bytes` raises it:

```python
import subprocess
import sys

size = Path("eye.json").stat().st_size
subprocess.run([sys.executable, "-m", "sipi", "run", "eye.json", "--output", "receipt.json",
                "--max-input-bytes", str(2 * size)], check=True)
receipt = json.loads(Path("receipt.json").read_text(encoding="utf-8"))
result = receipt["execution"]["result"]
print(receipt["execution"]["status"])
print(f"bit eye {result['bit_eye']['height_v']:.3f} V; statistical eye "
      f"{result['statistical_eye']['height_v']:.3f} V, {result['statistical_eye']['width_ui']:.3f} UI")
print("DFE weights", [round(w, 4) for w in result["statistical_eye"]["dfe_weights_v"]])
diagnostics = result["diagnostics"]
print("passivity", round(diagnostics["passivity_max_sigma"], 4),
      "Scd21", f"{diagnostics['max_abs_scd21']:.1e}",
      "precursor", f"{diagnostics['precursor_area_fraction']:.1e}")
print("warnings:", [w[:50] for w in diagnostics["warnings"]])
```

The result matches tutorial 14's CTLE + 1-tap DFE eye: 0.235 V and 0.562 UI
at BER 1e-12, with a 0.312 V PRBS9 bit eye. The DFE weight is the post-cursor
the DFE removes. Two warnings are reported, and reading them is part of the
result:

- **precursor area 1.0e-4**: here the diagnostics are taken after the CTLE,
  whose high-frequency boost raises the small precursor of tutorial 12
  (5e-5) to just above the 1e-4 warning level;
- **band edge**: the shaped transfer is still 0.0057 of its maximum where the
  band taper starts at 36 GHz, so the cut-off at the data edge (40 GHz) rings
  a little through the window. Data to a higher frequency, or a slower edge,
  removes it.

Neither changes the eye noticeably here, but they are exactly what to check
before trusting an eye from a measured or extracted network. A failed or
interrupted run is reported with `status: "failed"` and exit code 1;
`max_seconds` bounds the run time.
