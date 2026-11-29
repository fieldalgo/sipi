# Choosing a dielectric model: causal models from datasheet Dk/Df

[한국어](../../locales/ko/pages/packages/sipi/datasheet_dielectric.md) · [Dielectric models](dielectrics.md) · [Fixed-pole fitting](dielectric_fit.md)

A material datasheet usually gives Dk and Df at a few frequencies, for example 1 GHz
and 10 GHz. The simplest input, a constant loss tangent (`Layer(..., tan_delta=...)`,
template `tan_delta`, `ConstantDielectric(eps_r, tan_delta)`), is **not causal**: by
Kramers-Kronig, a material that loses energy must have a permittivity that falls with
frequency. At one frequency, or in a narrow band, the difference is small. In the time
domain it is not: the response of a lossy line arrives before the signal could have
reached the far end. For a 0.3 m line with Dk 4 and Df 0.02 and a 20 ps Gaussian
edge, the precursor area (the fraction of the impulse response at t < 0) is 2.9e-3 with
a constant tangent. With the causal models below it is 4.9e-5 or less, against the eye
study's 1e-4 warning level. The defaults do not change: `tan_delta` stays a constant
loss tangent. This page says what to use instead.

## Which model to use

| What you know | Recommended model |
|---|---|
| Dk and Df at one frequency | `causal_replacement(ConstantDielectric(dk, df), f)`: a `WidebandDielectric` with the same Dk and Df at `f` |
| Dk and Df at two or more frequencies (datasheet) | `fit_datasheet_dielectric(f, dk, df)`: a causal Debye model through those points |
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

## What does not change

`Layer(..., tan_delta=...)`, template `tan_delta` arguments, saved documents and every
recorded value keep the constant loss tangent. Changing that default would change
results and is a separate decision. No DC conductivity, magnetic dispersion or
measured material validation is included; check Dk/Df against the material's own data
at the frequencies that matter.
