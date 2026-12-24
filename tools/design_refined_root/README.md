# Refinement policy 'root' on the catalog width searches

[한국어](README.ko.md)

`study.py` runs the catalog width search of each listed template with the workbench
adapter's inputs: its starting values, search mesh and search tolerance, bounds
0.1–0.6 mm, 32 evaluations, and a target equal to the default-mesh impedance at the
starting width. Each search runs twice: once with the plain refined check
(refinement None), once with refinement policy `{'policy': 'root'}`. Where the mesh
allows, the corrected width is solved once more, one refinement further (edge size,
far size and grade of the search mesh divided by 4), as an independent check. The
acceptance criterion is fixed: refined error at most 0.1 Ω. This is a study script, not
a product test.

## Run

```sh
PYTHONPATH=src:<openphysics>/packages/galerkin/src:<openphysics>/packages/meshine/src:<openphysics>/packages/physmat/src:<openphysics>/packages/simcase/src \
  python tools/design_refined_root/study.py --adapter workbench/desktop/engine.py --jobs 4 --out study.json
```

Each case runs in its own process with one thread. `--case NAME` runs one template
and prints its record.

## Results

### 2026-11-29: `results/study.json`

Recorded with the web adapter of `aaa036f` and OpenPhysics `96aad05f`, one thread per
case (`c235e6e`):

- 26 searches whose refined check missed at 0.1 Ω: all 26 completed with `root`, each
  after one refined step, final refined error 0.000–0.015 Ω.
- 8 passing searches: unchanged, no root step.
- 5 point-limit templates: refused at the refinement stage.

### 2026-12-24: `results/study-2bdbeff.json`

The same 39 templates on main `2bdbeff` with the pinned OpenPhysics `38b01574`. The
environment was Python 3.13.18, numpy 2.5.5 and scipy 1.18.1 on a 4-core Intel Xeon at
2.80 GHz, with one thread per case and `--jobs 4`. The run took 42 min wall clock. The
inputs are today's adapter's, with no override.

Two adapter changes made after the first record change the inputs:

- `f13fa90` gives every template a search tolerance of half the tolerance (0.05 Ω).
  Before, 23 of the 39 had none. Their search stage is not a repeat of the record,
  so for them only the final criterion is compared.
- `0b669d5` gives the five point-limit templates a coarser automatic search mesh. The
  study does not record the mesh, so two of them look unchanged in their recorded inputs
  (target, search tolerance), but they were not.

Results:

| Group | Templates | Final criterion (≤ 0.1 Ω) | Root step | Final refined error |
|---|---|---|---|---|
| refine miss | 26 | 26 pass | 23 × 1, 3 × 0 | 0.0004–0.0456 Ω |
| passing | 8 | 8 pass | 1 × 1, 7 × 0 | 0.0038–0.0851 Ω |
| point limit | 5 | 5 pass (were refused) | 3 × 1, 2 × 0 | 0.0000–0.0536 Ω |

- Inputs unchanged (16 templates, 14 once the two point-limit templates are set
  aside): every value equals the record except the times. Widths, impedances,
  evaluations, root steps, search widths and the finer checks match. The times differ
  by −12 % to +21 % per search.
- Search tolerance None → 0.05 Ω (23 templates): all pass the final criterion. Three
  refine-miss searches (`coated_grounded_coplanar`, `coupled_layered_stripline`,
  `layered_microstrip`) now pass the refined check without a root step.
  `conformal_coated_grounded_coplanar` (passing) now needs one. Outside the point-limit
  group, evaluation counts change by 0 to +4.
- Point-limit templates: all five complete, because of the coarser search mesh. The
  first record's finding that they are refused no longer holds.
- The finer check was possible in 8 cases. After the search it gives 0.008–0.077 Ω,
  within 0.1 Ω.
- All 27 searches whose refined check missed completed with `root` after one refined
  step. The final refined error was 0.000–0.044 Ω and the width moved 1.0–4.4 µm. The 12
  searches whose check passed needed no root step.

Conclusion: the policy `root` still corrects every refined-check miss of these searches
within 0.1 Ω in one refined step. No search failed.
