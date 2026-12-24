# Explicit ten-point Rz surface model

[한국어](../../locales/ko/pages/packages/sipi/cannonball.md)

`CannonballHuray` maps positive **ten-point mean roughness Rz(m)** to the existing
[causal Huray law](roughness.md). Select it when that statistic and approximation apply.
Here ten-point Rz means the mean of the five highest peaks plus the magnitudes
of the five deepest valleys over the stated sampling length, relative to the mean line.

```python
from sipi.roughness import CannonballHuray
from sipi.conductor import surface_impedance

model = CannonballHuray(rz_10point_m=3e-6)
print(model.radius_m, model.surface_ratio)
print(model.to_huray())
print(surface_impedance([1e9, 4e9, 10e9], conductivity=58e6, roughness=model))
```

The immutable model uses the published rounded `radius_m = 0.06*rz_10point_m`,
and full-sphere area ratio `14*pi/9` (not rounded to 4.9). Fourteen equal spheres
occupy a `36*r**2` tile with a base-area ratio of one. The triangular-profile and
9/4/1 FCC stacking assumptions are heuristic, not measured surface geometry.
See Lambert (Bert) Simonovich, *PCB Interconnect Modeling Demystified*, DesignCon
2019, pp. 12–13, equations 11–14 ([paper](https://swb.skku.edu/emc/infromation.do?articleNo=21942&attachNo=19820&mode=download)),
and the [author's explanation](https://blog.lamsimenterprises.com/2019/03/29/cannonball-huray-model-demystified/).
No source figures, code or measurement data are distributed.

`factor(skin_depth)` accepts nonempty positive finite 1D depths and returns a
**complex multiplier**, not the resistance ratio. The conductor adapter delegates
stable R/X factors to `CausalHuray`. High/low-frequency multipliers tend to
`1+7*pi/3` and 1. These mathematical limits do not permit surface extraction at DC.
`to_huray()` exposes the equivalent immutable population.

Zero, negative, nonfinite, boolean and unrepresentable-radius inputs are rejected.
Use `roughness=None` or saved `kind="smooth"` for zero roughness. Ra, Rq or other
Rz definitions are not converted. No matte/drum averaging, treatment correction
or dielectric adjustment is automatic. All surfaces share one model. Existing
good-conductor, skin-depth, thickness and current-convergence gates remain;
roughness must also be physically small relative to dimensions, curvature and gaps.
Smooth finite-metal diffusion is unchanged. A causal material law alone does not
certify the complete line's causality or its agreement with measured foil.

## Rz input and the range compared with measurements

The source gives no Rz range in which the mapping applies. SIPI compared it with
published measured stripline loss (FieldAlgo research notes, 2026-11-29 and 2026-12-23),
and that comparison sets `CANNONBALL_COMPARED_RZ_M`, 1.75–7.5 µm:

| Foil (source) | Ten-point Rz used | Result |
|---|---|---|
| HVLP, VLP, standard electrodeposited foils (Hinaga et al., IPC APEX 2009; loss differences between foils) | 1.75, 3.5, 7.5 µm (midpoints of the published ranges) | agreed: 83 % of points within tolerance, rank correlation 0.98 |
| VLP (Shlepnev and Nwachukwu, DesignCon 2012; 4-inch stripline) | 2.36 µm, from Rq 0.68 µm × 2√3 | agreed, 8 of 8 frequencies 10–45 GHz |
| Reverse-treated foil (Hinaga et al., IPC APEX 2013) | 4.2 µm, stylus | about 1.75 times the measured loss increase |
| Reverse-treated foil (Shlepnev and Nwachukwu, DesignCon 2012) | 9.0 µm, from Rq 2.6 µm × 2√3 | about twice the measured loss, 0 of 8 frequencies |

- `CannonballHuray` issues `RoughnessRangeWarning` for Rz below 1.75 µm or above
  7.5 µm, also when a saved line builds the model. The model and every computed
  value are unchanged; the warning says only that no comparison supports the
  input there.
- Inside the range the reverse-treated foil at 4.2 µm was still overestimated.
  Rz alone cannot tell foil types apart, so no warning is issued for it.
- These are a few boards; they do not establish accuracy.

**Rq is not Rz.** SIPI does not convert Ra or Rq. The factor between them depends
on the height distribution: Rz = 2√3·Rq ≈ 3.46·Rq for heights spread evenly between
peak and valley, 2√2·Rq ≈ 2.83·Rq for a sinusoid. Measured foils differ from both:
on the bonding side of five foils, Rz/Rq was 5.1–9.1 (laser microscope and
white-light interferometer; Liew et al., IPC APEX, E15&S25_02, tables 1 and 3).
A converted Rz can therefore be off by a factor of 1.5–2.5. Prefer the foil maker's
ten-point Rz of the treated side, and say which side and which instrument it comes from.

## Saved inputs and verification

In the surface conductor of `sipi.transmission-line/2`, select:

```json
{"kind": "cannonball-huray", "rz_10point_m": 0.000003}
```

Conductivity, relative permeability and ground thickness remain required. Rz is
saved explicitly. Unknown/missing fields, duplicate keys and version-1 mixing
fail before meshing. Shared-mesh RLGC/network calculation uses the same model.
Existing smooth, Hammerstad, Groiss and explicit Huray definitions/serialization
remain unchanged. Nonzero `roughness_rms` cannot be combined with this model.

Independent sphere centres and triangular-profile quadrature give radius/Rz
0.05978657793452507; the published 0.06 differs by 0.357% (preregistered rounding
limit 0.5%, **not physical accuracy**). Positive-relaxation quadrature checks the
complex law to `1e-10`; scaling and real-loss identities use `1e-12`.
Analytic coax extraction at radial 64/128/256 and angular 256 cells requires
decreasing R/internal-L errors and a final error below 1%. A microstrip pair halves
edge/far/grade, requiring changes below 5% and current error below 5%.
Saved replay and equivalent populations require RLGC `1e-12` and S `1e-10`.
Extreme/rejected inputs, passivity and reciprocity are checked separately.
These tests do not reproduce the source paper's measured coupons. SciPy supplies
independent test quadrature; no runtime dependency is added.
