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

## Study 2: a factor per quantity kind (registered before its validation run)

The first run under-estimated only `eps_eff`-type quantities; impedances were
covered with margin. Fitting a factor per kind on that same run would be
adjusted in-sample, so this study keeps the first run as the calibration set
and judges the factors on a separate validation set. Everything below was
committed before the validation run.

**Kinds.** Impedance: `z0`, `z_diff`, `z_common`. Permittivity: `eps_eff`,
`eps_eff_odd`, `eps_eff_even`. The estimate reports no other quantity
(`matrices` is a change, not an estimate; delay follows `eps_eff`), so there is
no third kind. Pairs that are not even/odd symmetric (asymmetric and layered
broadside pairs) get no quantities and are not in the study.

**Factors.** From the calibration run (`run-2026-11-29.json`): per kind,
1.25 × the largest actual / order-1 estimate, rounded up to 0.05, at least 1.
This gives impedance 1.05 (worst 0.80) and permittivity 2.65 (worst 2.10);
`judge-kinds` recomputes them and stops if they differ from these values.

**Validation set.** `validation_cases.json`: 13 template sections absent from
`cases.json` (coupled, coplanar, layered and coupled layered stripline; coupled
and coated unbacked coplanar; coated and layered grounded coplanar; coupled
coated, coupled conformal-coated and coupled layered microstrip; layered coated
microstrip), other w/h, thickness 0, 17.5, 18 and 35 µm, v2 default boxes,
levels 0–3 as before. Reference, noise rule and the 2·10⁻⁵ `below-noise`
threshold are those of the first study. A case that fails at any level (mesh
limit, memory) is reported and left out; at least 12 cases must complete.

**Criteria on the validation set** (same form as A and B):

- A′: every judged quantity covered by its kind's factor (100 %);
- B′: estimate / actual ≤ 4 where the actual error is ≥ 0.01 %.

**Outcome.** If at least 12 cases complete and A′ and B′ hold, the product
uses the kind factors: each quantity reports `kind` and its `safety_factor`,
and the top-level `safety_factor` (added on this branch, not released) is
replaced by `safety_factors` = {"impedance": 1.05, "permittivity": 2.65}.
Otherwise the global factor 2.65 stays and the cause is recorded. Coverage
under the global 2.65 is reported either way.

**Report only.** For each permittivity quantity, the first-level change
relative to the matching impedance change (`first_change_vs_impedance`), to
see whether a small `eps_eff` change marks the cancellation described next.

**Why `eps_eff` converged at order 0.1.** On the zero-thickness microstrip the
three level changes of `eps_eff` are −0.0047, −0.0044 and −0.0032 %: one sign,
not oscillating, but hardly shrinking. `eps_eff = C / C0` and both
capacitances carry nearly the same discretization error, which cancels in the
ratio; the first change is small through cancellation, not because the value
has converged, and one refinement cannot tell the two apart. Reporting such a
quantity as "not estimable" would be more honest than a larger factor if it
could be detected; with one refinement it cannot be detected directly, so
this study only records the indicator above. A rule built on it would be a
further registered study.

### Result of Study 2 (2026-11-29)

Raw values: `validation-run-2026-11-29.json`. The first eleven cases come from
one run that a 2-hour job limit stopped during case 12; cases 12 and 13 come
from a second run with the same tool and settings, merged in case order. All
13 cases completed (finest meshes 0.18–2.31 million nodes). `judge-kinds`
recomputed the registered factors (impedance 1.05, permittivity 2.65).

| Kind | Judged | Covered | Observed order | Estimate / actual with kind factor | With global 2.65 |
|---|---:|---:|---:|---:|---:|
| impedance | 21 | 21 | 1.36–1.95 | 1.31–1.56 | 3.31–3.93 |
| permittivity | 15 | 15 | 0.83–2.61 | 2.38–25.1 | same |

Seven permittivity quantities are `below-noise`. A′ holds (100 %). B′ fails:
three permittivity quantities with an actual error of at least 0.01 % are
over-estimated by more than 4 times (coated unbacked coplanar `eps_eff` 4.10,
coated grounded coplanar `eps_eff` 4.06, coupled coated microstrip
`eps_eff_odd` 4.03). Under the registered outcome the kind factors are not
adopted and the global factor 2.65 stays. The failing quantities carry the
permittivity factor 2.65 in both schemes, so the global factor fails B′ on
them too; the impedance kind alone (1.05) covered every case with
1.31–1.56. The largest ratio, 25.1, is a coupled layered microstrip
`eps_eff_even` with an actual error of 0.001 %, below the B′ floor.
`first_change_vs_impedance` was 0.017–0.178 here; no permittivity quantity
was under-estimated in this set, so it says nothing yet about detection.

## Study 3: an impedance-only factor (registered before its validation run)

Study 2 failed only on permittivity quantities; impedances alone, with the
factor 1.05, were covered at 1.31–1.56 times. That proposal (impedance factor
1.05, permittivity keeps 2.65) was formed after seeing the Study 2 validation
set, so judging it on that set again would be in-sample. This study judges it
on a third set that neither earlier study used. Everything below was
committed before the validation run.

**Factors (fixed, not refitted).** Impedance (`z0`, `z_diff`, `z_common`):
1.05, the Study 2 calibration value. Permittivity (`eps_eff`, `eps_eff_odd`,
`eps_eff_even`): 2.65, the current product factor, unchanged by this study.

**Validation set.** `impedance_cases.json`: 13 template sections whose
templates appear in neither `cases.json` nor `validation_cases.json` (dual and
coupled dual stripline; layered and coupled layered coplanar stripline;
one-sided grounded coplanar; layered coated and coupled coated grounded
coplanar; layered, coupled coated and coupled layered unbacked coplanar;
coupled layered coated microstrip; layered conformal-coated microstrip;
coupled layered grounded coplanar). Dielectric constants span 2.2–10.2 (the
earlier sets used 3.2–4.4), thickness 0, 17.5, 18 and 35 µm, v2 default
boxes, levels 0–3, the reference and noise rules of the first study. While
choosing the set only node counts at level 0 were looked at, no quantity:
conformal-coated grounded and unbacked coplanar sections had 60–110 thousand
level-0 nodes (about 59 times that at level 3) and were replaced by the
layered coated grounded coplanar and coupled coated unbacked coplanar
templates; one coating height was raised to exceed its trace thickness. The
set has 6 single lines and 7 symmetric pairs, so 20 impedance quantities.

**Criteria on the validation set** (impedance quantities only):

- enough: at least 12 cases complete all four levels and at least 15
  impedance quantities are judged;
- A3 (coverage): every judged impedance quantity is covered with factor 1.05
  (100 %);
- B3 (over-estimation): estimate / actual ≤ 2.5 for every judged impedance
  quantity with actual error ≥ 0.01 %. The limit is tighter than B (4) on
  purpose: the change is only worth making if impedance estimates become
  clearly tighter than under 2.65 (3.3–3.9 times in Studies 1 and 2).

**Outcome.** If enough, A3 and B3 hold, the product uses factor 1.05 for
impedance quantities and keeps 2.65 for permittivity quantities, and each
quantity reports its kind and factor. Otherwise the global factor 2.65 stays
and the cause is recorded.

**Report only.** Permittivity quantities under the unchanged 2.65: coverage,
estimate / actual, and any quantity under-covered or over 4 at the 0.01 %
floor. An under-covered permittivity quantity does not change the impedance
verdict; it is recorded as a finding about the current product factor for a
separate study. Impedance estimate / actual under 2.65 is reported for
comparison.

**Running.** The set is run in parts that fit a 2-hour job (`run --only`),
then joined in case order (`merge`); every part uses the same tool, settings
and engine. `judge-impedance` gives the verdict:

```sh
python tools/accuracy_order/run.py run tools/accuracy_order/impedance_cases.json PART1.json --max-points 3000000 --only ID,ID,...
python tools/accuracy_order/run.py merge tools/accuracy_order/impedance_cases.json RUN.json PART1.json PART2.json ...
python tools/accuracy_order/run.py judge-impedance RUN.json
```

The engine is the pin of this branch (OpenPhysics `12c97b47`), not the
`96aad05f` pin of Studies 1 and 2; the factor is judged with the engine the
product ships.

**Recount of Study 2.** `judge-impedance` on the Study 2 validation run (an
in-sample sanity check of the tool, not evidence for this study) gives 20
judged impedance quantities, all covered at 1.31–1.56, and 15 judged plus 5
`below-noise` permittivity quantities; `judge-kinds` gives the same counts.
The Study 2 result text above says 21 and 7; the tool's counts are 20 and 5.

### Result of Study 3 (2026-12-08)

Raw values: `impedance-run-2026-12-08.json` (Linux, Python 3.13, two BLAS
threads per part, engine `12c97b47`), joined with `merge` from three parts
run as planned: cases 1–6 and 7–10 at the same time, then 11–13. All 13 cases
completed (finest meshes 0.21–2.30 million nodes). `judge-impedance` on it:

| Kind | Judged | Covered | Observed order (levels 1–3) | Estimate / actual, proposed factor | With global 2.65 |
|---|---:|---:|---:|---:|---:|
| impedance (factor 1.05) | 20 | 20 | 1.36–1.95 | 1.26–1.56 | 3.18–3.93 |
| permittivity (factor 2.65) | 16 | 16 | 0.21–4.36 | 2.27–4.65 | same |

Every judged quantity was asymptotic (levels 2 and 3 changed with one sign,
shrinking). Enough (13 cases, 20 impedance quantities), A3 (100 %) and B3
(largest 1.56, limit 2.5) hold, so under the registered outcome the product
uses factor 1.05 for impedance quantities and keeps 2.65 for permittivity
quantities. Four permittivity quantities were `below-noise`.

Report only, permittivity under 2.65: no quantity was under-covered; four with
an actual error of at least 0.01 % were over-estimated by more than 4 times
(coupled coated grounded coplanar `eps_eff_odd` 4.32, layered conformal-coated
microstrip `eps_eff` 4.08, layered coated grounded coplanar `eps_eff` 4.08,
coupled layered coated microstrip `eps_eff_odd` 4.03), the same pattern as in
Study 2: coated and layered sections whose `eps_eff` converges faster than
order 1. A limit for the permittivity factor is a separate study.

## Study 4: a permittivity factor by the sign of the first change (registered before its validation run)

Under 2.65, permittivity quantities were over-estimated by more than 4 times
on some coated and layered sections in Studies 2 and 3, while the factor is
needed at 2.65 for the zero-thickness microstrip `eps_eff` of Study 1.

**Diagnosis (on the three runs already seen: Studies 1–3, 42 judged
permittivity quantities).** What separates the two is not the kind but the
sign of the first change. Where refining raises the value (26 quantities,
among them every coated section), actual / order-1 estimate is 0.57–0.90 and
the observed order mostly near 2: 2.65 over-estimates. Where refining lowers
it (16 quantities, among them every plain microstrip, grounded and unbacked
coplanar section), it is 0.86–2.10, the 2.10 being the zero-thickness
microstrip (C/C0 cancellation): these need 2.65. Layered sections without a
coating fall in both groups. The product sees the sign from its one
refinement, so a factor by sign can be applied at run time; the structure
(coating, layers) is not used because the sign is the observed quantity and
covers it.

**Factors (fixed).** By the registered rule (1.25 times the worst actual /
estimate, rounded up to 0.05, at least 1) over the three runs: rising (refined
value above the base) 1.15 (worst 0.897); otherwise, falling or equal, 2.65
(worst 2.097). `judge-permittivity` recomputes them from the three runs and
stops if they differ. Impedance keeps 1.05 and is not judged here.

**Validation set.** `permittivity_cases.json`: 13 sections absent from the
three earlier sets: six templates no study used (coupled layered coated
grounded and unbacked coplanar, layered coated unbacked coplanar, layered
conformal-coated grounded coplanar, coupled layered conformal-coated
microstrip) and seven earlier templates at new dimensions and materials
(microstrip at εr 10.2 and 2.2 with zero thickness, coupled microstrip εr
6.15, grounded coplanar εr 2.2, unbacked coplanar εr 10.2, coupled grounded
coplanar εr 3.0, coated microstrip on εr 10.2, layered stripline 2.2/6.15).
Plain sections are included on purpose: the falling group is where the
factor is needed. Only level-0 node counts were looked at (0.27 million in
total), no quantity. v2 default boxes, levels 0–3, reference and noise rules
of the first study; 18 permittivity quantities if none is `below-noise`.

**Criteria on the validation set** (permittivity quantities):

- enough: at least 12 cases complete, at least 15 permittivity quantities
  judged, and at least 5 in each sign group;
- A4 (coverage): every judged permittivity quantity covered by its group's
  factor (100 %);
- B4 (over-estimation): estimate / actual ≤ 4 where the actual error is at
  least 0.01 % (criterion B, which 2.65 failed in Studies 2 and 3).

**Outcome.** If enough, A4 and B4 hold, the product uses 1.15 for a
permittivity quantity whose refined value is above its base value and 2.65
otherwise, reporting the factor per quantity; results do not change.
Otherwise the permittivity factor stays 2.65 and the cause is recorded.

**Report only.** Impedance under the landed 1.05 on this set (coverage,
estimate / actual; an under-covered impedance is a finding about the product
factor), and permittivity under the single 2.65 for comparison.

```sh
python tools/accuracy_order/run.py run tools/accuracy_order/permittivity_cases.json PART.json --max-points 3000000 --only ID,...
python tools/accuracy_order/run.py merge tools/accuracy_order/permittivity_cases.json RUN.json PART1.json PART2.json ...
python tools/accuracy_order/run.py judge-permittivity RUN.json
```

### Result of Study 4 (2026-12-09)

Raw values: `permittivity-run-2026-12-09.json` (Linux, Python 3.13, two BLAS
threads per part, engine `12c97b47`), joined with `merge` from two parts run
at the same time (cases 1–8 and 9–13). All 13 cases completed (finest meshes
0.19–2.10 million nodes). `judge-permittivity` recomputed the registered
factors (rising 1.15, otherwise 2.65).

| Group | Judged | Covered | Estimate / actual | At actual ≥ 0.01 % | With the single 2.65 |
|---|---:|---:|---:|---:|---:|
| rising (1.15) | 13 | 13 | 1.42–8.48 | 1.42–2.86 | 3.28–19.6 |
| otherwise (2.65) | 4 | 4 | 1.36–3.27 | 1.36–3.27 | same |

One permittivity quantity (coated microstrip on εr 10.2) was `below-noise`.
A4 (100 %) and B4 (largest 3.27 at the 0.01 % floor) hold, but **enough
fails**: only 4 judged quantities fell, against the registered minimum of 5
per group. Under the registered outcome the sign factors are **not adopted**
and the permittivity factor stays 2.65. The single 2.65 exceeded 4 at the
floor on three quantities here (coupled grounded coplanar εr 3.0 `eps_eff_odd`
6.59, layered conformal-coated grounded coplanar `eps_eff` 4.19, coupled
layered coated unbacked coplanar `eps_eff_even` 4.03).

The falling group was small because three plain sections rose this time
(zero-thickness microstrip εr 2.2, grounded coplanar εr 2.2, coupled grounded
coplanar εr 3.0), so the diagnosis "every plain section falls" did not hold
outside the three runs it came from; their actual / order-1 estimate was
0.14–0.81, inside the rising factor. The largest rising ratio, 8.48, is an
`eps_eff_even` with an actual error of 0.003 %, below the floor.

Report only, impedance under the landed 1.05: 18 judged, all covered,
estimate / actual 1.24–1.55.

## Study 5: the Study 4 rule on a larger set (registered before its validation run)

Study 4 met coverage (A4) and over-estimation (B4) but not "enough": only 4
quantities fell. This study judges the same rule again on a new, larger set
designed so that the falling group fills. Everything below was committed
before the validation run.

**Factors (fixed).** The registered rule over the four earlier runs (Studies
1–4) still gives rising 1.15 and otherwise 2.65 (Study 4's worst ratios,
0.81 rising and 1.94 falling, are inside the earlier ones);
`judge-permittivity-5` recomputes them from the four runs and stops if they
differ.

**Validation set.** `permittivity5_cases.json`: 17 sections absent from the
four earlier sets. Eleven sections without a coating, since the falling
group is the one that came short; Study 4 showed that zero-thickness
conductors on low εr can rise, so all eleven have 18 or 35 µm conductors and
εr 3.5–10.2 (microstrip εr 9.8 and 3.5, coupled microstrip εr 4.0 and 10.2,
grounded and coupled grounded coplanar, unbacked and coupled unbacked
coplanar, one-sided grounded coplanar, layered microstrip, coupled layered
unbacked coplanar). Four templates
no study used (conformal-coated grounded and unbacked coplanar, coupled and
layered conformal-coated unbacked coplanar) and two earlier templates at new
dimensions (coated grounded coplanar on εr 10.2, dual stripline). One
conformal section was set to zero thickness because at 18 µm it had 88
thousand level-0 nodes. Only level-0 node counts were looked at (0.35 million
in total), no quantity. 23 permittivity quantities if none is `below-noise`.

**Engine.** The pin of this branch, OpenPhysics `ee736650` (Studies 3 and 4
used `12c97b47`); the factor is judged with the engine the product ships.

**Criteria on the validation set** (form of Study 4, sizes raised for the
larger set):

- enough: at least 15 of the 17 cases complete, at least 20 permittivity
  quantities judged, and at least 5 in each sign group;
- A5 (coverage): every judged permittivity quantity covered by its group's
  factor (100 %);
- B5 (over-estimation): estimate / actual ≤ 4 where the actual error is at
  least 0.01 %.

**Outcome.** Pass: the product uses 1.15 for a permittivity quantity whose
refined value is above its base value and 2.65 otherwise, reporting the
factor per quantity; results do not change. Otherwise the permittivity factor
stays 2.65 and the cause is recorded; a study after this one would need a
different rule, not another sample of this one.

**Report only.** Impedance under 1.05 and permittivity under the single 2.65.

```sh
python tools/accuracy_order/run.py run tools/accuracy_order/permittivity5_cases.json PART.json --max-points 3000000 --only ID,...
python tools/accuracy_order/run.py merge tools/accuracy_order/permittivity5_cases.json RUN.json PART1.json PART2.json ...
python tools/accuracy_order/run.py judge-permittivity-5 RUN.json
```

### Result of Study 5 (2026-12-09)

Raw values: `permittivity5-run-2026-12-09.json` (Linux, Python 3.13, two
BLAS threads per part, engine `ee736650`), joined with `merge` from two parts
run at the same time (the eleven plain sections with the dual stripline, and
the six others). All 17 cases completed (finest meshes 0.22–2.22 million
nodes). `judge-permittivity-5` recomputed the registered factors (rising
1.15, otherwise 2.65).

| Group | Judged | At actual ≥ 0.01 % | Covered | Estimate / actual | At actual ≥ 0.01 % | With the single 2.65 |
|---|---:|---:|---:|---:|---:|---:|
| rising (1.15) | 5 | 2 | 5 | 1.70–1.97 | 1.70–1.73 | 3.92–4.54 |
| otherwise (2.65) | 18 | 18 | 18 | 1.89–3.17 | 1.89–3.17 | same |

No quantity was `below-noise`. Enough (17 of 17 cases, 23 judged, 5 and 18
per group), A5 (100 %) and B5 (largest 3.17 at the 0.01 % floor) hold, so
under the registered outcome the sign factors are **adopted**. The split
followed the diagnosis this time: every conformal-coated section rose and
every plain section fell, including the 18 µm coated grounded coplanar on
εr 10.2.

The rising group is the thin part of the evidence: it has exactly the
registered minimum of 5, and only 2 of them are above the 0.01 % floor
(actual errors 0.011 % and 0.015 %; the other three 0.008–0.009 %). Across Studies 4 and 5 the rising factor
covered all 18 rising quantities. The single 2.65 also met A5 and B5 on this
set (3.92–4.00 at the floor); what the sign rule changes here is that a
rising quantity's estimate is 1.7–2.0 times its error instead of about 4.

Report only, impedance under the landed 1.05: 23 judged, all covered,
estimate / actual 1.41–1.51.
