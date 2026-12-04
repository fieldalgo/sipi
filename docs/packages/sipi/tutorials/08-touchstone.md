# 8. Exchange Touchstone files and change port references

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/08-touchstone.md)

<span id="touchstone-files-and-reference-impedance"></span><span id="8-touchstone-files-and-reference-impedance"></span>

[Tutorials](README.md) · Previous: [7. Compute a line network](07-line-s-parameters.md) ·
Next: [9. Check mode conversion and crosstalk](09-mixed-mode-and-crosstalk.md)

Exchange a two-port line model with another network tool: create `line.s2p`,
read it back and check the complex S-parameter difference. Then change the
port reference from 50 Ω to 75 Ω and back to see why return loss depends on
the reference. The example generates its own 100 mm line, so no measurement
file is required. With your own file, establish its port order and frequency
grid before comparing it to a model.

## Write a Touchstone file

`network.touchstone()` returns Touchstone 2.0 text without writing a file;
save that returned text explicitly:

```python
import numpy as np
from pathlib import Path
from sipi import CrossSectionDocument, microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

line = DefaultPanelTransmissionLineDocument(
    CrossSectionDocument(microstrip(width=0.35e-3, substrate_height=0.2e-3,
                                    eps_r=4.3, thickness=35e-6)),
    np.linspace(0.5e9, 10e9, 20).tolist(),
    materials={"substrate": WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.1)
network = line.analyze().network
Path("line.s2p").write_text(network.touchstone(), encoding="ascii")
print("\n".join(Path("line.s2p").read_text(encoding="ascii").splitlines()[:10]))
```

The header records the reference impedance and the port names as comments
(`! Port 1: near:signal`), so the file says which port is which.

## Read one back and compare

`loads_touchstone` reads single-ended Touchstone text. Give the port names
yourself: a file's port order is a convention of whoever wrote it, and SIPI
does not guess it. `compare_networks` compares two networks sampled at the same
frequencies:

```python
from sipi.touchstone import loads_touchstone, compare_networks

measured = loads_touchstone(Path("line.s2p").read_text(encoding="ascii"),
                            ports=2, port_names=network.port_names)
comparison = compare_networks(measured, network)
print("largest |delta S|:", comparison.max_abs_error)
assert comparison.max_abs_error < 1e-12
```

Here the file is our own, so the difference is zero. With a measured coupon,
`comparison.delta_s` holds the complex difference at every frequency; the
comparison does not interpolate unless asked, and it does not fit or adjust
either network ([Touchstone input](../touchstone.md)).

## Change the reference impedance

S-parameters depend on the port reference. `renormalized` gives the same
network referenced to other port impedances, one value or one per port:

```python
at_75 = network.renormalized(75)
back = at_75.renormalized(50)
print("return loss at 75 ohm, 0.5 GHz:", round(-20 * np.log10(abs(at_75.s[0, 0, 0])), 1), "dB")
assert np.allclose(back.s, network.s, atol=1e-12)
```

A 50 Ω line seen from 75 Ω ports reflects much more: return loss drops from
about 35 dB to about 9 dB. Renormalizing and back recovers the original.
Touchstone files written after `renormalized` carry the new reference in their
header.
