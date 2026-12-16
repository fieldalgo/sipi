# Find a value and tolerance studies for catalog templates

[한국어](CATALOG_TOOLS.ko.md)

The drawing and form use the same dimension symbols. Focus an input to see its measurement endpoints or material layer and its current value. Click a visible dimension on the schematic to focus its field. For a coplanar pair, S spans the signal edges and G spans the signal-to-ground clearance.

Choose a structure family, signal arrangement and drawing in the library. The library stays open while you compare structures. Click its heading to collapse it. The central schematic labels trace width **W** and the in-plane pair gap **S**. Enter dimensions in the inspector and select **Calculate impedance** to see the results under the drawing. **Optional dimensions** contains the automatic values. The **Project** menu holds project and design management.

During an interactive impedance calculation, width search or tolerance study, the progress panel shows the current mesh point count, the refinement round and the field solve. A width search identifies the search and verification stages. In the desktop application, above 300,000 points a warning appears and the current mesh continues, including the separate finer verification. You can cancel the job without applying a candidate width. Available memory, the job time limit and mesher convergence still bound a run. In the browser, interactive calculations keep the 300,000-point limit: a mesh that would pass it stops the job, and the two templates with a coarser fallback search run their search once more on that mesh (user decision, 2026-12-15). The library default for noninteractive meshing remains 300,000 points.

The catalog view offers **Find a value** and **Tolerance study** for the 48 templates
with a guided form. This page records how the 24 registered templates without a form
were checked for the same tools, and which ones pass. Passing templates are listed in
`CATALOG_TOOLS` in `desktop/engine.py`; the rest offer only **Calculate**. The current
list comes from the revalidation at the 0.5 Ω web default (21 of 24) and its rerun with the
coarser search mesh for seven form templates (23 of 24); the earlier 0.1 Ω run is kept below
as the earlier criteria. Since then `coupled_coated_unbacked_coplanar` uses the coarser mesh
only as a point-limit fallback ([below](#point-limit-fallback-for-coupled_coated_unbacked_coplanar)).

## Revalidation at the 0.5 Ω web default: criteria (committed before the runs)

The user set the web width-search defaults to a 0.5 Ω tolerance, a search that stops at
half the tolerance for every template, and a coarser automatic search mesh (edge and far
size ×2) for five form templates over the point limit ([defaults](COST.md#width-search-defaults)).
All 24 catalog templates are measured again under those defaults. The criteria are those of
the earlier run below with one change, the tolerance, which follows the user's decision;
nothing else differs, and these criteria are not edited after this commit.

- Path: the real adapter as the catalog calls it: parameters resolved by `catalog-document`
  (version 2, boxes written explicitly), no explicit mesh, the automatic search policy of
  the nearest form template (the name without `layered_`; the three broadside variants use
  `layered_broadside_stripline`). The request names `tolerance` 0.5 Ω and no search
  tolerance, as the catalog view sends it, so the search stops at 0.25 Ω.
- Find a value, inputs A and B (the same inputs as before): 32 evaluations. A pass needs
  both the initial and the separately refined residual within 0.5 Ω, no 300,000-point
  error, at most 300 s native wall time, and a search history monotone in the searched
  width. Targets are chosen as before (50 Ω single or 100 Ω pair when 0.08–0.8 mm brackets
  it, otherwise the rounded impedance at 0.3 mm).
- Range handling (input A): a target outside the bounds must fail with the search history.
- Studies (input A): corners on the search variable and one stack input, ±10 %; 8
  independent uniform samples (seed 1) on two other study inputs, ±10 %. Every row must
  complete, each study within 300 s.
- A template passes only if every item passes. For templates with two width variables
  the second one is checked with the same rules; only passing variables are offered.
- Templates whose form analogue now has the coarser search mesh
  (`asymmetric_coupled_layered_coated_grounded_coplanar`,
  `asymmetric_coupled_layered_coated_unbacked_coplanar`) are marked in the results.
- Baselines, reported and not gated: the form templates `layered_microstrip`,
  `coated_microstrip` and `grounded_coplanar` through the same catalog path.
- Reported, not gated: refined minus initial impedance (Δ), initial/refined mesh points.
  Native Linux, one thread per run, four runs in parallel; browser times are not measured.
- A template that passed the earlier run and fails now is reported as a regression before
  any change to the list.

## Revalidation results (0.5 Ω)

Times are native wall times; points are initial/refined mesh points at the found value;
studies are corners / uniform times. "Earlier" is the result of the 0.1 Ω run below.
¹ The form analogue now has the coarser search mesh (edge and far size ×2).

| Template | Search policy of | Variable | Input A | Input B | Second variable | Studies | Earlier | Result |
|---|---|---|---|---|---|---|---|---|
| `asymmetric_coupled_layered_coated_grounded_coplanar` ¹ | `asymmetric_coupled_coated_grounded_coplanar` | left_width | pass 159 s, 52k/192k, Δ +0.092 Ω | pass 218 s, 71k/250k, Δ +0.099 Ω | right_width: A pass 168 s, 52k/192k, Δ +0.094 Ω; B pass 195 s, 74k/259k, Δ +0.100 Ω | 46 / 107 s | fail | **validated** |
| `asymmetric_coupled_layered_coated_microstrip` | `asymmetric_coupled_coated_microstrip` | left_width | pass 95 s, 31k/117k, Δ +0.089 Ω | pass 141 s, 55k/194k, Δ +0.095 Ω | right_width: A pass 123 s, 31k/118k, Δ +0.091 Ω; B pass 96 s, 67k/237k, Δ +0.098 Ω | 14 / 38 s | pass | **validated** |
| `asymmetric_coupled_layered_coated_unbacked_coplanar` ¹ | `asymmetric_coupled_coated_unbacked_coplanar` | left_width | pass 155 s, 61k/232k, Δ +0.099 Ω | pass 198 s, 75k/280k, Δ +0.104 Ω | right_width: A pass 176 s, 54k/206k, Δ +0.114 Ω; B pass 189 s, 66k/245k, Δ +0.121 Ω | 46 / 114 s | fail | **validated** |
| `asymmetric_coupled_layered_conformal_coated_grounded_coplanar` | `asymmetric_coupled_conformal_coated_grounded_coplanar` | left_width | pass 120 s, 42k/164k, Δ +0.104 Ω | pass 179 s, 59k/213k, Δ +0.107 Ω | right_width: A pass 102 s, 42k/164k, Δ +0.107 Ω; B pass 181 s, 62k/223k, Δ +0.106 Ω | 126 / 249 s | fail | **validated** |
| `asymmetric_coupled_layered_conformal_coated_microstrip` | `asymmetric_coupled_conformal_coated_microstrip` | left_width | pass 80 s, 31k/114k, Δ +0.089 Ω | pass 141 s, 49k/174k, Δ +0.094 Ω | right_width: A pass 51 s, 31k/114k, Δ +0.090 Ω; B pass 112 s, 39k/138k, Δ +0.122 Ω | 33 / 68 s | pass | **validated** |
| `asymmetric_coupled_layered_conformal_coated_unbacked_coplanar` | `asymmetric_coupled_conformal_coated_unbacked_coplanar` | left_width | pass 108 s, 50k/195k, Δ +0.131 Ω | pass 149 s, 61k/233k, Δ +0.132 Ω | right_width: A pass 110 s, 49k/194k, Δ +0.136 Ω; B pass 153 s, 61k/230k, Δ +0.140 Ω | 136 / 290 s | fail | **validated** |
| `asymmetric_coupled_layered_unbacked_coplanar` | `asymmetric_coupled_unbacked_coplanar` | left_width | pass 210 s, 74k/288k, Δ +0.133 Ω | pass 256 s, 78k/296k, Δ +0.140 Ω | right_width: A pass 264 s, 74k/286k, Δ +0.138 Ω; B pass 244 s, 77k/291k, Δ +0.153 Ω | 28 / 62 s | fail | **validated** |
| `asymmetric_layered_broadside_stripline` | `layered_broadside_stripline` | lower_width | pass 112 s, 42k/165k, Δ +0.010 Ω | pass 120 s, 48k/190k, Δ +0.011 Ω | upper_width: A pass 116 s, 41k/159k, Δ +0.012 Ω; B **fail** 45 s (mesh coincidence) | 5 / 12 s | pass | **validated** |
| `coupled_layered_coated_grounded_coplanar` | `coupled_coated_grounded_coplanar` | width | pass 202 s, 58k/217k, Δ +0.093 Ω | pass 260 s, 76k/271k, Δ +0.102 Ω | — | 50 / 124 s | fail | **validated** |
| `coupled_layered_coated_microstrip` | `coupled_coated_microstrip` | width | pass 71 s, 23k/85k, Δ +0.100 Ω | pass 82 s, 36k/119k, Δ +0.103 Ω | — | 13 / 42 s | pass | **validated** |
| `coupled_layered_coated_unbacked_coplanar` | `coupled_coated_unbacked_coplanar` | width | pass 193 s, 69k/267k, Δ +0.096 Ω | **fail** 215 s (point limit) | — | 51 / 122 s | fail | Calculate only |
| `coupled_layered_conformal_coated_grounded_coplanar` | `coupled_conformal_coated_grounded_coplanar` | width | pass 55 s, 28k/108k, Δ +0.152 Ω | pass 161 s, 40k/138k, Δ +0.139 Ω | — | 148 / 296 s | pass | **validated** |
| `coupled_layered_conformal_coated_microstrip` | `coupled_conformal_coated_microstrip` | width | pass 58 s, 23k/86k, Δ +0.113 Ω | pass 102 s, 33k/112k, Δ +0.105 Ω | — | 37 / 70 s | fail | **validated** |
| `coupled_layered_conformal_coated_unbacked_coplanar` | `coupled_conformal_coated_unbacked_coplanar` | width | pass 97 s, 36k/142k, Δ +0.150 Ω | pass 126 s, 45k/169k, Δ +0.146 Ω | — | 142 / 290 s | fail | **validated** |
| `coupled_layered_unbacked_coplanar` | `coupled_unbacked_coplanar` | width | pass 167 s, 54k/211k, Δ +0.115 Ω | pass 155 s, 57k/214k, Δ +0.127 Ω | — | 28 / 53 s | fail | **validated** |
| `layered_coated_grounded_coplanar` | `coated_grounded_coplanar` | width | pass 163 s, 54k/200k, Δ +0.034 Ω | pass 227 s, 71k/252k, Δ +0.039 Ω | — | 36 / 123 s | pass | **validated** |
| `layered_coated_microstrip` | `coated_microstrip` | width | pass 150 s, 68k/263k, Δ +0.010 Ω | **fail** 252 s (point limit) | — | 7 / 14 s | fail | Calculate only |
| `layered_coated_unbacked_coplanar` | `coated_unbacked_coplanar` | width | pass 172 s, 59k/231k, Δ +0.069 Ω | pass 241 s, 72k/267k, Δ +0.072 Ω | — | 38 / 88 s | fail | **validated** |
| `layered_conformal_coated_grounded_coplanar` | `conformal_coated_grounded_coplanar` | width | pass 44 s, 26k/98k, Δ +0.056 Ω | pass 110 s, 36k/125k, Δ +0.053 Ω | — | 108 / 227 s | fail | **validated** |
| `layered_conformal_coated_microstrip` | `conformal_coated_microstrip` | width | pass 40 s, 20k/71k, Δ +0.039 Ω | pass 85 s, 29k/98k, Δ +0.033 Ω | — | 25 / 47 s | pass | **validated** |
| `layered_conformal_coated_unbacked_coplanar` | `conformal_coated_unbacked_coplanar` | width | pass 56 s, 32k/126k, Δ +0.119 Ω | pass 88 s, 39k/149k, Δ +0.104 Ω | — | 118 / 212 s | fail | **validated** |
| `layered_unbacked_coplanar` | `unbacked_coplanar` | width | pass 97 s, 44k/170k, Δ +0.103 Ω | pass 104 s, 48k/177k, Δ +0.101 Ω | — | 21 / 44 s | pass | **validated** |
| `split_gap_broadside_stripline` | `layered_broadside_stripline` | lower_width | pass 209 s, 76k/296k, Δ +0.010 Ω | **fail** 194 s (point limit) | upper_width: A pass 248 s, 70k/274k, Δ +0.011 Ω; B **fail** 218 s (point limit) | 9 / 18 s | fail | Calculate only |
| `tapered_layered_broadside_stripline` | `layered_broadside_stripline` | lower_width | pass 102 s, 43k/164k, Δ +0.015 Ω | pass 104 s, 47k/183k, Δ +0.015 Ω | upper_width: A pass 122 s, 40k/154k, Δ +0.016 Ω; B pass 140 s, 45k/175k, Δ +0.017 Ω | 6 / 11 s | pass | **validated** |

Range handling passed for all 24 templates and every study row completed.

- **Validated (21).** Every template that passed at 0.1 Ω passes again (no regression),
  and 12 more pass. All unequal surface pairs offer the left or right width; with the
  second width now measured, `asymmetric_coupled_layered_coated_microstrip` and
  `asymmetric_coupled_layered_conformal_coated_microstrip` also offer the right width.
  `asymmetric_layered_broadside_stripline` keeps the lower width only, and
  `tapered_layered_broadside_stripline` offers both.
- **Still Calculate only (3), all by the point limit.** `layered_coated_microstrip`,
  `coupled_layered_coated_unbacked_coplanar` and `split_gap_broadside_stripline` pass
  input A but, on input B, the refined check (edge, far size and growth halved) exceeds
  300,000 points after the search met the target. Initial search meshes at the last width:
  145,746, 82,622 and 93,714 points (box 26.4, 13.2 and 6.9 mm wide). No template failed
  by a refined shift over 0.5 Ω or by time; the largest refined shift was +0.153 Ω.
- **Second widths.** `asymmetric_layered_broadside_stripline` with an upper-width search
  and offset 0.1 mm again met two trace edges 3e-20 m apart (rejected by the mesher), so
  the upper width is not offered; `split_gap_broadside_stripline` upper width fails by
  the point limit on input B like its lower width.
- **Near the limits.** `asymmetric_coupled_layered_unbacked_coplanar` takes up to 264 s
  and 296k refined points; uniform studies of conformal-coated coplanar templates take
  up to 296 s for 8 samples. Browser times are several times longer.

Baselines (form templates through the same catalog path, not gated):

| Template | Input A | Input B | Studies |
|---|---|---|---|
| `layered_microstrip` | pass 114 s, 50k/196k | **fail** 162 s (point limit) | 5 / 9 s |
| `coated_microstrip` | pass 170 s, 67k/260k | **fail** 262 s (point limit) | 7 / 13 s |
| `grounded_coplanar` ¹ | pass 149 s, 62k/244k | pass 206 s, 78k/291k | 11 / 20 s |

The same point-limit failure on the 26.4 mm version-2 microstrip box appears for the form
templates `layered_microstrip` and `coated_microstrip` in the catalog view; their guided
forms keep version-1 boxes and are not affected.

## Rerun with the coarser search mesh for seven form templates (0.5 Ω)

The user extended the coarser automatic search mesh (edge and far size ×2) to two more
form templates, `coated_microstrip` and `coupled_coated_unbacked_coplanar`, seven in all.
The catalog templates whose search policy is one of these two were run again under the
criteria above, unchanged; no other catalog template uses them, so none of the 21 earlier
passes can change. `split_gap_broadside_stripline` uses another policy and was not rerun.
Same native setup (one thread per run, four in parallel).

| Template | Search policy of | Input A | Input B | Studies | Before | Result |
|---|---|---|---|---|---|---|
| `layered_coated_microstrip` | `coated_microstrip` | pass 76 s, 38k/145k, Δ +0.011 Ω | pass 205 s, 80k/296k, Δ +0.009 Ω | 7 / 15 s | fail (point limit) | **validated** |
| `coupled_layered_coated_unbacked_coplanar` | `coupled_coated_unbacked_coplanar` | pass 89 s, 35k/132k, Δ +0.119 Ω | pass 112 s, 42k/156k, Δ +0.120 Ω | 50 / 110 s | fail (point limit) | **validated** |

Range handling passed for both. Baselines (form templates through the catalog path, not
gated): `coated_microstrip` A pass 95 s, 38k/144k, Δ +0.011 Ω; B pass 212 s, 81k/299k
(1k under the limit), Δ +0.009 Ω; studies 7 / 15 s. `coupled_coated_unbacked_coplanar`
A pass 86 s, 35k/132k, Δ +0.120 Ω; B pass 132 s, 42k/153k, Δ +0.126 Ω; studies 45 / 104 s.

**23 of 24 are validated.** Only `split_gap_broadside_stripline` remains Calculate only
(point limit on input B, above).

### The two added search meshes on the real engine

Catalog starting values, bounds 0.1–0.6 mm, 0.5 Ω tolerance (search stops at 0.25 Ω),
form adapter before (seven-template change not applied) and after:

| Template, target | Before | After |
|---|---|---|
| `coated_microstrip`, 50 Ω | pass 143 s, 7 evaluations, search − refined −0.012 Ω | pass 67 s, 7 evaluations, −0.015 Ω |
| `coupled_coated_unbacked_coplanar`, 100 Ω | **fail** 94 s, point limit in refinement | pass 62 s, 3 evaluations (found at the 0.6 mm bound), −0.169 Ω |
| `coupled_coated_unbacked_coplanar`, 140 Ω | pass 311 s, 11 evaluations, −0.229 Ω | **fail** 134 s: refined check misses (search 140.233 Ω, refined 140.538 Ω) |

Refined minus search impedance on the new search mesh (refined points in parentheses; all
widths stay under 300,000 points):

| Width (mm) | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 | 0.40 | 0.50 | 0.60 |
|---|---|---|---|---|---|---|---|---|
| `coated_microstrip` (Ω) | +0.048 (83k) | +0.035 | +0.027 | +0.022 | +0.020 | +0.015 | +0.011 | +0.009 (213k) |
| `coupled_coated_unbacked_coplanar` (Ω) | **+0.399** (119k) | **+0.307** | **+0.268** | +0.250 | +0.224 | +0.196 | +0.184 | +0.169 (151k) |

- Better: no refinement over the point limit at any width; the `coated_microstrip`
  search takes half the time; the 100 Ω pair search that failed by the point limit passes.
- Worse: for `coupled_coated_unbacked_coplanar` the refined shift grows (0.285 → 0.399 Ω
  at 0.1 mm, 0.166 → 0.224 Ω at 0.3 mm, earlier values from `meshes.json`/`drift.json`)
  and exceeds the 0.25 Ω margin between search stop and tolerance below about 0.25 mm.
  There the refined check fails whenever the search stops above the target by more than
  0.5 Ω minus the shift (0.10 Ω at 0.1 mm), as at 140 Ω above; 130 Ω and 150 Ω passed
  because their searches stopped at +0.061 and −0.071 Ω. The catalog template using this
  policy passed both inputs, whose widths (0.395 and 0.328 mm) are above that range; its
  narrow-width searches were not measured. Not changed here.
- Worse, form test: `test_coated_unbacked_forms.py::test_automatic_width_goal_against_independent_free_space_reference[coupled_coated_unbacked_coplanar]`
  passes with the five-template adapter and fails with seven: its search (0.4–0.6 mm,
  1 Ω tolerance) meets the target, but the refined impedance is no longer closer to the
  independent free-space reference than the search value (reference 181.051 Ω, search
  181.141 Ω, refined 181.545 Ω). The test's expected document mesh was updated to the
  coarser mesh; this reference assertion was left unchanged and fails.

## Point-limit fallback for `coupled_coated_unbacked_coplanar`

After the rerun above the user decided (2026-11-30) that `coupled_coated_unbacked_coplanar`
searches on its earlier, finer automatic mesh and runs the search once more on the coarser
mesh only when the refined check stops at the 300,000-point limit
([defaults](COST.md#width-search-defaults)); `coated_microstrip` keeps the coarser mesh
always. The catalog template `coupled_layered_coated_unbacked_coplanar` uses this policy.

- The form test recorded above as failing,
  `test_automatic_width_goal_against_independent_free_space_reference[coupled_coated_unbacked_coplanar]`,
  searches 0.4–0.6 mm, where the finer mesh stays under the point limit; with the fallback
  it runs on the finer mesh again, as when it passed with the five-template adapter. Its
  expected document mesh is back to the finer mesh, and its reference assertion and
  tolerance are unchanged. It passes again on the real engine (below).
- `coupled_layered_coated_unbacked_coplanar` was validated with the coarser mesh always
  (inputs A and B at 0.395 and 0.328 mm). Under the fallback both inputs search on the finer
  mesh first; the rerun is below. Before the rerun above, with the finer mesh, its
  result was "fail (point limit)".
- The 140 Ω and 100 Ω form searches above are the measured cases for the two regions:
  140 Ω (finer mesh) passed in 311 s; 100 Ω failed on the finer mesh by the point limit in
  94 s and passed on the coarser mesh in 62 s, so a retried search takes about the sum.
  The real-engine run of the fallback is below.

### The fallback on the real engine

Run on this branch (engine 96aad05f), native, one thread per run, three or four runs in
parallel. Form searches use the catalog starting values, bounds 0.1–0.6 mm, 0.5 Ω tolerance;
"reopen" saves the design document with the reply's `search_mesh`, opens it with
`design-open` and runs the search the form sends.

| Target | Final mesh | Retry (first stage, width, evaluations) | Total | Width | Refined − search | Reopen |
|---|---|---|---|---|---|---|
| 100 Ω | coarser | refinement, 0.600 mm, 2 | 156 s | 0.600 mm | +0.169 Ω | same result, 58 s, no retry |
| 101 Ω | coarser | refinement, 0.584 mm, 7 | 296 s | 0.577 mm | +0.171 Ω | same result, 99 s, no retry |
| 130 Ω | finer | — | 254 s | 0.205 mm | +0.197 Ω | same result, 239 s |
| 140 Ω | finer | — | 273 s | 0.157 mm | +0.229 Ω | same result, 264 s |
| 150 Ω | finer | — | 267 s | 0.121 mm | +0.256 Ω | same result, 257 s |
| 157 Ω | finer | — | 245 s | 0.102 mm | +0.281 Ω | same result, 247 s |

All six pass both residuals within 0.5 Ω; the 140 Ω search that missed with the coarser mesh
always passes again. The retry path runs end to end; a retried search takes the failed first
attempt plus the second (101 Ω: 296 s, 4 s under the 300 s budget of the criteria). A
reopened design carries the mesh the search used and repeats the result exactly, without a
second retry.

Catalog template under the fallback, criteria above unchanged:

| Template | Input A | Input B | Studies | Result |
|---|---|---|---|---|
| `coupled_layered_coated_unbacked_coplanar` | pass 174 s, finer mesh, 70k/268k, Δ +0.096 Ω | pass 246 s with a retry (first attempt: refinement at 0.328 mm, 7 evaluations), 42k/156k, Δ +0.120 Ω | 38 / 96 s | **validated** |
| `layered_coated_microstrip` (policy unchanged) | pass 61 s, 38k/145k, Δ +0.011 Ω | pass 176 s, 80k/296k, Δ +0.009 Ω | 6 / 12 s | **validated** |

Range handling passed for both; 23 of 24 remain validated. The form test
`test_automatic_width_goal_against_independent_free_space_reference[coupled_coated_unbacked_coplanar]`
passes again on the real engine with its assertion and tolerance unchanged.

## Earlier criteria (0.1 Ω, before the web defaults)

### Method (fixed before any run)

- Path: the real adapter, as the catalog calls it. Parameters are resolved by
  `catalog-document` (version 2, boxes written explicitly), with no explicit mesh, so the
  automatic search policy applies. Each template uses the policy of its nearest form
  template (the name without `layered_`; the three broadside variants use
  `layered_broadside_stripline`).
- Find a value, inputs A and B (two different stacks and materials): tolerance 0.1 Ω,
  32 evaluations, the analogue's search threshold. A pass needs both the initial and the
  separately refined residual within 0.1 Ω, no 300,000-point error, at most 300 s native
  wall time, and a search history monotone in the searched width. The target is 50 Ω
  (single) or 100 Ω (pair) when 0.08–0.8 mm brackets it, otherwise the rounded impedance
  at 0.3 mm.
- Range handling (input A): a target outside the bounds must fail with the search
  history, not return a value.
- Studies (input A): corners on the search variable and one stack input, ±10 %; and
  8 independent uniform samples (seed 1) on two other study inputs, ±10 %. Every row must
  complete, each study within 300 s.
- A template passes only if every item passes. Nothing was relaxed after the results.
  For unequal pairs the second variable (right or upper width) was then checked with the
  same rules; a variable that fails is not offered.
- Reported but not gated: refined minus initial impedance (Δ), initial/refined mesh points.
- Native Linux, one thread per run, four runs in parallel. Browser (Pyodide) times are not
  measured; they are typically several times longer.

These runs predate the current [width-search defaults](COST.md#width-search-defaults).
They used a 0.1 Ω tolerance and the search threshold the form analogue had then: the
tolerance, or half of it for unequal pairs and coplanar striplines. New searches stop at
half the tolerance for every template, which narrows where a search may stop and can
take more evaluations. The list of validated templates has not been measured again
under that rule; the revalidation above does.

### Results

Times are native wall times; points are initial/refined mesh points at the found value;
studies are corners / uniform times. "Refined miss" means the refined solve was more
than 0.1 Ω from the target; "point limit" means the refinement exceeded 300,000 points.

| Template | Search policy of | Variable | Input A | Input B | Studies | Result |
|---|---|---|---|---|---|---|
| `asymmetric_coupled_layered_coated_grounded_coplanar` | `asymmetric_coupled_coated_grounded_coplanar` | left_width | **fail** 359 s (point limit) | **fail** 451 s (point limit) | 47 s / 117 s | Calculate only |
| `asymmetric_coupled_layered_coated_microstrip` | `asymmetric_coupled_coated_microstrip` | left_width | pass 120 s, 31k/117k pts, Δ 0.089 Ω | pass 203 s, 55k/193k pts, Δ 0.095 Ω; right_width: A **fail** 178 s (refined miss), B **fail** 220 s (refined miss) | 14 s / 37 s | **validated** |
| `asymmetric_coupled_layered_coated_unbacked_coplanar` | `asymmetric_coupled_coated_unbacked_coplanar` | left_width | **fail** 317 s (point limit) | **fail** 450 s (point limit) | 50 s / 126 s | Calculate only |
| `asymmetric_coupled_layered_conformal_coated_grounded_coplanar` | `asymmetric_coupled_conformal_coated_grounded_coplanar` | left_width | pass 128 s, 42k/164k pts, Δ 0.106 Ω | **fail** 228 s (refined miss) | 129 s / 264 s | Calculate only |
| `asymmetric_coupled_layered_conformal_coated_microstrip` | `asymmetric_coupled_conformal_coated_microstrip` | left_width | pass 94 s, 31k/114k pts, Δ 0.088 Ω | pass 184 s, 49k/175k pts, Δ 0.094 Ω; right_width: A pass 58 s, 31k/114k pts, Δ 0.090 Ω, B **fail** 168 s (refined miss) | 36 s / 72 s | **validated** |
| `asymmetric_coupled_layered_conformal_coated_unbacked_coplanar` | `asymmetric_coupled_conformal_coated_unbacked_coplanar` | left_width | **fail** 164 s (refined miss) | pass 222 s, 61k/232k pts, Δ 0.132 Ω | 137 s / 268 s | Calculate only |
| `asymmetric_coupled_layered_unbacked_coplanar` | `asymmetric_coupled_unbacked_coplanar` | left_width | **fail** 295 s (refined miss) | **fail** 320 s (refined miss) | 28 s / 55 s | Calculate only |
| `asymmetric_layered_broadside_stripline` | `layered_broadside_stripline` | lower_width | pass 133 s, 43k/165k pts, Δ 0.010 Ω | pass 164 s, 48k/189k pts, Δ 0.011 Ω; upper_width: A pass 160 s, 41k/159k pts, Δ 0.012 Ω, B **fail** 61 s (mesh coincidence) | 5 s / 11 s | **validated** |
| `coupled_layered_coated_grounded_coplanar` | `coupled_coated_grounded_coplanar` | width | pass 252 s, 58k/217k pts, Δ 0.092 Ω | **fail** 311 s (refined miss) | 50 s / 122 s | Calculate only |
| `coupled_layered_coated_microstrip` | `coupled_coated_microstrip` | width | pass 69 s, 23k/85k pts, Δ 0.100 Ω | pass 87 s, 36k/119k pts, Δ 0.103 Ω | 13 s / 44 s | **validated** |
| `coupled_layered_coated_unbacked_coplanar` | `coupled_coated_unbacked_coplanar` | width | pass 207 s, 69k/267k pts, Δ 0.096 Ω | **fail** 204 s (point limit) | 51 s / 105 s | Calculate only |
| `coupled_layered_conformal_coated_grounded_coplanar` | `coupled_conformal_coated_grounded_coplanar` | width | pass 78 s, 28k/108k pts, Δ 0.152 Ω | pass 147 s, 40k/138k pts, Δ 0.139 Ω | 126 s / 273 s | **validated** |
| `coupled_layered_conformal_coated_microstrip` | `coupled_conformal_coated_microstrip` | width | pass 75 s, 23k/86k pts, Δ 0.111 Ω | **fail** 124 s (refined miss) | 33 s / 67 s | Calculate only |
| `coupled_layered_conformal_coated_unbacked_coplanar` | `coupled_conformal_coated_unbacked_coplanar` | width | **fail** 81 s (refined miss) | pass 137 s, 45k/169k pts, Δ 0.142 Ω | 126 s / 274 s | Calculate only |
| `coupled_layered_unbacked_coplanar` | `coupled_unbacked_coplanar` | width | pass 170 s, 54k/211k pts, Δ 0.115 Ω | **fail** 192 s (refined miss) | 26 s / 57 s | Calculate only |
| `layered_coated_grounded_coplanar` | `coated_grounded_coplanar` | width | pass 160 s, 54k/200k pts, Δ 0.034 Ω | pass 215 s, 71k/252k pts, Δ 0.039 Ω | 39 s / 129 s | **validated** |
| `layered_coated_microstrip` | `coated_microstrip` | width | pass 147 s, 68k/263k pts, Δ 0.010 Ω | **fail** 258 s (point limit) | 7 s / 15 s | Calculate only |
| `layered_coated_unbacked_coplanar` | `coated_unbacked_coplanar` | width | **fail** 185 s (refined miss) | pass 230 s, 72k/267k pts, Δ 0.072 Ω | 34 s / 75 s | Calculate only |
| `layered_conformal_coated_grounded_coplanar` | `conformal_coated_grounded_coplanar` | width | pass 61 s, 26k/98k pts, Δ 0.057 Ω | **fail** 102 s (refined miss) | 94 s / 200 s | Calculate only |
| `layered_conformal_coated_microstrip` | `conformal_coated_microstrip` | width | pass 40 s, 20k/71k pts, Δ 0.039 Ω | pass 77 s, 29k/98k pts, Δ 0.033 Ω | 25 s / 42 s | **validated** |
| `layered_conformal_coated_unbacked_coplanar` | `conformal_coated_unbacked_coplanar` | width | **fail** 56 s (refined miss) | **fail** 91 s (refined miss) | 102 s / 181 s | Calculate only |
| `layered_unbacked_coplanar` | `unbacked_coplanar` | width | pass 133 s, 44k/170k pts, Δ 0.101 Ω | pass 115 s, 48k/177k pts, Δ 0.101 Ω | 21 s / 44 s | **validated** |
| `split_gap_broadside_stripline` | `layered_broadside_stripline` | lower_width | pass 223 s, 76k/296k pts, Δ 0.010 Ω | **fail** 304 s (point limit) | 9 s / 20 s | Calculate only |
| `tapered_layered_broadside_stripline` | `layered_broadside_stripline` | lower_width | pass 109 s, 43k/164k pts, Δ 0.015 Ω | pass 121 s, 47k/183k pts, Δ 0.015 Ω; upper_width: A pass 153 s, 40k/154k pts, Δ 0.016 Ω, B pass 168 s, 45k/175k pts, Δ 0.017 Ω | 7 s / 12 s | **validated** |


Range handling passed for all 24 templates and every study row completed.

Validated (9): `layered_conformal_coated_microstrip`, `layered_coated_grounded_coplanar`,
`layered_unbacked_coplanar`, `coupled_layered_coated_microstrip`,
`coupled_layered_conformal_coated_grounded_coplanar`,
`asymmetric_coupled_layered_coated_microstrip` (left width only),
`asymmetric_coupled_layered_conformal_coated_microstrip` (left width only),
`asymmetric_layered_broadside_stripline` (lower width only) and
`tapered_layered_broadside_stripline` (lower and upper width).

### Findings

- Most failures are refinement-stage failures with the version-2 boxes the catalog
  writes: the form policies were reviewed on version-1 boxes. The form template
  `layered_microstrip`, run through the same catalog path as a baseline, passes input A
  (119 s, 196k points) but exceeds the point limit on input B. The guided forms
  themselves keep version-1 boxes and are not affected; catalog searches of form
  templates are.
- `asymmetric_layered_broadside_stripline` with an upper-width search and offset
  0.1 mm met two trace edges 3e-20 m apart, which the mesher rejects. Lower-width
  searches did not meet it in either input, but other values can.
- Studies of conformal-coated coplanar templates take 100–275 s natively for 8 samples.

## Checks

`python -m pytest -q workbench/tests/test_catalog_search.py` checks the list, the
routing to the analogue's mesh policy, one short coarse-mesh search per template and
the refusal of unvalidated variables (about 7 minutes). The full validation is not part
of the test suite.
