# Web calculation cost table

[한국어](../../locales/ko/pages/packages/sipi/web_cost.md)

The web app wants to show an expected time before a calculation starts. This
page records what the three web calculations cost for every registered
template, measured on one Linux core and, for representative cases, in
Pyodide, and proposes cost tiers. It is a measurement, not a guarantee: other
inputs, machines and browsers differ.

Raw records, the table and the tools are in `tools/web_cost/`
(`results/cost-table.json` is the table below in machine-readable form).

## What was measured

Every case runs in a fresh process pinned to one CPU with one BLAS thread,
through the workbench adapter of the web branch (`workbench/desktop/engine.py`
at `aaa036f`), with the catalog view's starting values (ported from
`workbench/ui/catalog.js`: automatic boxes, `thickness` at the factory default,
widths 0.3 mm, heights 0.2 mm, εr 4):

- **Analyze**: `catalog-analyze`, `sipi.template-section/2`, default mesh.
- **Lossy line**: `saved-analyze` of a `sipi.transmission-line/8` document of
  the same section: 11 log-spaced frequencies from 0.1 to 10 GHz, smooth copper
  (58 MS/m, 35 µm ground), 0.1 m, default panel currents. A conductor thickness
  that starts at 0 is 35 µm here, because surface loss needs finite conductors.
- **Width search**: `design` for the 71 templates the catalog offers it for (the
  48 with a workbench form and 23 validated catalog templates), as the catalog view
  sends it with the web defaults: bounds 0.1–0.6 mm, tolerance 0.5 Ω, and the
  adapter's search tolerance (half the tolerance), search mesh and point-limit retry;
  target = the starting values' own impedance, so every search is bracketed.

Recorded: wall and CPU seconds, the largest mesh in points and the number of
meshes, peak resident memory. 72 templates are on main (`77ea601`); the four
templates of the open batch branch (`1d0b647`) were measured from that branch.
Engine: openphysics `96aad05f`. Machine: Intel Xeon @ 2.10 GHz, Python 3.13,
NumPy 2.5.3, SciPy 1.18.1.

The width-search rows were measured again on 2026-12-01 with the web defaults,
through the adapter on main (`df8a3d1`), engine openphysics `0514fce8`, on an
Intel Xeon @ 2.30 GHz (Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1), three cases at a
time, in two halves of the sorted template list
(`results/native-search-web-defaults-part-a.json` and `-part-b.json`). The analyze
and lossy-line rows were not measured again, so the search rows and the other rows
come from two machines, and the Pyodide ratio is still the one measured against the
earlier search runs below.

## Pyodide compared with native

Pyodide 0.29.5 (the web app's version) under node 22, NumPy 2.2.5, SciPy
1.14.1, array-api-compat 1.16.0, same sources and case code, a fresh instance
per case. Every case gave the same mesh point count as native.

| Template | Operation | Native s | Pyodide s | Ratio | WebAssembly heap MiB |
|---|---|---:|---:|---:|---:|
| `stripline` | analyze | 0.33 | 1.39 | 4.21 | 149 |
| `microstrip` | analyze | 0.47 | 0.92 | 1.97 | 152 |
| `coupled_microstrip` | analyze | 0.78 | 1.81 | 2.31 | 179 |
| `asymmetric_coupled_stripline` | analyze | 1.06 | 1.92 | 1.81 | 179 |
| `coupled_grounded_coplanar` | analyze | 2.72 | 4.36 | 1.60 | 258 |
| `layered_conformal_coated_grounded_coplanar` | analyze | 32.79 | 43.37 | 1.32 | 762 |
| `stripline` | lossy | 1.05 | 2.06 | 1.96 | 179 |
| `coupled_microstrip` | lossy | 3.32 | 6.41 | 1.93 | 258 |
| `layered_conformal_coated_grounded_coplanar` | lossy | 51.28 | 71.44 | 1.39 | 1441 |
| `stripline` | search | 26.18 | 36.54 | 1.40 | 560 |
| `microstrip` | search | 51.09 | 75.90 | 1.49 | 766 |

The two search cases are runs of the earlier search rule (0.1 Ω); the search rows of
the table were measured again afterwards and keep this ratio.

The ratio is 1.3–1.5 for calculations over 10 s and up to 4.2 for sub-second
ones (Pyodide adds about a second); the median is 1.81. The WebAssembly heap
only grows: the heaviest lossy line reached 1.4 GiB, which a phone or a
browser reporting 4 GB of memory may not provide.

## Summary (native, one core)

| Operation | Cases | Seconds (min / median / max) | Largest mesh, points (median / max) | Peak memory MiB (median / max) |
|---|---:|---|---|---|
| Analyze | 75 of 76 | 0.33 / 2.97 / 40.8 | 18,379 / 133,945 | 152 / 402 |
| Lossy line (11 f) | 75 of 76 | 0.95 / 9.31 / 80.3 | 22,614 / 162,052 | 214 / 628 |
| Width search (71 offered) | 70 of 71 succeed at 0.5 Ω | 9.5 / 47 / 155 (successful) | 134,080 / 280,894 | 410 / 849 |

These figures are from the first measurement. Since 2026-12-19 the cutout
template's analysis completes as well, with its own starting values (4.1 s,
30,098 points; see the cutout note below).

Time grows roughly with mesh points: about 1.6 s per 10,000 points for
analyze and 3.9 s for the lossy line (native medians). The slowest templates
are the conformal coated and layered conformal coated coplanar families.

## Proposed cost tiers

Estimated browser seconds = native seconds × 1.8 (the median ratio; the table
JSON also keeps × 4.2 as an upper estimate).

| Tier | Estimated browser time | Proposal |
|---|---|---|
| fast | < 2 s | run at once on any device |
| moderate | 2–15 s | run on any device; show the estimate |
| heavy | ≥ 15 s | show the estimate; on a constrained device, hand off to a computer as width searches are today |

Counts with the starting values: analyze 14 fast, 37 moderate, 25 heavy;
lossy line 3 fast, 26 moderate, 46 heavy, 1 error; every width search heavy (17–281 s
estimated, up to 653 s at × 4.21). Today `costClass` treats `catalog-analyze` as light and only some
saved schemas as heavy. By this table, a quarter of the default analyses and
most lossy lines are heavy, and the largest lossy line also needs about 1.4 GiB
of WebAssembly memory. A per-template lookup in `cost-table.json` (keyed by
template and operation) is the simplest use; for edited inputs, the mesh size
is a better predictor than the template.

## Findings

- **Width searches with the default 0.1 Ω tolerance fail for 31 of 48
  templates** with these starting values. 26 stop with "refined mesh misses
  target": the search meets the target, but the separately refined mesh moves
  the impedance by more than 0.1 Ω (one history: 101.708 → 101.915 Ω). 5 reach
  the 300,000-point limit (`grounded_coplanar`, `layered_grounded_coplanar`,
  `coupled_layered_grounded_coplanar` and the two asymmetric coated coplanar
  pairs). With 0.5 Ω, 25 of the 26 succeed; `coupled_conformal_coated_grounded_coplanar`
  still misses, and the point-limit cases stay over the limit. v1 boxes (7 of 8
  tried still fail) and 35 µm conductors (4 of 4 tried still fail) do not
  explain it. A failed search costs about as much as a successful one.
  The workbench defaults were changed after this measurement (0.5 Ω, a search
  that stops at half the tolerance, a coarser search mesh for six templates, a
  point-limit retry for one template, the retry template); `workbench/COST.md`
  gives the reasons. These failures are the earlier rule's; the table below holds
  the search rows measured again with the new defaults.
- **With the web defaults 70 of 71 width searches succeed** (8–10 evaluations,
  9.5–155 s native). The five former point-limit templates now complete in
  45–127 s on their coarser search mesh (largest mesh 213,988–280,894 points).
  The retry template completed without a retry (a check run of that case recorded
  `mesh_retry` null, 10 evaluations, 272,683 points). The one
  failure was `coupled_layered_conformal_coated_unbacked_coplanar` (a validated
  catalog template measured here for the first time): "refined mesh misses target"
  after 58 s. Its search stopped +0.220 Ω above the target on the search mesh and the
  refinement shift (+0.32 Ω) exceeded the remaining 0.25 Ω, a correct rejection of
  that width. Since the refined-mesh
  correction ([workbench/COST.md](../../../workbench/COST.md#width-search-defaults)) it
  completes: measured again on 2026-12-04 (Xeon 2.10 GHz, one thread,
  `results/native-search-refined-root.json`) in 91 s, 11 evaluations, 143,268 points,
  one refined step from +0.539 Ω to +0.005 Ω, so all 71 searches now complete. No search
  row's upper browser time reaches the fifteen-minute limit (largest 653 s, the retry
  template).
- **`cutout_reference_microstrip`** first failed with the general starting
  values (batch branch, `native-batch-1d0b647.json`, kept as measured):
  `cutout_width` 0.1 mm and `plane_width` 0.1 mm give a zero-length mesh edge,
  and its lossy line stopped with "ground Fourier/quadrature refinement did not
  converge". The catalog now gives the template its own values (0.6 mm cutout,
  1 mm plane, 0.018 mm plane thickness). Its three rows were measured again with
  them on 2026-12-19 (`native-cutout-catalog-2871637.json`, main `2871637`):

  | Row | First (general values) | 2026-12-19 (its own values) |
  |---|---|---|
  | analyze | error, no mesh; table: fast, 0 s | complete: 4.1 s, 30,098 points; moderate, 7.4 s (upper 17.2 s) in the browser |
  | lossy line | error after 1.8 s; table: moderate, 3.3 s | refused before any field solve: "surface loss requires finite conductors and skin depth <= minimum conductor dimension / 5" (the 18 µm plane at 0.1 GHz); no estimate |
  | width search | not run (no starting impedance) | not offered for this template |
- These are observations with one set of inputs. The tools rerun them:
  `tools/web_cost/measure.py --help`.

## Reproduce

```sh
# engine sources as in dependencies.json; the web adapter from the web branch
git show aaa036f:workbench/desktop/engine.py > engine_web.py
PYTHONPATH=src:<openphysics>/packages/galerkin/src:<openphysics>/packages/meshine/src \
  python tools/web_cost/measure.py --adapter engine_web.py --jobs 3 --out native.json
npm install pyodide@0.29.5      # in a scratch directory
node tools/web_cost/pyodide_measure.mjs --pyodide node_modules/pyodide --sipi src \
  --galerkin <...>/galerkin/src --meshine <...>/meshine/src --adapter engine_web.py \
  --out pyodide.json stripline:analyze stripline:lossy stripline:search
python tools/web_cost/summarize.py --native native.json --pyodide pyodide.json \
  --out cost-table.json --markdown table.md
# the committed table: the search rows measured with --operations search
# --tolerance 0.5 and the main adapter replace those of the first runs
python tools/web_cost/summarize.py --native results/native-main.json \
  results/native-batch-1d0b647.json --pyodide results/pyodide.json \
  --replace-search results/native-search-web-defaults-part-a.json \
  results/native-search-web-defaults-part-b.json \
  results/native-search-refined-root.json \
  --replace results/native-cutout-catalog-2871637.json --out results/cost-table.json
# a later --replace-search file replaces an earlier one's record of the same template;
# --replace swaps any template and operation (the cutout rows measured again, 2026-12-19)
python workbench/packaging/cost_table.py       # then ui/cost-table.js from the table
```

The browser time of the slow width search (`coupled_coated_unbacked_coplanar` at 100, 101
and 140 Ω, through the staged app and its Worker) is timed by
`tools/web_cost/browser_search_timing.mjs`, locally or on macOS, Windows and Linux runners
with the manual workflow **Browser search timing**; `--template` times another template's
search (`coupled_layered_grounded_coplanar` at 93 Ω with a retry: 194 s locally, 196–251 s on
the three runners, and every search of both templates there within the fifteen-minute limit); see
[workbench/COST.md](../../../workbench/COST.md#timing-the-search-on-other-systems).

## Per template

Native one-core seconds · largest mesh (thousand points) · tier from the
estimated browser time. Searches (web defaults, 0.5 Ω) show evaluations; a failed
search shows why (refine miss: the refined mesh misses the target; point limit:
the mesh point limit). "–": not offered.

| Template | Analyze | Lossy line (11 f) | Width search |
|---|---|---|---|
| `asymmetric_coupled_coated_grounded_coplanar` | 12.4 s · 55k · heavy | 22.7 s · 61k · heavy | 127 s · 8 ev · heavy |
| `asymmetric_coupled_coated_microstrip` | 2.8 s · 16k · moderate | 8.8 s · 24k · heavy | 54 s · 8 ev · heavy |
| `asymmetric_coupled_coated_unbacked_coplanar` | 12.9 s · 55k · heavy | 24.5 s · 61k · heavy | 119 s · 8 ev · heavy |
| `asymmetric_coupled_conformal_coated_grounded_coplanar` | 27.7 s · 127k · heavy | 63.3 s · 155k · heavy | 49 s · 9 ev · heavy |
| `asymmetric_coupled_conformal_coated_microstrip` | 6.7 s · 37k · moderate | 18.0 s · 49k · heavy | 41 s · 10 ev · heavy |
| `asymmetric_coupled_conformal_coated_unbacked_coplanar` | 22.9 s · 127k · heavy | 59.1 s · 154k · heavy | 53 s · 9 ev · heavy |
| `asymmetric_coupled_coplanar_stripline` | 2.6 s · 16k · moderate | 8.5 s · 19k · heavy | 40 s · 8 ev · heavy |
| `asymmetric_coupled_grounded_coplanar` | 2.3 s · 17k · moderate | 9.0 s · 20k · heavy | 44 s · 8 ev · heavy |
| `asymmetric_coupled_layered_coated_grounded_coplanar` | 10.2 s · 58k · heavy | 37.0 s · 74k · heavy | 88 s · 8 ev · heavy |
| `asymmetric_coupled_layered_coated_microstrip` | 3.5 s · 19k · moderate | 11.7 s · 29k · heavy | 45 s · 8 ev · heavy |
| `asymmetric_coupled_layered_coated_unbacked_coplanar` | 12.4 s · 57k · heavy | 31.3 s · 67k · heavy | 98 s · 8 ev · heavy |
| `asymmetric_coupled_layered_conformal_coated_grounded_coplanar` | 38.1 s · 131k · heavy | 70.4 s · 159k · heavy | 64 s · 9 ev · heavy |
| `asymmetric_coupled_layered_conformal_coated_microstrip` | 9.2 s · 42k · heavy | 23.0 s · 54k · heavy | 53 s · 9 ev · heavy |
| `asymmetric_coupled_layered_conformal_coated_unbacked_coplanar` | 27.7 s · 130k · heavy | 63.6 s · 157k · heavy | 64 s · 9 ev · heavy |
| `asymmetric_coupled_layered_coplanar_stripline` | 1.8 s · 15k · moderate | 6.7 s · 17k · moderate | 32 s · 8 ev · heavy |
| `asymmetric_coupled_layered_grounded_coplanar` | 3.1 s · 19k · moderate | 12.3 s · 26k · heavy | 45 s · 8 ev · heavy |
| `asymmetric_coupled_layered_microstrip` | 1.2 s · 8k · moderate | 5.9 s · 14k · moderate | 21 s · 8 ev · heavy |
| `asymmetric_coupled_layered_stripline` | 0.7 s · 5k · fast | 2.6 s · 6k · moderate | 9 s · 8 ev · heavy |
| `asymmetric_coupled_layered_unbacked_coplanar` | 3.0 s · 19k · moderate | 9.7 s · 22k · heavy | 75 s · 8 ev · heavy |
| `asymmetric_coupled_microstrip` | 0.8 s · 6k · fast | 3.3 s · 8k · moderate | 17 s · 8 ev · heavy |
| `asymmetric_coupled_stripline` | 1.1 s · 6k · fast | 1.9 s · 8k · moderate | 18 s · 8 ev · heavy |
| `asymmetric_coupled_unbacked_coplanar` | 3.2 s · 18k · moderate | 8.4 s · 21k · heavy | 67 s · 8 ev · heavy |
| `asymmetric_layered_broadside_stripline` | 1.3 s · 8k · moderate | 1.9 s · 8k · moderate | 66 s · 8 ev · heavy |
| `broadside_stripline` | 1.2 s · 8k · moderate | 2.3 s · 8k · moderate | 56 s · 10 ev · heavy |
| `coated_grounded_coplanar` | 9.6 s · 48k · heavy | 15.5 s · 54k · heavy | 116 s · 10 ev · heavy |
| `coated_microstrip` | 1.4 s · 10k · moderate | 5.0 s · 16k · moderate | 35 s · 8 ev · heavy |
| `coated_unbacked_coplanar` | 8.6 s · 49k · heavy | 16.1 s · 54k · heavy | 118 s · 8 ev · heavy |
| `conformal_coated_grounded_coplanar` | 23.0 s · 114k · heavy | 42.5 s · 135k · heavy | 27 s · 10 ev · heavy |
| `conformal_coated_microstrip` | 4.1 s · 24k · moderate | 8.8 s · 30k · heavy | 22 s · 10 ev · heavy |
| `conformal_coated_unbacked_coplanar` | 21.2 s · 114k · heavy | 41.0 s · 135k · heavy | 28 s · 9 ev · heavy |
| `coplanar_stripline` | 2.1 s · 14k · moderate | 5.6 s · 17k · moderate | 32 s · 8 ev · heavy |
| `coupled_coated_grounded_coplanar` | 14.0 s · 55k · heavy | 26.0 s · 62k · heavy | 130 s · 10 ev · heavy |
| `coupled_coated_microstrip` | 2.7 s · 17k · moderate | 9.3 s · 24k · heavy | 50 s · 10 ev · heavy |
| `coupled_coated_unbacked_coplanar` | 14.0 s · 56k · heavy | 25.6 s · 62k · heavy | 155 s · 10 ev · heavy |
| `coupled_conformal_coated_grounded_coplanar` | 29.2 s · 130k · heavy | 63.0 s · 157k · heavy | 39 s · 10 ev · heavy |
| `coupled_conformal_coated_microstrip` | 7.0 s · 39k · moderate | 16.9 s · 52k · heavy | 26 s · 10 ev · heavy |
| `coupled_conformal_coated_unbacked_coplanar` | 24.2 s · 130k · heavy | 67.2 s · 157k · heavy | 39 s · 9 ev · heavy |
| `coupled_coplanar_stripline` | 2.5 s · 16k · moderate | 8.9 s · 19k · heavy | 40 s · 10 ev · heavy |
| `coupled_dual_stripline` | 1.7 s · 9k · moderate | 3.2 s · 11k · moderate | – |
| `coupled_grounded_coplanar` | 2.7 s · 17k · moderate | 9.8 s · 20k · heavy | 38 s · 10 ev · heavy |
| `coupled_layered_coated_grounded_coplanar` | 10.7 s · 59k · heavy | 36.1 s · 75k · heavy | 104 s · 10 ev · heavy |
| `coupled_layered_coated_microstrip` | 3.5 s · 20k · moderate | 13.8 s · 30k · heavy | 38 s · 10 ev · heavy |
| `coupled_layered_coated_unbacked_coplanar` | 11.9 s · 58k · heavy | 29.5 s · 69k · heavy | 125 s · 10 ev · heavy |
| `coupled_layered_conformal_coated_grounded_coplanar` | 40.8 s · 134k · heavy | 80.3 s · 162k · heavy | 61 s · 10 ev · heavy |
| `coupled_layered_conformal_coated_microstrip` | 10.6 s · 44k · heavy | 23.7 s · 57k · heavy | 42 s · 10 ev · heavy |
| `coupled_layered_conformal_coated_unbacked_coplanar` | 29.4 s · 132k · heavy | 64.4 s · 160k · heavy | 91 s · 11 ev · heavy |
| `coupled_layered_coplanar_stripline` | 1.9 s · 15k · moderate | 7.1 s · 17k · moderate | 34 s · 10 ev · heavy |
| `coupled_layered_grounded_coplanar` | 3.1 s · 19k · moderate | 13.7 s · 26k · heavy | 124 s · 8 ev · heavy |
| `coupled_layered_microstrip` | 1.3 s · 8k · moderate | 6.6 s · 14k · moderate | 55 s · 8 ev · heavy |
| `coupled_layered_stripline` | 1.0 s · 5k · fast | 2.7 s · 6k · moderate | 51 s · 8 ev · heavy |
| `coupled_layered_unbacked_coplanar` | 3.0 s · 20k · moderate | 9.1 s · 23k · heavy | 47 s · 10 ev · heavy |
| `coupled_microstrip` | 0.8 s · 7k · fast | 3.3 s · 8k · moderate | 69 s · 8 ev · heavy |
| `coupled_stripline` | 0.8 s · 6k · fast | 2.1 s · 8k · moderate | 45 s · 8 ev · heavy |
| `coupled_unbacked_coplanar` | 3.1 s · 19k · moderate | 10.2 s · 21k · heavy | 66 s · 10 ev · heavy |
| `cutout_reference_microstrip` | 4.1 s · 30k · moderate | error | – |
| `dual_stripline` | 0.6 s · 5k · fast | 1.4 s · 6k · moderate | – |
| `grounded_coplanar` | 2.0 s · 15k · moderate | 5.6 s · 17k · moderate | 62 s · 8 ev · heavy |
| `layered_broadside_stripline` | 1.3 s · 8k · moderate | 2.4 s · 8k · moderate | 76 s · 10 ev · heavy |
| `layered_coated_grounded_coplanar` | 8.4 s · 51k · heavy | 25.1 s · 66k · heavy | 79 s · 10 ev · heavy |
| `layered_coated_microstrip` | 1.8 s · 12k · moderate | 10.1 s · 22k · heavy | 52 s · 8 ev · heavy |
| `layered_coated_unbacked_coplanar` | 8.2 s · 51k · moderate | 18.8 s · 60k · heavy | 80 s · 8 ev · heavy |
| `layered_conformal_coated_grounded_coplanar` | 32.8 s · 118k · heavy | 51.3 s · 140k · heavy | 47 s · 9 ev · heavy |
| `layered_conformal_coated_microstrip` | 7.0 s · 28k · moderate | 10.5 s · 35k · heavy | 31 s · 10 ev · heavy |
| `layered_conformal_coated_unbacked_coplanar` | 26.5 s · 116k · heavy | 43.1 s · 139k · heavy | 48 s · 9 ev · heavy |
| `layered_coplanar_stripline` | 2.0 s · 13k · moderate | 4.7 s · 15k · moderate | 25 s · 8 ev · heavy |
| `layered_grounded_coplanar` | 2.6 s · 16k · moderate | 8.7 s · 23k · heavy | 84 s · 8 ev · heavy |
| `layered_microstrip` | 0.7 s · 5k · fast | 4.3 s · 11k · moderate | 31 s · 8 ev · heavy |
| `layered_stripline` | 0.3 s · 3k · fast | 1.0 s · 4k · fast | 22 s · 8 ev · heavy |
| `layered_unbacked_coplanar` | 1.9 s · 17k · moderate | 6.3 s · 21k · moderate | 35 s · 8 ev · heavy |
| `microstrip` | 0.5 s · 4k · fast | 1.6 s · 6k · moderate | 29 s · 8 ev · heavy |
| `offset_stripline` | 0.4 s · 3k · fast | 0.9 s · 4k · fast | 14 s · 8 ev · heavy |
| `one_sided_grounded_coplanar` | 1.1 s · 9k · fast | 3.5 s · 11k · moderate | – |
| `split_gap_broadside_stripline` | 1.7 s · 11k · moderate | 2.4 s · 11k · moderate | – |
| `stripline` | 0.3 s · 3k · fast | 1.1 s · 4k · fast | 16 s · 8 ev · heavy |
| `tapered_layered_broadside_stripline` | 0.8 s · 7k · fast | 1.8 s · 7k · moderate | 58 s · 8 ev · heavy |
| `unbacked_coplanar` | 2.4 s · 16k · moderate | 6.1 s · 18k · moderate | 38 s · 8 ev · heavy |
