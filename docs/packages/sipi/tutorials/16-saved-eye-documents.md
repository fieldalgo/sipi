# Save and rerun a 25 Gb/s eye diagram

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/16-saved-eye-documents.md)

<span id="saving-an-eye-as-sipi-eye-1"></span>
<span id="16-saving-an-eye-as-sipieye1"></span>

[Tutorials](README.md) · Previous: [15. Crosstalk aggressors](15-crosstalk-aggressors.md) ·
Next: [17. PAM4](17-pam4.md)

First read the two eyes below for the same 25 Gb/s channel, then save the
calculation conditions and reproduce the result. The left view uses a
repeating bit pattern; the right includes the chosen noise and jitter.

![Actual saved-eye result: PRBS9 bit-eye histogram and statistical BER map.](../../../figures/saved-eye.png)

An eye diagram overlays received bit periods. Its open centre shows where
the receiver can distinguish a 0 from a 1. **Height** is the voltage margin
at a chosen sampling time; **width** is the timing margin at a chosen voltage
threshold. A taller opening tolerates more voltage variation, and a wider
opening allows more variation in sampling time. One unit interval (UI) is
one bit period: 40 ps at 25 Gb/s.

The left panel counts received PRBS9 samples in voltage bins. The right panel
shows the statistical BER over phase and decision threshold; its white line
is the 1e-12 contour. The BER colour scale stops at 1e-15 for display only.
Both panels use the receipt's 16 samples/UI; no extra time samples were generated
to smooth the picture. This is a two-dimensional BER map, not a bathtub curve.

| Quantity | Reference run | Interpretation |
|---|---|---|
| Bit-eye height | 0.312 V | Opening for this repeated PRBS9 pattern without the statistical noise/jitter model |
| Bit-eye width | 0.840 UI | Opening of the same pattern |
| Statistical-eye height | 0.235 V | Voltage margin at the best phase for the chosen BER and noise/jitter assumptions |
| Statistical-eye width | 0.5625 UI | Phase margin at 0 V; one sample is 0.0625 UI |

**This run has three warnings and an unreliable-DC note.** The picture is a
reproducible result of the stated model; it is not a qualified measured-channel
eye. Read the diagnostics at the end of this page before using these margins
for a design decision. The input and plotting script are original SIPI examples
under Apache-2.0; they contain no vendor measurement data.

To run the example, use a working SIPI installation from
[Getting started](../../../getting-started.md).

The Python eye functions remain experimental. The saved `sipi.eye/1` document
is the supported way to keep and run their inputs: network, drive, observation,
terminations, transmitter edge, equalization, time grid, requested eyes and
calculation budget ([tutorial 5](05-saved-inputs-and-receipts.md)).

## Start with the saved example

Download [saved-eye.json](../../../_static/examples/saved-eye.json) into an
empty working folder. It contains the actual S-parameters calculated by the
code below, so replay does not need another field solve. This is a synthetic
channel example, not a measurement. Run in that folder:

```sh
python -m sipi run saved-eye.json --output receipt.json --max-input-bytes 1048576
```

The input is 278,219 bytes, above the default 256 KiB input limit; this command
allows up to 1 MiB. A successful calculation writes `receipt.json`. Inspect
`execution.status`, then `execution.result.diagnostics`: completion alone does
not establish that the channel or its extrapolated frequency band is valid.

| Setting | This example |
|---|---|
| Channel | 0.2 m coupled microstrip, 0.1–40 GHz, 50 Ω at each terminal |
| Signal | 25 Gb/s NRZ, PRBS9 (511 bits), 0.8 V peak-to-peak source EMF |
| Transmitter | Gaussian edge, 24 ps rise time (20–80%) |
| Receiver | CTLE followed by one ideal DFE tap |
| Time grid | 16 samples/UI, 256 UI = 10.24 ns, including 8 UI before zero |
| Statistical assumptions | 2 mV RMS noise; sampling-clock RJ 0.01 UI RMS and DJ 0.05 UI peak-to-peak; target BER 1e-12 |

The noise and jitter are chosen inputs. The ideal DFE assumes correct prior
decisions and does not model error propagation. See the
[input and reference-run record](../../../_static/examples/saved-eye-provenance.json)
for the input hash, exact source revisions and numerical results.

## Plot and interpret the saved result

Download [plot_saved_eye.py](../../../_static/examples/plot_saved_eye.py) into
the same folder. Matplotlib is only needed for this plot, not for `sipi run`.
The script reads the receipt without running SIPI again:

```sh
python -m pip install matplotlib==3.11.2
python plot_saved_eye.py receipt.json --output saved-eye.png
```

## Build the document

To regenerate the downloadable input, run the following Python blocks in order
from the same working folder. They construct tutorial 12's channel, store its
S-parameters as Touchstone text, and apply tutorial 14's CTLE and one-tap DFE.
This part performs 20 field solves and writes `eye.json`; the download above
already contains that network.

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
limit, so `--max-input-bytes` raises it. This rebuild writes
`rebuilt-receipt.json`, keeping the downloaded example's `receipt.json`:

```python
import subprocess
import sys

size = Path("eye.json").stat().st_size
subprocess.run([sys.executable, "-m", "sipi", "run", "eye.json", "--output", "rebuilt-receipt.json",
                "--max-input-bytes", str(2 * size)], check=True)
receipt = json.loads(Path("rebuilt-receipt.json").read_text(encoding="utf-8"))
result = receipt["execution"]["result"]
print(receipt["execution"]["status"])
print(f"bit eye {result['bit_eye']['height_v']:.3f} V; statistical eye "
      f"{result['statistical_eye']['height_v']:.3f} V, {result['statistical_eye']['width_ui']:.3f} UI")
print("DFE weights", [round(w, 4) for w in result["statistical_eye"]["dfe_weights_v"]])
diagnostics = result["diagnostics"]
print("passivity", round(diagnostics["passivity_max_sigma"], 4),
      "Scd21", f"{diagnostics['max_abs_scd21']:.1e}",
      "precursor", f"{diagnostics['precursor_area_fraction']:.1e}")
print("warnings:", diagnostics["warnings"])
print("notes:", diagnostics["notes"])
```

The reference run prints:

```text
complete
bit eye 0.312 V; statistical eye 0.235 V, 0.562 UI
DFE weights [-0.048]
passivity 0.9933 Scd21 1.4e-04 precursor 3.7e-04
```

The DFE weight is the post-cursor removed by the ideal DFE. Small numerical
differences can occur with another numerical environment; the stored network
and settings make it possible to separate input changes from runtime changes.
Keep the full receipt, including these diagnostics:

| Diagnostic | Reference run | What to check next |
|---|---|---|
| Precursor-area warning | 3.72e-4, above 1e-4 | Check the low-frequency model and repeat with longer pre-time and window; a single number does not identify the cause. |
| Window-tail warning | 1.77e-8, above 1e-8 | Increase `window_ui` and compare the margins and tail diagnostic. |
| Band-edge warning | Shaped transfer fraction 0.00566 | Compare with a wider valid data band or a slower edge. The network ends at 40 GHz. |
| Unreliable-DC note | Two low-frequency extrapolations differ by 0.00428 V/V | Supply a justified 0 Hz response from measurement or an applicable low-frequency model; do not insert an arbitrary DC value. |
| Nyquist note | 200 GHz grid, 40 GHz data | The transfer above the data band is set to zero. More time samples alone do not add channel bandwidth. |

Passing the sampled passivity check does not resolve these issues. The source
uses a surface-conductor model, so extending its AC approximation to 0 Hz
without a separate valid DC model is not justified. See
[choosing DC](../eye_document.md#choosing-dc),
[channel diagnostics](12-channel-pulse-response.md) and
[materials and the eye](18-materials-and-the-eye.md).

A calculation failure returns exit code 1. When a failed execution receipt
is written, its status is `"failed"`. Ctrl+C returns exit code 130 and may
leave no receipt; inspect the output path before retrying. `max_seconds` is
checked between calculation stages, bit blocks and statistical phases. It
does not forcibly stop an in-progress operation at an exact process-wide
deadline. After checking the input and diagnostics,
continue to [equalization](14-equalization.md), [crosstalk](15-crosstalk-aggressors.md)
or [PAM4](17-pam4.md) to change one design assumption at a time.
