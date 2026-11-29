# Accuracy-estimate order check

[한국어](README.ko.md)

This unshipped developer study checks the order `sipi.accuracy` assumes
(`ASSUMED_ORDER = 1`: the estimated error is twice the change from the default
mesh to one refinement) on template families beyond the zero-thickness Cohn
striplines it was chosen on. The criteria below were committed before the
first run; changing them afterwards makes a new study.

## Method

`cases.json` lists twelve template sections with the v2 default box: microstrip
(35 µm, zero thickness, layered), coupled microstrip, grounded coplanar, coupled
grounded coplanar, unbacked coplanar, coated and conformal-coated microstrip,
stripline, offset stripline and broadside stripline. Each case is solved at
levels 0–3: level 0 is the default mesh, level k divides `edge_size`,
`far_size` and `grade` by 2^k (the refinement the estimate uses). The mesher
point limit is raised for the study only.

For each impedance quantity q (Z0 and `eps_eff`, or Zdiff, Zcommon and the odd
and even `eps_eff` of a pair) with level changes d1, d2, d3:

- estimate E = |d1 / q0| · 2 (what the product reports at order 1);
- observed orders log2|d1/d2| and log2|d2/d3| are reported;
- reference R: when d2 and d3 have the same sign and |d3| < |d2|, R = q3 +
  d3 / (2^p − 1) with p = log2|d2/d3| clipped to [0.5, 3]; otherwise R = q3
  and the quantity is marked not asymptotic;
- actual error e = |q0 / R − 1|; the error against q3 alone is also reported.

A quantity whose three changes are all below 2·10⁻⁵ relative is
`below-noise` and not judged (for example the `eps_eff` of a homogeneous
stripline).

## Criteria

- A (coverage): E ≥ e for every judged quantity: coverage 100 %.
- B (over-estimation): E / e ≤ 4 for every judged quantity with e ≥ 0.01 %.

If A fails in a family, that family gets a safety factor F = 1.25 × the largest
e / E in the family, rounded up to 0.05, and the estimate there becomes F times
the order-1 estimate. If A fails in half the families or more, one global
factor is set the same way over all of them. A failure of B is reported with
the numbers; this round does not make any estimate smaller.

## Running

```sh
python tools/accuracy_order/run.py run tools/accuracy_order/cases.json OUT.json
python tools/accuracy_order/run.py judge OUT.json
```

The run takes about an hour on one machine (the finest level has about 40
times the default nodes).

## Result of the first run (2026-11-29)

Raw values: `run-2026-11-29.json` (Linux, Python 3.13, two BLAS threads; the
finest meshes have 0.17–1.48 million nodes). `judge` on it gives:

| Quantities | Judged | Covered (A) | Observed order | Order-1 estimate / actual |
|---|---:|---:|---:|---:|
| Z0, Zdiff, Zcommon | 15 | 15 | 1.25–1.95 | 1.25–1.48 |
| `eps_eff`, odd/even `eps_eff` | 11 | 6 | 0.11–2.09 | 0.48–1.45 |

Five quantities are `below-noise` (homogeneous stripline `eps_eff`). A fails:
coverage 21 of 26 (80.8 %); the misses are `eps_eff` quantities of the
microstrip, coupled microstrip, grounded coplanar and coupled grounded
coplanar families, worst the zero-thickness microstrip `eps_eff` (actual /
estimate 2.10). B passes. Four of eight families missed, so the rule sets one
global factor, 1.25 × 2.10 rounded up to 0.05 = 2.65
(`sipi.accuracy.SAFETY_FACTOR`). With it every judged quantity is covered and
the largest estimate / actual is 3.91, within B. Z0 was low in every case.
