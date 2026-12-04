# Choosing a dielectric model: causal models from datasheet Dk/Df

[한국어](../../locales/ko/pages/packages/sipi/datasheet_dielectric.md) · [Dielectric models](dielectrics.md) · [Fixed-pole fitting](dielectric_fit.md)

A material datasheet usually gives Dk and Df at a few frequencies, for example 1 GHz
and 10 GHz. The simplest input, a constant loss tangent (`Layer(..., tan_delta=...)`,
template `tan_delta`, `ConstantDielectric(eps_r, tan_delta)`), with nonzero loss
is **not a causal broadband material model**. The Kramers–Kronig relations link
the real and imaginary parts of permittivity across frequency. The passive Debye
relaxation models used here have decreasing real permittivity; causality alone
does not require every lossy material to do so. A constant model can match one
frequency, but using it across a band can produce a time response before the
signal could have reached the far end. For a 0.3 m line with Dk 4 and Df 0.02 and a 20 ps Gaussian
edge, the precursor area (the fraction of the impulse response at t < 0) is 2.9e-3 with
a constant tangent. With the causal models below it is 4.9e-5 or less, against the eye
study's 1e-4 warning level. The defaults do not change: `tan_delta` stays a constant
loss tangent. This page says what to use instead.

## Which model to use

| What you know | Recommended model |
|---|---|
| Dk and Df at one frequency | `causal_replacement(ConstantDielectric(dk, df), f)`: a `WidebandDielectric` with the same Dk and Df at `f` |
| Dk and Df at two or more frequencies (datasheet) | `fit_datasheet_dielectric(f, dk, df)`: a causal Debye fit to those points; check `accepted` and the errors |
| Dense measured permittivity | [`fit_debye`](dielectric_fit.md) at fixed poles (causal), or `TabulatedDielectric` for frequency-domain use only (not causal) |
| A lossless dielectric | `ConstantDielectric(eps_r)`: causal with zero loss |
| One frequency, frequency-domain results only | a constant `tan_delta` is adequate there |

```python
import numpy as np
from sipi import microstrip
from sipi.datasheet_dielectric import causal_replacement, fit_datasheet_dielectric
from sipi.dielectric import ConstantDielectric, dispersive_line

# Datasheet: Dk 4.4 / Df 0.016 at 1 GHz, Dk 4.2 / Df 0.018 at 10 GHz.
fit = fit_datasheet_dielectric([1e9, 1e10], [4.4, 4.2], [.016, .018])
assert fit.accepted                      # both points within 1 % (here 0.4 %)
material = fit.model                     # a DebyeDielectric: passive and causal

# Only one point known: the causal model with the same values at 1 GHz.
single = causal_replacement(ConstantDielectric(4.4, .016), 1e9)

section = microstrip(width=.5e-3, substrate_height=1e-3, eps_r=4.4)
sweep = dispersive_line(section, [1e8, 1e9, 1e10], materials={'substrate': material})
```

The fitted model is an ordinary `DebyeDielectric`, so it is saved with
`dielectric_to_dict` as `sipi.dielectric/1` kind `debye` and is accepted wherever a
material is: [`dispersive_line`](dielectrics.md), the
[transmission-line documents](line_model.md) and studies. The time-domain Debye ladder
engines take only 1 to 4 poles (pole matrices for coupled and multiconductor lines), and the
default realization has 36; pass `max_poles` and `band_hz` for those engines (see
[time-domain use](#time-domain-use-fewer-poles)).

## Models in SIPI

| Model | Causal | Input it needs |
|---|---|---|
| `ConstantDielectric(eps_r, tan_delta)` | only with `tan_delta = 0` | Dk, Df at any one frequency |
| `WidebandDielectric(eps_ref, tan_delta_ref, reference_hz, low_hz, high_hz)` | yes (finite-band Djordjevic-Sarkar law) | Dk, Df at one frequency |
| `DebyeDielectric(eps_inf, strengths, relaxation_hz)` | yes | poles and strengths |
| `TabulatedDielectric(frequency, eps_r, tan_delta)` | no (interpolates samples) | a table |
| `fit_debye` | yes (Debye result) | dense samples and fixed poles |
| `fit_datasheet_dielectric` | yes (Debye result) | Dk, Df at 1 to 32 frequencies |
| `causal_replacement` | yes (`WidebandDielectric`) | a `ConstantDielectric` and a frequency |
| `PrincipalAxisDielectric`, `TensorDebyeDielectric`, `fit_tensor_debye` | as their scalar parts | anisotropic data; see [principal-axis dielectrics](principal_dielectrics.md) |

## How the datasheet fit works

The model is a relaxation spectrum that is constant in log frequency on each segment
between `low_hz` (default 1 kHz), the datasheet frequencies and `high_hz` (default
1 THz). On a segment [a, b] with level s it contributes s·log((b + jf)/(a + jf)), the
finite-band law of `WidebandDielectric`; with one point the whole band is one segment.
Each segment is realized by `poles_per_decade` (default 4) Debye poles at log midpoints,
weighted by their width in ln f; with 4 per decade the realization differs from the
analytic band law by at most 1.4e-5 relative between 10 kHz and 100 GHz. The unknowns
are eps_inf − 1 and the segment levels, all nonnegative, so the model is passive and
satisfies Kramers-Kronig by construction; a numerical Kramers-Kronig integral of the
fitted loss reproduces its real part to 1.2e-7.

The fit minimizes the squared relative Dk and Df errors at the points (nonnegative least
squares). With N ≥ 2 points there are N + 2 unknowns for 2N values: two points are
matched exactly when a causal model can match them, more points in the least-squares
sense. Points that no passive causal relaxation can give (for example Dk rising with
frequency while lossy, or a Dk drop far larger than Df allows) return the closest causal
model with `accepted` False; the errors are kept in `dk_error` and `df_error`
(model/datasheet − 1), and `max_error` (default 0.01) sets the acceptance. A typical
datasheet pair (4.4/0.016 at 1 GHz, 4.2/0.018 at 10 GHz) is matched within 0.4 %.

`low_hz` and `high_hz` are rolloffs, not a validity range: outside the datasheet
frequencies the model extrapolates in the way causality requires, not from measurement.
The low-frequency relaxation makes a slow time-domain tail: in the time-domain example
above the single-point replacement's precursor is 4.9e-5 in a 100 ns window and 2.6e-6
in 400 ns (the tail wraps round the window), while the constant tangent stays at 2.9e-3
for any window.

## Time-domain use: fewer poles

`fit_datasheet_dielectric(..., max_poles=K, band_hz=(f_low, f_high))` (K from 1 to 4)
replaces the model by one with at most K poles for the Debye ladder engines. It tries
1, 2, ... poles, optimizes their frequencies and solves their strengths, minimizing the
larger of two errors: the relative Dk/Df difference from the full model over `band_hz`
and the relative error at the datasheet points. It keeps the first count with both
within `max_error`. `full_model` keeps the full model and `reduction_error` the
difference; outside `band_hz` the reduced model is not fitted. Choose `band_hz` to cover
the signal's spectrum. Without these arguments nothing changes.

Measured for the datasheet pair above (4.4/0.016 at 1 GHz, 4.2/0.018 at 10 GHz) on one
Linux core. The full model, by `poles_per_decade`:

| poles_per_decade | Poles | Error at the points | Difference from the analytic band law, 10 kHz–100 GHz | Fit time | Spectral (FFT) line response, 40,000 points |
|---|---|---|---|---|---|
| 2 | 18 | 0.35 % | 2.5e-4 | 1.0 ms | 23 ms, 2 MiB |
| 4 (default) | 36 | 0.39 % | 1.4e-5 | 0.9 ms | 29 ms, 2 MiB |
| 8 | 72 | 0.40 % | 3.6e-6 | 1.2 ms | 41 ms, 2 MiB |

Reduced models with `band_hz=(1e8, 5e10)`. The Debye ladder engine ran a 0.1 m,
50 Ω line in 128 cells with 4000 time samples (4 ns, 30 ps ramp). The step-response
difference is that of a 0.3 m line, relative to the full model:

| Poles | Largest Dk/Df difference over 0.1–50 GHz | Error at the points | Step-response difference | Reduction time | Ladder engine time, peak memory |
|---|---|---|---|---|---|
| 1 | 30 % | 13 % | 4.8e-2 | 0.03 s | 0.79 s, 75 MiB |
| 2 | 7.5 % | 4.8 % | 1.0e-2 | 0.14 s | 0.90 s, 117 MiB |
| 3 | 0.97 % | 0.97 % | 1.3e-3 | 0.34 s | 1.32 s, 159 MiB |
| 4 | 0.92 % | 0.92 % | 9.5e-4 | 0.55 s | 2.16 s, 202 MiB |

With `max_error=0.01` the call keeps three poles for this band. The engine's time and
memory grow with the poles (about 40 MiB per pole here), and the full 36-pole model is
refused by the engine. Spectral (FFT) time-domain use evaluates the permittivity on the
frequency grid, so it can keep the full model at little cost. A wider band needs more
poles: 10 MHz–100 GHz reached 1.5 % with four.

## Why the default does not change

This section is decision material: what would change if a lossy constant loss tangent were
replaced by the causal model by default.

### Where a lossy constant tangent is used

- Library defaults: none. Every `tan_delta` default (templates, `Layer`,
  `ConstantDielectric`) is 0, which is lossless and already causal.
- Examples: 4 of the 16 scripts in `examples/sipi` (`coated_trace`, `pcb_lines`,
  `polygon_mask`, `volume_line`), each with tan δ 0.02.
- Documentation examples: 110 English pages (mirrored in Korean). Most use 0.02, some
  0.003, others 0.01–0.03.
- Workbench forms: tan δ defaults to 0 for the uniform dielectric and the coating, 0.01
  and 0.02 for the layered lower and upper dielectrics, and 0.01 for the gap; one preset
  sets 0.02. The saved examples use 0.01 and 0.02.
- Tests: 105 of 519 test modules and 8 reference-data JSON files.

### What changes in results

`causal_replacement` with the reference at 1 GHz or 10 GHz, against the constant tangent.
Dielectric only (R = 0), on a 0.1 m line. S21 is the matched-line transfer exp(−γl), and
the precursor uses a 20 ps edge. A microstrip's C depends on the substrate's complex
permittivity through one field solve per value; a cubic fit in ε to 12 solves reproduced a
held-out solve to 1.7e-7. Entries are at 1 / 10 / 20 GHz.

| Line (constant-tangent values) | Reference | Z0 | εeff | α (dB/m) | S21 phase (°) | Group delay (ps) | Precursor area |
|---|---|---|---|---|---|---|---|
| Microstrip w 0.5 mm, h 1 mm, εr 4, tan δ 0.02 (Z0 99.05 Ω, εeff 2.815, α 2.60/26.0/52.0, delay 559.6 ps, precursor 2.6e-3) | 1 GHz | 0 / +1.27 / +1.67 % | 0 / −2.50 / −3.25 % | 0 / +0.72 / +0.47 % | 0 / +25.3 / +66.0 | −3.0 / −10.1 / −12.2 | 1.2e-5 |
| | 10 GHz | −1.23 / 0 / +0.38 % | +2.51 / 0 / −0.76 % | −0.69 / 0 / −0.26 % | −2.5 / 0 / +15.3 | +4.0 / −3.1 / −5.2 | 1.1e-5 |
| Stripline w 0.5 mm, b 1 mm, εr 4, tan δ 0.02 (Z0 50.0 Ω, εeff 4.00, α 3.64/36.4/72.8, delay 667.2 ps, precursor 3.1e-3) | 1 GHz | 0 / +1.50 / +1.96 % | 0 / −2.93 / −3.82 % | 0 / +0.92 / +0.73 % | 0 / +35.5 / +92.5 | −4.2 / −14.2 / −17.2 | 1.6e-5 |
| | 10 GHz | −1.44 / 0 / +0.45 % | +2.95 / 0 / −0.89 % | −0.88 / 0 / −0.20 % | −3.5 / 0 / +21.4 | +5.6 / −4.3 / −7.3 | 1.6e-5 |
| Microstrip as above, tan δ 0.003 (α 0.39/3.90/7.80, precursor 4.0e-4) | 1 GHz | 0 / +0.19 / +0.25 % | 0 / −0.38 / −0.49 % | 0 / −0.38 / −0.96 % | 0 / +3.8 / +9.8 | −0.46 / −1.5 / −1.8 | 1.8e-6 |
| | 10 GHz | −0.19 / 0 / +0.06 % | +0.38 / 0 / −0.11 % | +0.38 / 0 / −0.58 % | −0.38 / 0 / +2.3 | +0.60 / −0.46 / −0.78 | 1.8e-6 |

The results match at the reference frequency. Away from it εeff moves by about
(2/π)·tan δ·ln(f/f_ref), and Z0 and phase follow. The constant tangent has a
frequency-independent group delay, while the causal model's delay falls with frequency.
Loss changes by under 1 %. The time-domain precursor falls by two orders of magnitude.

### What a default change would break or cost

- Saved formats: `tan_delta` in `sipi.cross-section` layers and regions, template
  documents and workbench projects means a constant tangent. A causal default needs a
  reference frequency (and band) per material. That means new versions of the
  cross-section, template-section and line documents and of workbench projects, while
  old files keep giving their old results.
- Recorded values: the 105 test modules and 8 reference files with lossy `tan_delta`
  change wherever f differs from the reference. The independent cross-checks built on a
  constant tangent would need causal counterparts.
- Computation: a constant tangent needs one complex field solve for every frequency; a
  frequency-dependent material needs one per frequency. Microstrip at the default mesh:
  one analysis 0.53 s; dispersive extraction at 1/10/100 frequencies 0.55/0.79/3.97 s.

### Options

| Option | What changes | Cost | Results that change |
|---|---|---|---|
| Recommend only (now) | this page | none | none |
| New examples causal | new pages and examples use `fit_datasheet_dielectric` or `causal_replacement`; existing ones unchanged | low, page by page | only new examples |
| Switch the default with new versions | lossy `tan_delta` with a reference frequency becomes causal in new document versions; old versions unchanged | high: schemas, workbench forms and projects, 105 test modules reviewed, recorded values, a solve per frequency | every lossy result away from the reference frequency, in the new versions |

## What does not change

`Layer(..., tan_delta=...)`, template `tan_delta` arguments, saved documents and every
recorded value keep the constant loss tangent. Changing that default would change
results and is a separate decision. No DC conductivity, magnetic dispersion or
measured material validation is included; check Dk/Df against the material's own data
at the frequencies that matter.
