# Optional accuracy estimate

[한국어](../../locales/ko/pages/packages/sipi/accuracy.md) · [Saved-input commands](cli.md) · [Template boxes](design.md)

A cross-section result can carry an estimate of its own error. The estimate is
off by default: results, receipts and saved documents are unchanged unless it
is requested, and it adds one larger solve.

```sh
sipi run section.json --diagnostic accuracy
```

```python
from sipi.execution import execute_saved
out = execute_saved(text, diagnostics=['accuracy'])
out['result']['accuracy']

from sipi.accuracy import estimate_accuracy
estimate_accuracy(document)          # CrossSectionDocument or TemplateSectionDocument
```

In the workbench, open **Saved analysis**, tick **Estimate mesh and box error**
and use **Run analysis** (not in a project or record run).

It applies to a top-level `sipi.cross-section/N` or `sipi.template-section/N`
input and must be the only diagnostic. Saved execution requests
(`sipi.execution-request/1`) may list it; engines before this change refuse
such requests.

## What it reports

`discretization` solves the section on its own mesh and once more with
`edge_size`, `far_size` and `grade` halved together (the refinement the
documentation uses). For each impedance quantity (`z0`, `eps_eff` for one
signal; `z_diff`, `z_common`, `eps_eff_odd`, `eps_eff_even` for a symmetric
pair) it gives:

| Field | Meaning |
|---|---|
| `value`, `refined` | base and refined result; `value` equals the result field |
| `difference_relative` | (refined − base) / base |
| `estimated_error_relative` | \|difference\| · 2^p / (2^p − 1), with assumed order p |
| `extrapolated` | refined + (refined − base) / (2^p − 1) |

`assumed_order` is 1, so the estimate is twice the refinement change. This is
a stated assumption, not a measured order. On Cohn's zero-thickness
striplines the default mesh's actual error was 1.47–1.67 times the change (an
independent comparison found 1.4–1.8), and Z0 was low; order 1 covers those
cases with a small margin. `matrices` gives the largest relative change of C
and L, and `mesh` gives both settings and node counts.

`box_truncation` is a recorded one-sided bound for open-wall templates:

| Status | When |
|---|---|
| `recorded-bound` | a template section whose box is the default of its box rule (/1: v1, /2: v2) and whose family was studied; `bound_percent` per quantity, Z0, `eps_eff` and the common/even mode biased high |
| `not-applicable` | a plain cross-section, or a template with a non-default box: enlarge the box to check |
| `not-studied` | offset, broadside, layered and coplanar stripline templates |

The bounds are the largest errors against an extrapolated unbounded box in the
2026-11-28 template box study (h 0.2 mm; t 0 and 35 µm; three w/h per family).
Layered and asymmetric variants use their base family's bound and say so
(`family_measured_directly: false`). They are not bounds outside that range.

## Checks and cost

`tests/sipi/test_accuracy_estimate.py`: the estimate covers the exact error of
Cohn striplines (w/b 0.25, 0.5, 1) and of a coupled stripline's Zdiff and
Zcommon, and the change to a twice-refined mesh for a microstrip and a coupled
microstrip; box statuses for v1, v2, a wider box, a plain cross-section, an
unstudied and a layered template; off state unchanged; a refined mesh that
passes the 300,000-point limit returns `status: failed` and keeps the base
result; CLI receipt. Without the option, `execute_saved` output, request ids
and receipts of the tested inputs are byte-identical to the previous engine.

Run time with the option (Linux, one thread, default template boxes v2):

| Template | Plain run | With accuracy | Nodes base → refined |
|---|---:|---:|---:|
| microstrip w 0.3, h 0.2 mm, 35 µm | 0.80 s | 3.48 s (4.3×) | 5,500 → 17,979 |
| coupled microstrip, gap 0.2 mm | 1.26 s | 6.04 s (4.8×) | 8,372 → 28,910 |
| grounded coplanar, gap 0.15 mm | 2.98 s | 16.10 s (5.4×) | 21,073 → 77,191 |
| stripline w 0.2, b 0.5 mm | 0.53 s | 2.20 s (4.1×) | 4,448 → 12,645 |
| conformal coated microstrip | 4.46 s | 24.32 s (5.5×) | 26,615 → 95,917 |

The run solves the base once, reuses it for the estimate, and adds the refined
solve: 4.1–5.5 times the plain run here, mostly the refined mesh's 2.8–3.7
times the nodes.
