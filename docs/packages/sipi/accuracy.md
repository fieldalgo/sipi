# Optional accuracy estimate

[한국어](../../locales/ko/pages/packages/sipi/accuracy.md) · [Saved-input commands](cli.md) · [Template boxes](design.md)

A cross-section result can carry an estimate of its own error. The estimate is
off by default: results, receipts and saved documents are unchanged unless it
is requested, and it adds one larger solve.

```sh
sipi run section.json --diagnostic accuracy
```

<!-- example: not run, fragment, text is the JSON text of a saved section and document a prepared section document -->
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
| `kind`, `safety_factor` | `impedance` (`z0`, `z_diff`, `z_common`) or `permittivity` (the `eps_eff` quantities), and the factor applied |
| `sign_group` | permittivity quantities only: `rising` when `refined` is above `value`, otherwise `other` |
| `difference_relative` | (refined − base) / base |
| `estimated_error_relative` | \|difference\| · 2^p / (2^p − 1) · `safety_factor`, with assumed order p |
| `extrapolated` | refined + (refined − base) / (2^p − 1) |

`assumed_order` is 1; `safety_factor` is 1.05 for impedance quantities, and
for permittivity quantities 1.15 when they rise on refinement and 2.65
otherwise (`safety_factors` and `permittivity_sign_factors` list them), so the
estimate is 2.1, 2.3 or 5.3 times the refinement change. Order 1 was chosen on
Cohn's zero-thickness striplines, where the default mesh's actual error was
1.47–1.67 times the change (an independent comparison found 1.4–1.8) and Z0
was low. The factors come from order checks on template sections with
criteria fixed before each run (`tools/accuracy_order`). The first, on twelve
sections:

| Quantities | Observed order | Order-1 estimate / actual error | Covered by order 1 |
|---|---:|---:|---:|
| Z0, Zdiff, Zcommon (15) | 1.25–1.95 | 1.25–1.48 | 15 of 15 |
| `eps_eff`, odd/even `eps_eff` (11) | 0.11–2.09 | 0.48–1.45 | 6 of 11 |

The five misses were in four of eight families (microstrip, coupled microstrip,
grounded and coupled grounded coplanar), worst a zero-thickness microstrip
`eps_eff` (0.020 % actual against 0.009 % estimated). Its registered rule set
1.25 times the worst under-estimate, rounded up to 0.05: 2.65 for
permittivity quantities, and 1.05 for impedance quantities (worst 0.80). Two
further studies, each on 13 template sections the earlier ones did not use
(dielectric constants 2.2–10.2 in the second), checked the impedance factor:

| Study | Impedance quantities covered with 1.05 | Estimate / actual (1.05) | With 2.65 |
|---|---:|---:|---:|
| 2 | 20 of 20 | 1.31–1.56 | 3.31–3.93 |
| 3 (registered before its run) | 20 of 20 | 1.26–1.56 | 3.18–3.93 |

Permittivity estimates with 2.65 covered every judged quantity in both and
were 2.3–25 times the actual error (above 4 times on some coated and layered
sections). On the first three studies, permittivity quantities that rose on
refinement (every coated section among them) had actual / order-1 estimate
0.57–0.90, and those that fell 0.86–2.10, so the same rule gives 1.15 to a
rising quantity and keeps 2.65 otherwise. Two studies registered before their
runs, on sections no earlier study used, checked it:

| Study | Sections | Rising: covered, estimate / actual | Otherwise: covered, estimate / actual | Verdict |
|---|---:|---:|---:|---|
| 4 | 13 | 13 of 13, 1.42–8.48 (1.42–2.86 at ≥ 0.01 %) | 4 of 4, 1.36–3.27 | too few falling quantities; not adopted |
| 5 | 17 | 5 of 5, 1.70–1.97 (two at ≥ 0.01 %) | 18 of 18, 1.89–3.17 | criteria met; adopted |

Study 4 also found three plain sections on εr 2.2–3.0 that rose; they were
covered. The rising evidence above the 0.01 % floor is thin (Study 5 had
two such quantities). The actual error is against levels 2–3 extrapolated with their
observed order; Z0 was low in every case. These are observations on the
listed sections, not a bound. `matrices` gives the largest relative change of
C and L, and `mesh` gives both settings and node counts.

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
unstudied and a layered template; the factor by kind and, for permittivity quantities, by sign; off state unchanged; a refined mesh that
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
