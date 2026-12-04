# 3. Calculate line loss from stackup materials

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/03-materials-and-loss.md)

<span id="stackup-materials-and-loss"></span><span id="3-stackup-materials-and-loss"></span>

[Tutorials](README.md) · Previous: [2. Find a 100 Ω pair width](02-differential-pair.md) ·
Next: [4. Estimate impedance yield](04-tolerance-and-yield.md)

Calculate the loss of a 100 mm trace over a two-layer stackup at 0.1, 1, 5
and 10 GHz. The inputs are each laminate's permittivity and loss tangent at
1 GHz, a 0.3 mm trace width and 35 µm smooth copper. You will separate the
approximate conductor and dielectric attenuation in dB/m, then read the
actual 100 mm network's insertion loss in dB. No measured material file is
needed for this example; a single-frequency data-sheet fit remains a model
assumption.

## Choose a dielectric model

A laminate's permittivity and loss tangent change with frequency. A constant
loss tangent at every frequency is not causal: it cannot come from a physical
material, and a time-domain simulation built from it misbehaves. Prefer a
causal model. `WidebandDielectric` is calibrated from the two numbers a data
sheet gives at one frequency, εr and tan δ, and spreads the relaxation over a
wide band:

```python
import numpy as np
from sipi.dielectric import WidebandDielectric

core = WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02, reference_hz=1e9)
prepreg = WidebandDielectric(eps_ref=3.9, tan_delta_ref=0.015, reference_hz=1e9)
frequency = np.array([1e8, 1e9, 5e9, 1e10])
eps = core.permittivity(frequency)
print("core eps_r :", np.round(eps.real, 3))
print("core tan d :", np.round(-eps.imag / eps.real, 4))
```

εr falls slowly with frequency (4.43 at 100 MHz, 4.17 at 10 GHz) while tan δ
stays near 0.02. If you have measured samples, fit a passive Debye model to
them with [dielectric fitting](../dielectric_fit.md); the other models are
listed in [dielectrics](../dielectrics.md).

## A two-layer stackup with metal loss

`layered_microstrip` puts the trace on two dielectric layers named `lower` and
`upper`. Each layer gets its own material. A saved transmission line
(`sipi.transmission-line/8`) combines the geometry, the materials, the metal
and the line length in one input and computes everything on one mesh:

```python
from sipi import CrossSectionDocument, layered_microstrip
from sipi.default_line import DefaultPanelTransmissionLineDocument

section = layered_microstrip(width=0.3e-3, lower_height=0.1e-3, upper_height=0.1e-3,
                             lower_eps_r=4.3, upper_eps_r=3.9, thickness=35e-6)
copper = dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
              relative_permeability=1.0, roughness=dict(kind="smooth"))
line = DefaultPanelTransmissionLineDocument(
    CrossSectionDocument(section), frequency.tolist(),
    materials={"lower": core, "upper": prepreg}, conductor=copper, length=0.1)
result = line.analyze()
```

The layer `eps_r` values given to the template are only used where no material
is named; here the two `WidebandDielectric` models replace them.

## Read R, G and loss

The result holds per-metre R, L, G and C at each frequency and the 2-port
S-parameters of the 0.1 m line:

```python
z0 = np.sqrt(result.L[:, 0, 0] / result.C[:, 0, 0])
conductor_db = 8.686 * result.R[:, 0, 0] / (2 * z0)
dielectric_db = 8.686 * result.G[:, 0, 0] * z0 / 2
insertion_db = -20 * np.log10(abs(result.network.s[:, 1, 0]))
for i, f in enumerate(result.frequency):
    print(f"{f / 1e9:5.1f} GHz  R {result.R[i, 0, 0]:6.1f} ohm/m  "
          f"conductor {conductor_db[i]:5.2f} dB/m  dielectric {dielectric_db[i]:5.2f} dB/m  "
          f"S21 loss {insertion_db[i]:5.2f} dB")
assert np.all(np.diff(insertion_db) > 0)
```

The two attenuation columns use the low-loss approximations
α ≈ R/(2 Z0) and α ≈ G Z0/2; the S21 column is the exact line response,
including the port mismatch to 50 Ω. Conductor loss grows like √f and
dielectric loss nearly like f, so here the dielectric term dominates from
about 1 GHz up.

What the metal model includes and leaves out:

- `surface` is a smooth good conductor with skin effect on the trace and on
  the ground plane. For rough copper, give a roughness model instead of
  `smooth` ([roughness](../roughness.md)).
- The surface currents are computed with boundary panels by default (64 per
  edge). For precision loss work set `panels_per_edge` 128 to 256; an
  independent comparison found the default a few tenths of a percent high in
  loss ([default panel lines](../default_line.md)).
- The surface model needs the skin depth to be at most a fifth of the copper
  thickness and refuses lower frequencies; the
  [metal-volume current model](../conductor_diffusion.md) covers that range
  ([conductor loss](../conductor.md)).
