# 7. Compute line S-parameters and reuse RLGC for another length

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/07-line-s-parameters.md)

<span id="s-parameters-and-rlgc-of-a-line"></span><span id="7-s-parameters-and-rlgc-of-a-line"></span>

[Tutorials](README.md) · Previous: [6. Check numerical sensitivity](06-reading-accuracy.md) ·
Next: [8. Exchange Touchstone](08-touchstone.md)

Turn a 100 mm microstrip into a two-port channel over 0.5–10 GHz. You will
read insertion and return loss, then reuse the extracted per-metre RLGC to
predict a 300 mm line without another field solve. The code includes its
geometry, smooth-copper model and causal dielectric; [tutorial 3](03-materials-and-loss.md)
explains those material choices. The resulting network can be
[exported as Touchstone](08-touchstone.md) or connected to other parts.

## Solve a line over a band

A saved transmission line (`sipi.transmission-line/8`) gives per-metre R, L, G
and C at every frequency and the S-parameters of the stated length, all from one
mesh:

```python
import numpy as np
from sipi import CrossSectionDocument, microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

frequency = np.linspace(0.5e9, 10e9, 20)
section = microstrip(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3, thickness=35e-6)
copper = dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
              relative_permeability=1.0, roughness=dict(kind="smooth"))
fr4 = {"substrate": WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02, reference_hz=1e9)}
line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(section),
    frequency.tolist(), materials=fr4, conductor=copper, length=0.1)
result = line.analyze()
network = result.network
print(network.port_names, network.s.shape, network.z_ref)
print("R shape", result.R.shape, "(frequency, conductor, conductor), ohm/m")
```

The network has two ports, `near:signal` and `far:signal`, referenced to 50 Ω.
`s[k, i, j]` is S(i+1, j+1) at `frequency[k]`; for a conductor named `signal`
the near end is port 1 and the far end port 2.

## Insertion and return loss

```python
insertion_db = -20 * np.log10(abs(network.s[:, 1, 0]))
return_db = -20 * np.log10(abs(network.s[:, 0, 0]))
for f, il, rl in zip(frequency[::4], insertion_db[::4], return_db[::4]):
    print(f"{f / 1e9:5.1f} GHz  insertion loss {il:5.2f} dB  return loss {rl:5.1f} dB")
assert insertion_db[-1] > insertion_db[0]
```

The 0.1 m line loses about 0.3 dB at 0.5 GHz and 3.4 dB at 10 GHz. Return loss
stays above about 33 dB: the line is close to 50 Ω, and the ripple is the
small mismatch reflected at the two ends.

![Calculated insertion loss rises with frequency; return loss varies but stays above 33 dB.](../../../figures/line-loss.svg)

Each marker is one of the 20 frequencies computed by this page's code; the
lines only join those samples. The left panel shows increasing attenuation.
On the right, a larger return-loss value means less reflection, so its peaks
are better matching, not greater dissipation. Download the
[calculated samples](../../../_static/tutorials/line-loss.csv) and
[generation record](../../../_static/tutorials/line-loss-provenance.json).

## Reuse RLGC for another length

R, L, G and C are per metre, so one extraction serves every length.
`rlgc_network` builds the network of a uniform line from them; at the same
length it reproduces the document's network exactly:

```python
from sipi import rlgc_network

same = rlgc_network(result.frequency, R=result.R, L=result.L, G=result.G,
                    C=result.C, length=0.1, z_ref=50)
assert np.array_equal(same.s, network.s)
longer = rlgc_network(result.frequency, R=result.R, L=result.L, G=result.G,
                      C=result.C, length=0.3, z_ref=50)
print(f"0.3 m at 10 GHz: {-20 * np.log10(abs(longer.s[-1, 1, 0])):.2f} dB")
```

Three times the length gives about 10.3 dB at 10 GHz. `rlgc_network` accepts
any explicit RLGC, one matrix for all frequencies or one per frequency, so
values from another source can be used the same way
([uniform-line networks](../network.md)).
