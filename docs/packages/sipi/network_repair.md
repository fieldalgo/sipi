# Measured-network diagnostics and explicit repairs

[한국어](../../locales/ko/pages/packages/sipi/network_repair.md) · [Touchstone 2.0 files](touchstone2.md) · [Measured-versus-model comparison](network_comparison.md)

Measured S-parameters are often slightly nonpassive or nonreciprocal and may
lack a DC sample. `diagnose_network` reports this; `repair_network` changes a
network only in the ways you ask for and records exactly what it changed. The
input network is never modified.

```python
import numpy as np
from sipi import LineNetwork, diagnose_network, repair_network, rlgc_network

f = [1e7, 5e8, 1e9, 2e9]
line = rlgc_network(f, R=[[5.]], L=[[400e-9]], G=[[1e-3]], C=[[160e-12]],
                    length=0.1, names=['s'])
s = np.array(line.s); s[2] *= 1.05                    # a nonpassive sample at 1 GHz
measured = LineNetwork(f, s, line.z_ref, line.port_names)

report = diagnose_network(measured).to_dict()
assert report['passivity']['violating_ranges_hz'] == [[1e9, 1e9]]

fixed = repair_network(measured, passivity_limit=1.0, dc_method='real-even-quadratic')
change = fixed.changes[1]                             # dc first, then passivity
assert change['changed_frequency_hz'] == [1e9]
assert fixed.after.to_dict()['passivity']['max_singular_value'] <= 1 + 1e-14
```

`diagnose_network` returns a `NetworkDiagnosis` (`frequency` [Hz], per-sample
`max_singular_value` and `reciprocity_residual`, `passivity_tolerance`,
`passive`, `to_dict()`). `repair_network` returns a `NetworkRepair`: the
untouched `original`, the `repaired` network, one `changes` record per repair and
the `before` and `after` diagnoses.

## Diagnosis

`diagnose_network(network, *, passivity_tolerance=0.0)` returns raw values:

- `passivity`: the largest singular value of S and its frequency, the number
  of samples above 1 + `passivity_tolerance` and the frequency ranges (first
  and last sample of each consecutive run) where that happens;
  `max_singular_value` per sample is on the returned object.
- `reciprocity`: the largest |S − Sᵀ| and its frequency.
- `grid`: sample count, first and last frequency, `has_dc`, the smallest and
  largest step and their relative spread (max − min)/max. No uniformity
  threshold is applied.
- `causality`: `not assessed`. Causality is neither diagnosed nor repaired
  here; minimum-phase or Kramers–Kronig corrections are out of scope.

## Repairs (all off by default)

`repair_network(network, *, dc_method=None, dc_value=None, symmetrize=False,
passivity_limit=None)` applies the selected repairs in this order:

1. **DC sample** (only when there is none): `real-linear` extrapolates Re S
   linearly from the first two samples; `real-even-quadratic` fits
   Re S = a + b·f² through them, since Re S is even in f; `given` uses
   `dc_value`, a real matrix. Im S at DC is zero for a real network. The added
   sample also passes through the later repairs.
2. **Reciprocity** (`symmetrize=True`): S → (S + Sᵀ)/2. This is idempotent and
   never increases the largest singular value.
3. **Passivity** (`passivity_limit`, for example 1.0): at samples whose largest
   singular value exceeds the limit, S = U·min(Σ, limit)·Vᴴ. The change has
   spectral norm σmax − limit; other samples are copied bit for bit. A
   symmetric S stays symmetric (to rounding).

Each record in `changes` names the repair and gives the changed frequencies,
the largest entry change max|ΔS| and the largest spectral-norm change with
their frequencies (passivity also gives the limit and how many samples were
clipped; DC gives the method, the added S and its largest singular value).
`before` and `after` are full diagnoses. Results are reconstructed with an
SVD, so a clipped singular value can exceed the limit by a few units of
rounding (about 1e-15).

Repairs change data: keep the original file and the change records with any
result that uses a repaired network. A repair does not make a measurement
more accurate or a fixture removal more valid.
