# Multiline propagation-constant extraction (experimental)

**English** | [한국어](https://github.com/fieldalgo/sipi/blob/main/docs/locales/ko/pages/packages/sipi/multiline.md)

[Uniform-line networks](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/network.md) · [Touchstone input](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/touchstone.md)

`sipi.multiline.extract_multiline(networks, lengths, eps_eff_hint=None)` turns
two or more two-port measurements of the **same line at different lengths with
the same launches** into the propagation constant γ(f) = α + jβ, the
attenuation α in Np/m and dB/m, and εeff(f) = (βc/ω)². The launches (connectors,
pads, vias) and the line impedance do not have to be known. The API is
experimental: names and returned fields can still change.

```python
from pathlib import Path
from sipi.touchstone import loads_touchstone
from sipi.multiline import extract_multiline

files = ["line_25mm.s2p", "line_75mm.s2p", "line_150mm.s2p"]
nets = [loads_touchstone(Path(p).read_text(encoding="ascii"), ports=2) for p in files]
result = extract_multiline(nets, [0.025, 0.075, 0.150])
result.eps_eff          # (beta c / omega)^2 per frequency
result.alpha_db_per_m   # attenuation in dB/m
result.residual_beta    # pair scatter, rad/m (needs three or more lines)
```

## Method

Each measurement is the cascade A·T(L)·B of a launch A, the line and a launch B,
written as cascade (T) matrices. For two lines i < j,

M_j M_i⁻¹ = A T(L_j − L_i) A⁻¹,

which is similar to diag(e^(−γΔL), e^(+γΔL)). The eigenvalues therefore give γ
without A, B or the line impedance. This is the line step of the thru-reflect-line
calibration (Engen and Hoer 1979). The determination of material properties from it
follows the same idea (Janezic and Jargon 1999).

- **Pairs:** with three or more lines every pair is solved.
- **Combining:** the pair estimates are combined with weights ΔL²·|sinh(γΔL)|².
  - These are the first-order inverse variances of an eigenvalue estimate under equal, independent S noise.
  - Pairs whose length difference is close to a multiple of a half wavelength are ill-conditioned (the two eigenvalues meet) and get little weight.
  - The weighting follows the idea of the multiline method (Marks 1991). It is not his full Gauss–Markov estimator, and it does not calibrate a VNA.
- **Branch tracking:**
  - The forward eigenvalue and its 2π branch are tracked along frequency by linear prediction from the previous samples.
  - The first sample uses the principal branch (0 < βΔL < π for every pair) or the branch closest to `eps_eff_hint`.

## Returned values

| Field | Meaning |
|---|---|
| `frequency`, `lengths` | Input frequencies; lengths sorted ascending |
| `gamma` | Combined γ in 1/m (`alpha`, `alpha_db_per_m`, `beta`, `eps_eff` are derived) |
| `pairs`, `pair_gamma`, `weights` | Index pairs into `lengths`, each pair's γ, and its weight |
| `separation` | Largest \|sinh(γΔL)\| over the pairs; near zero means ill-conditioned at that frequency |
| `residual_alpha`, `residual_beta` | Weighted RMS scatter of the pair estimates about `gamma` (NaN with two lines) |
| `branch_consistent` | False where some pair's β is more than a quarter of its 2π/ΔL branch spacing away from the combined β (None with two lines) |

The residuals are a consistency indicator, not a calibrated uncertainty. In the
synthetic tests their median is of the same order as the actual β error and
grows in proportion to added S noise. They do not detect an error that all lines
share, for example different launches on every line or a wrong length scale.

## Requirements and limits

- Two-port `LineNetwork`s (port 1 near, port 2 far), identical frequencies and reference impedances, distinct nonnegative lengths. Only length differences matter.
- **Same launches:** the launches must be identical on every line and the line uniform. Nothing in the data proves this. Different launches bias γ without raising the residual when only two lines are used.
- **Frequency sampling:** the steps must resolve β. A step should change βΔL by less than about π/2 for the longest difference.
  - Without a hint, the lowest frequency needs βΔL < π for every pair. Otherwise pass `eps_eff_hint` within π/ΔL in β of the truth.
  - A wrong hint is flagged by `branch_consistent` only when the pairs choose different branches. With two lines it cannot be detected.
- **Reliable band:** choose lengths so that at least one pair has \|sinh(γΔL)\| well above zero at each frequency of interest. The common thru-reflect-line rule is a phase difference between 20° and 160°.
- **Not provided:** the line impedance, de-embedded launch S-parameters, and causality or passivity checks. A VNA calibration is also out of scope. Comparing a measured network with a model is described on the [Touchstone](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/touchstone.md) page.
- **Units and conventions:** SI units and exp(+jωt). Forward transmission has negative phase, so β > 0.

## Validation

`tests/sipi/test_multiline.py` builds lines and asymmetric lumped launches from
closed-form ABCD matrices (independent of the extraction code) and checks:

- **Recovery:** exact γ = √((R+jωL)(G+jωC)) with skin-effect-like R(f) and constant loss tangent G(f), to a relative 1e-9.
  - With two and three lines, any input order, and many 2π wraps.
  - With a first-sample hint above 1 GHz, after a Touchstone round trip, and with a DC sample.
- **Wrong hint:** flagged as branch-inconsistent.
- **Noise:** the residual grows about tenfold per tenfold increase of S noise (1e-5 → 1e-3).
- **Rejection:** bad inputs are refused.

No external measurement data are used. Agreement with real measurements is not
established by these tests.

## References

- G. F. Engen, C. A. Hoer, "Thru-Reflect-Line: An improved technique for calibrating the dual six-port automatic network analyzer," *IEEE Trans. MTT*, 27(12):987–993, 1979.
- R. B. Marks, "A multiline method of network analyzer calibration," *IEEE Trans. MTT*, 39(7):1205–1215, 1991.
- M. D. Janezic, J. A. Jargon, "Complex permittivity determination from propagation constant measurements," *IEEE Microwave and Guided Wave Letters*, 9(2):76–78, 1999.
