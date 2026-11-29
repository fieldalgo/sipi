# Calculation cost in the web app

The web app tells you how long a calculation is expected to take in the browser before
and while it runs, and saves the heaviest ones for a computer on phones and other
constrained devices. The numbers come from the measured web cost table
([`docs/packages/sipi/web_cost.md`](../docs/packages/sipi/web_cost.md)); nothing is
measured on your device and the engine, its limits and its tolerances are unchanged.

## Tiers

Each calculation is looked up by its cross-section template and operation: **analyze**
(impedance), **lossy** (a model line with losses in module 2) or **search** (a width
search). The table gives the expected browser time (native time × 1.81, the median
Pyodide ratio) and an upper value (× 4.21, the largest ratio measured).

| Tier | Expected browser time | What the app does |
| --- | --- | --- |
| fast | under 2 s | runs at once |
| moderate | 2 s to under 15 s | runs and shows `expected about X s, up to Y s` in the status line |
| heavy | 15 s or more | shows the expected time; on a phone, a small touch screen or a browser reporting at most 4 GB of memory the calculation is not started and **Save for a computer** writes the input (`sipi-design.json`, `sipi-width-search.json`, `sipi-study.json`, …) to run with the desktop application or `sipi run` |

Width searches, parameter studies, yield and heavy eye or TDR inputs stay heavy as
before. The table adds heavy template calculations, for example an asymmetric coupled
coated grounded coplanar line (about 22 s expected, up to 52 s).

## Estimates

A table row is used as measured when the template's starting mesh is unchanged. Two cases
are shown as an **estimate**:

* **Edited mesh.** With a different `edge_size`, the point count is taken as
  N = N_table × (default edge / new edge) and the mesh-point model of the same
  measurement gives browser time ≈ 1.81 × (1.64 s analyze, 3.86 s lossy line) × N / 10⁴,
  plus a fixed cost of about 1 s when the result is under 1 s, and WebAssembly heap ≈
  145 MiB + (5.3 analyze, 9.3 lossy line) MiB × N / 10³. A width search is counted as
  15 solves (8–12 evaluations plus a refinement of about five solves). The status line
  then reads `(estimate from the mesh size)`.
* **Lossy line at another frequency count.** The lossy rows were measured at 11
  frequencies; another count is scaled linearly. This is an assumption, not a
  measurement.

Templates that are not in the table have no estimate and keep the previous behaviour.
Rows the measurement could not complete still give their partial time.

## Width-search failures

A width search finds the width on its search mesh and then checks it on a separately
refined mesh; it fails when the refined impedance misses the target by more than the
tolerance. The engine message is shown as written, and under it the app reads the
engine's own search history and states, in the interface language:

> Refinement shift 0.210 Ω at 0.2670 mm (refined minus search mesh); search residual
> 0.030 Ω. This template searches to the full tolerance, so no tolerance guarantees the
> refined check; for reference, residual + shift ≈ 0.24 Ω would have accepted this
> width. The shift can differ at another width. The tolerance setting is not changed
> here.

The search stops within its search tolerance on the search mesh and the refined check
needs the tolerance, so the check is certain to pass when |shift| ≤ tolerance − search
tolerance. The tolerance line therefore depends on the template:

| Search tolerance | Templates | Line shown |
| --- | --- | --- |
| tolerance / 2 | every unequal pair and the coplanar striplines | a tolerance ≥ 2 × \|shift\| guarantees the check at this shift |
| an explicit value below the tolerance (saved inputs) | any | a tolerance ≥ search tolerance + \|shift\| guarantees it |
| the tolerance | all other templates | no tolerance guarantees it; residual + \|shift\| is a reference value only |

The shift is the one measured at the width the search found; at another width it can
differ. A separate pre-check before the search was measured and not adopted: it made
successful searches 43–53 % slower.

No calculation is added and the saved receipt is unchanged. The default tolerance
(0.1 Ω), the search tolerance and the search mesh policy are not changed.

## Wide lines

On templates over a ground plane, a trace wider than about 10 times the substrate
height (about 5 times for a differential pair, by its total width; 8 for two
grounds, not applicable without ground) is outside the fast loss path: the engine
refuses it with `box_size: width/height must lie in [0.25, 4]` and its failure
names `current_method "volume-p1"`. The loss calculations of module 1 and module 2
show that message as written with a guidance line; the app does not choose the
volume method for you (it has no control for it yet).

## Starting values

The catalog has per-template starting values where the general ones do not suit a
template. `cutout_reference_microstrip` starts at a 0.6 mm cutout, a 1 mm plane and a
0.018 mm plane thickness once that template is in the engine's catalog. Its lossy line is
not blocked by the app; the engine's own message is shown.

## Files and checks

* `packaging/cost_table.py` writes `ui/cost-table.js` from
  `tools/web_cost/results/cost-table.json` (one row per template and operation with its
  default `edge_size`; 17.8 kB, 3.2 kB compressed). `--check` fails when the module is
  out of date.
* `ui/cost.js` holds the lookup and the mesh-point model; `ui/search-advice.js` the
  refined-check advice.
* Tests: `node --test tests/cost.test.mjs`, `pytest tests/test_cost_table.py` and the
  browser check `node workbench/tests/cost-browser.mjs STAGED_DIR` (guided and catalog
  search advice in English and Korean, the expected time while calculating, a heavy
  catalog template saved for a computer on a 390 px phone).
