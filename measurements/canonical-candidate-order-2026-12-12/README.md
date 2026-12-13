# Canonical mesh candidate order: impact measurement (2026-12-12)

Preserved measurement branch, not for merge. The previous commit switches the 7 product
`meshine.generate` calls from `candidate_order='stable'` to `'canonical'`. The user decided on
2026-12-13 to stop at this measurement; the product keeps `'stable'`.

Environment: Linux x86_64, Python 3.13, NumPy 2.5.5, OpenPhysics `7175a878` (the pin),
`OPENBLAS_NUM_THREADS=1`; base commit `f5553b76`.

## Tests (`data/full-suite-shards.txt`, `data/rerun-17.txt`)

`PYTHONPATH=src python -m pytest -q tests/sipi` in 4 shards: 26565 tests, 26110 passed,
438 skipped, 13 failed, 4 errors. Nine failures were missing scikit-rf (7) and scikit-fem (2)
in the local environment. With scikit-rf 2.2.0 and scikit-fem 12.0.2 installed, the 17 tests
were rerun on the unchanged base (17 passed) and on this branch (4 failed, 4 errors, 9 passed).

Values behind the 8 canonical-only results (`scripts/canon_values.py`, `data/values-*.json`;
tolerances unchanged, base -> canonical):

| Test | Quantity | Base | Canonical | Gate |
|---|---|---:|---:|---|
| `test_boundary_conductor::test_asymmetric_metals_keep_psd_mutual_loss_and_mesh_outer_convergence` | R change, coarse vs fine | 0.03793 | 0.05202 | < 0.05 |
| `test_ground_faces::test_ground_face_resistance_mesh_and_outer_convergence` | R change, mesh | 0.04630 | 0.05226 | < 0.05 |
| `test_face_conductor` module fixture (4 tests, setup error) | coarse surface-current flux error | 0.04866 | 0.05017 | product refuses > 5 % |
| `test_impedance_design_refined_root::test_root_refusals_name_the_reason` | first refusal case | refused | solved (z0 49.98 ohm) | must refuse |
| `test_corner_mesh_control::test_corner_and_face_targets_are_independent` | asserts `'stable'` | - | - | contract |

## Mesh generation time (`scripts/gen_timing.py`, `data/gen-timing.json`)

Linux only. The first 3 calls per product call site, each timed 3 times per order,
alternating; ratio of medians, canonical / stable:
crosssection 1.40-1.83, conductor_mesh 1.38-1.47, plane_pair 1.21-2.64, via 2.87-3.15,
via_pair 3.26-3.88, aperture_section 4.83-4.91. `plane.py` was not reached by the timed tests.

## Accuracy estimate (`scripts/judge_product.py`, `data/*-run.json`, `data/*-judge-product.txt`)

`tools/accuracy_order` `impedance_cases.json` (13 cases) and `permittivity5_cases.json`
(17 cases) rerun on this branch and judged with the current product factors, not refitted
(impedance 1.05; permittivity rising 1.15, otherwise 2.65). Criteria A (every judged quantity
covered) and B (estimate / actual within 2.5 for impedance, 4 for permittivity, at actual
>= 0.01 %) hold for both sets. The judge files also show the committed stable runs, which used
other engine commits.
