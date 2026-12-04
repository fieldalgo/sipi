# 9. Check differential transmission and loaded crosstalk

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/09-mixed-mode-and-crosstalk.md)

<span id="mixed-mode-s-parameters-and-crosstalk"></span><span id="9-mixed-mode-s-parameters-and-crosstalk"></span>

[Tutorials](README.md) · Previous: [8. Exchange Touchstone](08-touchstone.md) ·
Next: [10. Connect channel parts](10-cascading-a-channel.md)

Inspect the same 50 mm coupled pair in two ways: as a differential link, then
as an aggressor beside a victim line. At 1, 5 and 10 GHz you will read
differential insertion loss and mode conversion, then calculate NEXT and
FEXT with all four ports terminated in 50 Ω. The distinction matters:
mixed-mode S-parameters describe modal waves, while the crosstalk result
below is a loaded terminal-voltage ratio.

## A coupled line as a four-port

The differential pair of [tutorial 2](02-differential-pair.md), 50 mm long, as a
saved line with a causal laminate and copper loss:

```python
import numpy as np
from sipi import CrossSectionDocument, coupled_microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

frequency = [1e9, 5e9, 10e9]
pair = coupled_microstrip(width=0.15e-3, gap=0.2e-3, substrate_height=0.1e-3,
                          eps_r=3.8, thickness=35e-6)
line = DefaultPanelTransmissionLineDocument(CrossSectionDocument(pair), frequency,
    materials={"substrate": WidebandDielectric(eps_ref=3.8, tan_delta_ref=0.01,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.05)
network = line.analyze().network
print(network.port_names)
```

The ports are `near:positive`, `near:negative`, `far:positive` and
`far:negative`, each referenced to 50 Ω.

## Mixed-mode view

`mixed_mode()` rewrites the four single-ended ports as a differential and a
common port at each end. The differential reference is 100 Ω and the common
25 Ω, the values implied by the 50 Ω single-ended ports:

```python
mixed = network.mixed_mode()
print(mixed.port_names, mixed.z_ref)
db = lambda x: 20 * np.log10(abs(x))
for k, f in enumerate(frequency):
    s = mixed.s[k]
    print(f"{f / 1e9:4.0f} GHz  Sdd21 {db(s[1, 0]):6.2f} dB  Scc21 {db(s[3, 2]):6.2f} dB  "
          f"Sdd11 {db(s[0, 0]):6.1f} dB  Scd21 {db(s[3, 0]):6.1f} dB")
```

Ports are ordered `d_near`, `d_far`, `c_near`, `c_far`, so Sdd21 is
`s[1, 0]`, Scc21 `s[3, 2]` and the mode conversion Scd21 `s[3, 0]`. Sdd21 is
about −0.2 dB at 1 GHz and −1.1 dB at 10 GHz. The conversion term is −79 to
−97 dB: for an ideally symmetric pair it is zero, and what remains is the small
numerical asymmetry of the mesh, not of the pair.

## Near- and far-end crosstalk

Treat the two traces as an aggressor and a victim instead. `loaded_crosstalk`
drives one port through its termination and reports the victim's terminal
voltage at the near and far ends, divided by the aggressor's incident voltage:

```python
from sipi.termination import loaded_crosstalk

crosstalk = loaded_crosstalk(network, aggressor="near:positive",
                             near_victim="near:negative", far_victim="far:negative",
                             terminations={port: 50 for port in network.port_names})
for f, near, far in zip(frequency, crosstalk.next_ratio, crosstalk.fext_ratio):
    print(f"{f / 1e9:4.0f} GHz  NEXT {db(near):6.1f} dB  FEXT {db(far):6.1f} dB")
assert np.all(abs(crosstalk.fext_ratio) < 1)
```

With every port terminated in 50 Ω, NEXT stays near −22 to −29 dB while FEXT
grows from about −24 dB at 1 GHz to −5 dB at 10 GHz. In a microstrip the even
and odd modes travel at different speeds (εeff 2.9 and 2.5 in tutorial 2), so
far-end coupling grows with frequency and length. Terminations can be any
complex impedances; `crosstalk.response` holds all port voltages and currents
([terminated networks and crosstalk](../termination.md)).
