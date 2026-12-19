# Calculation cost in the web app

[한국어](COST.ko.md)

The timing tables below were measured with a fixed point budget. Interactive impedance jobs now show a warning above 300,000 points and continue at the requested mesh resolution.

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

**Time limits.** The app stops a calculation after fifteen minutes when it is a width
search, a parameter study or a yield run (live or saved), and after five minutes otherwise,
in the browser and in the desktop application alike (user decision, 2026-12-01; searches
had five minutes before). When the upper browser time of a row reaches the limit of its
request, the status line adds `· may reach the fifteen-minute limit` (or `five-minute`) and
the hand-off line adds `It may reach the fifteen-minute limit.`; in the table that is one
lossy-line row (no search row since the search rows were measured again with the web
defaults: the largest upper time is 653 s). A width search of `coupled_coated_unbacked_coplanar`
without an explicit mesh, which can run twice (see [below](#width-search-defaults)), also
adds `(the search runs again if its first try stops at the mesh point limit)`, with the limit
note, to the status line and the hand-off line, whatever its upper time. In the browser an
interactive calculation keeps the 300,000-point mesh limit, so this search can still run twice
there; the desktop application runs it without that limit (below).

## In the desktop application

The desktop application calculates natively on your computer, not in Pyodide, so its status
line shows `· expected on this computer about X s` instead of the browser time. X is the
measured native time: the table's browser estimate / 1.81 (the median Pyodide ratio), which
is the one-core native time of the measurement up to rounding (for an edited mesh, the
mesh-point model's native time; the lossy-line frequency scaling is kept). No upper value is
shown: the table's upper value is the largest Pyodide ratio (4.21), which says nothing about
a native run, and the measurement has no repeat runs and no other computers from which a
native upper value could be derived. The measurement ran on one core of an Intel Xeon at
2.10 GHz with one BLAS thread; the desktop application does not pin its threads, and a
slower computer or other running work takes longer.

The limit note compares that time with the request's limit (`· may reach the
fifteen-minute limit` or `five-minute`). With the current table no measured row reaches its limit natively (the
slowest: a lossy line of `coupled_layered_conformal_coated_grounded_coplanar` about 80 s of
five minutes, the `coupled_coated_unbacked_coplanar` search about 155 s of fifteen), so
on the desktop the note appears only for estimates from an edited mesh. The desktop
application runs interactive calculations without the 300,000-point mesh limit, so its search
runs once and its status line has no retry note. For the `coupled_coated_unbacked_coplanar` search the
real-engine runs [below](#width-search-defaults) took
245–273 s without a retry and up to 296 s with one. The hand-off for a computer is a browser
feature and keeps the browser time.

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
refined mesh. A search on the automatic mesh corrects a missed check on the refined mesh
([below](#width-search-defaults)); a search with a fixed mesh, or one whose correction
fails, ends in an error. The engine message is shown as written, and under it the app reads the
engine's own search history and states, in the interface language:

> Refinement shift 0.210 Ω at 0.2670 mm (refined minus search mesh); search residual
> 0.030 Ω. The search stops at half the tolerance, so a tolerance of at least 2 × shift
> ≈ 0.42 Ω guarantees the refined check at this shift. The shift can differ at another
> width. The tolerance setting is not changed here.

The search stops within its search tolerance on the search mesh and the refined check
needs the tolerance, so the check is certain to pass when |shift| ≤ tolerance − search
tolerance. The tolerance line therefore depends on the search tolerance of the request:

| Search tolerance | When | Line shown |
| --- | --- | --- |
| tolerance / 2 | every new search (the request names no search tolerance) | a tolerance ≥ 2 × \|shift\| guarantees the check at this shift |
| a saved value below the tolerance | a reopened design | a tolerance ≥ search tolerance + \|shift\| guarantees it |
| a saved value equal to the tolerance | a design saved before the half-tolerance rule | no tolerance guarantees it; residual + \|shift\| is a reference value only |

The shift is the one measured at the width the search found; at another width it can
differ. A separate pre-check before the search was measured and not adopted: it made
successful searches 43–53 % slower.

The advice adds no calculation and the saved receipt is unchanged.

## Width-search defaults

New width searches from the guided forms and the catalog use these defaults. The
engine's own defaults, the final acceptance rule (the refined result within the
tolerance) and saved documents are not changed: a saved design names its mesh and its
search tolerance, and a reopened one keeps both and its tolerance
(`test_saved_controls.py` reopens the designs the earlier adapter wrote and gets the
same text and request identity).

- **Tolerance 0.5 Ω** (was 0.1 Ω). The value in the form can be edited as before.
- **Search tolerance = tolerance / 2 for every template** (before, only the unequal
  pairs and the coplanar striplines; the others searched to the full tolerance, which
  leaves no room for the refinement shift).
- **A coarser search mesh for six templates**: `grounded_coplanar`,
  `layered_grounded_coplanar`, `coupled_layered_grounded_coplanar`,
  `asymmetric_coupled_coated_grounded_coplanar`,
  `asymmetric_coupled_coated_unbacked_coplanar` and `coated_microstrip` always use twice
  the edge size and twice the far size of the earlier search mesh.
- **A point-limit fallback for one template**: `coupled_coated_unbacked_coplanar`
  searches on the earlier search mesh, and only when that search's refined check stops at
  the 300,000-point limit does it run the search once more on the coarser mesh. Other
  failures (bounds, a refined check that misses, the evaluation budget, the point limit
  on the search mesh itself) are not retried, and a request with an explicit mesh never
  is. The reply records the mesh actually used (`design.search_mesh`; given back as the
  request mesh it reproduces the search) and, after a retry, `design.mesh_retry` (the
  first mesh, its stage, width, evaluation count and the engine's message); the page then
  adds one line saying so. A design saved for a computer before searching (the phone
  hand-off) keeps the earlier mesh, and `sipi run` does not retry.
- **A refined-mesh correction when the check misses** (user decision, 2026-12-04): a
  search on the automatic mesh asks the engine for refinement policy `root` with at most
  three refined steps. A search whose refined check passes is unchanged. When the check
  misses, the engine steps the width on the refined mesh (secant steps from the search
  slope) until the refined impedance is within the tolerance and then solves the search
  mesh at that width for the record. The answer meets the tolerance on the refined mesh;
  its search-mesh impedance is shown for reference only and need not. The reply carries
  `design.basis = 'refined'`, `design.search_parameter` (the width the search found) and
  the `root` and `root-search` rows in its history, and the page says that the value was
  corrected on the refined mesh. A correction that leaves the bounds, has no usable slope
  or does not reach the tolerance in three steps ends in the engine's error and the
  advice above. A request with an explicit mesh keeps the policy it names, or the plain
  check when it names none; after a search, the guided form keeps the result mesh together
  with the policy that search used. A design saved from an automatic search is
  `sipi.impedance-design/5` with its `refinement` and runs the same correction under
  `sipi run`; a save with an explicit mesh and no policy stays `/4`. The tolerance, the
  search tolerance, the meshes and the 300,000-point limit are unchanged.

**Why 0.5 Ω.** The refined check passes for certain when the refinement shift is at
most tolerance − search tolerance, which is tolerance / 2 with the rule above.
`tools/width_search/results/drift.json` records the shift of the 48 form templates at
the catalog starting values. At the starting width (0.3 mm) it is 0.012–0.391 Ω on the
43 templates whose refined solve completed. 9 of the 43 are within 0.05 Ω (half of the
earlier 0.1 Ω) and 38 are within 0.25 Ω (half of 0.5 Ω). The five above 0.25 Ω
(`unbacked_coplanar`, `asymmetric_coupled_unbacked_coplanar`,
`coupled_grounded_coplanar`, `coupled_conformal_coated_unbacked_coplanar`,
`coupled_unbacked_coplanar`, 0.251–0.391 Ω) can still miss at 0.5 Ω; the advice line
then states the tolerance their shift needs. In the full searches of the
[web cost table](../docs/packages/sipi/web_cost.md), run with the earlier search rule, 25
of the 26 searches that missed their refined check at 0.1 Ω succeeded at 0.5 Ω; measured
again with the web defaults, 70 of the 71 offered searches complete, and the 71st with
the refined-mesh correction. The
shift grows toward narrow traces: at
0.1 mm it is 0.035–0.734 Ω and 21 of 43 are within 0.25 Ω; at 0.6 mm 40 of 41 are.

**Why the refined-mesh correction.** The one catalog search that still failed,
`coupled_layered_conformal_coated_unbacked_coplanar` at its starting values, was a correct
rejection: its search stopped +0.220 Ω above the target on the search mesh (inside the
0.25 Ω search tolerance) and the refinement shift there was +0.32 Ω, so the refined result
was +0.539 Ω off. Neither tighter bounds nor the coarser mesh of the point-limit retry make
the check certain, and a tighter search tolerance costs every search more evaluations. The
correction costs nothing when the check passes and, when it misses, adds one refined solve
per step plus one search-mesh solve. Measured natively on the three templates of that
family (layered, coupled and unequal pair), five cases each (catalog starting values, the
validation input of `test_catalog_search.py`, a second stackup, and targets of the 0.12
and 0.55 mm widths), with criteria fixed before the run: all 15 complete within 0.5 Ω on
the refined mesh, with no point-limit error (largest mesh 232,185 points) and 39–121 s per
search (three in parallel). Only the formerly failing case used the correction: one refined
step from +0.539 to +0.005 Ω (91 s). Its search-mesh residual at the corrected width is
−0.317 Ω, which is why the page shows that value for reference only. On a mesh a third of
the refined one, two narrow cases (0.12 mm) that passed their check without a correction
are 0.58 and 0.63 Ω off: at narrow widths the refined mesh itself is not converged, with or
without the correction. Not measured: the correction in the browser, and other templates
whose check misses.

**Why the coarser search mesh.** For the first five templates above, the refined check
of the earlier search mesh exceeded the 300,000-point limit at 0.1, 0.3 and 0.6 mm, so
every search failed. With the candidate recorded as "far x2, edge x2" in
`tools/width_search/results/meshes.json` the refined mesh has at most 233,800–282,309
points and the shift at 0.3 mm is 0.044–0.177 Ω. One case stays over the limit:
`coupled_layered_grounded_coplanar` at 0.6 mm. `coated_microstrip` and
`coupled_coated_unbacked_coplanar` reached the limit only at 0.6 mm (at 0.1 and 0.3 mm
their refined meshes had at most 245,112 and 272,857 points); user decisions added them,
the first always and the second as a fallback. With the candidate their refined meshes
stay under the limit at all three widths (at most 213,192 and 150,705 points). On the real
engine `coated_microstrip` then searched 50 Ω in 67 s instead of 143 s
([CATALOG_TOOLS.md](CATALOG_TOOLS.md)). For `coupled_coated_unbacked_coplanar` the coarser
mesh's refinement shift exceeds the 0.25 Ω search room below about 0.25 mm (0.10 mm
+0.399, 0.15 +0.307, 0.20 +0.268, 0.25 +0.250, 0.30 +0.224, 0.60 +0.169 Ω), so a 140 Ω
search that passed on the earlier mesh failed on it, while a 100 Ω search (found at the
0.6 mm bound) that failed by the point limit on the earlier mesh passed. The two trouble
regions do not overlap (point limit only near 0.6 mm; too large a shift only below about
0.25 mm), hence the fallback: earlier mesh first, coarser mesh only at the point limit.
A retried search takes longer: the failed first attempt (94 s for the 100 Ω search) plus
the coarser search (62 s). A coarser search mesh also makes the refined check coarser (it
halves the search mesh), so for these templates the accepted result is checked on a mesh
with the edge and far size of the earlier search mesh and half its grade.

Full searches with the new defaults were run natively for six templates (catalog
starting values, bounds 0.1–0.6 mm, 0.5 Ω, one core, other jobs running). The first five
templates above, each with the default-mesh impedance at 0.3 mm as the target, all
complete: 8 evaluations, the search within 0.11–0.23 Ω and the refined check within
0.0002–0.146 Ω of the target, 149–224 s. `coupled_microstrip` at 100 Ω completes in 11
evaluations (search 100.069 Ω, refined 100.123 Ω, 143 s); with the earlier defaults the
same request missed its refined check by 0.023 Ω.

The cost table's search row for `coupled_coated_unbacked_coplanar` is heavy and was
measured with the web defaults: it completed without a retry in 155 s native (281 s
expected in the browser, up to 653 s); the expected time shown covers one search, not a
retry. On the real engine a retried search takes the failed first
attempt plus the second (100 Ω: 156 s, 101 Ω: 296 s), and searches that pass on the earlier
mesh take 245–273 s (130–157 Ω); see [CATALOG_TOOLS.md](CATALOG_TOOLS.md#the-fallback-on-the-real-engine).
In the browser (the page's Worker in headless Chromium on Linux, engine pin openphysics
0514fce8, the engine already loaded, one run each) the same form searches took 128 s at
100 Ω (with a retry), 256 s at 101 Ω (with a retry) and 251 s at 140 Ω (no retry), up to
85 % of the earlier five-minute limit; loading the engine first adds about 8 s. Measured again on 2026-12-07 with `tools/web_cost/browser_search_timing.mjs` (development staging of SIPI `7fa3042`, openphysics `94636547`, Pyodide 0.29.5, headless Chrome for Testing 158.0.8127.88 on Linux x86_64, Xeon 2.10 GHz with 4 vCPUs, a fresh page per target, one run each; `tools/web_cost/results/browser-search-timing-linux-7fa3042.json`): 145 s at 100 Ω (with a retry), 316 s at 101 Ω (with a retry) and 284 s at 140 Ω (no retry), all completed within the requested tolerance and at most 35 % of the fifteen-minute limit; loading the engine took 9.9 s before each search. The two measurements differ in engine commit and machine, so the difference is not attributed to either. Repeated five times on 2026-12-09 under the same conditions (development staging of SIPI `70b4e85`, openphysics `ee73665`, same browser, machine type and path; `tools/web_cost/results/browser-search-timing-linux-70b4e85-x5.json`), all 15 searches completed within tolerance with the same widths and the same retry pattern; median (range) 158 s (152–182) at 100 Ω, 338 s (326–346) at 101 Ω and 328 s (288–340) at 140 Ω, at most 39 % of the fifteen-minute limit, with engine loads of 9.6–10.9 s. With the
browser's processes held to half a core (a CPU quota, about 2.2 times slower; Chromium's own
CPU throttling does not reach the Worker) the 101 and 140 Ω searches stopped at that limit
and the 100 Ω search finished in 294 s on one of two runs; with the limit raised in a test
copy they finished in 279, 595 and 576 s with the same results, which is why searches now
have fifteen minutes. About five times slower, a search can still reach it. The full width searches of all 71
offered templates (the form templates and the validated catalog templates of
[CATALOG_TOOLS.md](CATALOG_TOOLS.md)) were measured natively with the new defaults for the
[web cost table](../docs/packages/sipi/web_cost.md): 70 complete in 9.5–155 s;
`coupled_layered_conformal_coated_unbacked_coplanar` missed its refined check and, with
the refined-mesh correction, completes in 91 s (one refined step). Not
measured: other searches in the browser (apart from `coupled_layered_grounded_coplanar`,
[timed below](#timing-the-search-on-other-systems)), and searches at other targets or starting values.

### Timing the search on other systems

`tools/web_cost/browser_search_timing.mjs` times this search in a real browser through the
page and its Worker: on a fresh page for each target it loads the engine (timed on its own),
opens the catalog view and runs the width search of `coupled_coated_unbacked_coplanar` with
the catalog starting values, bounds 0.1–0.6 mm and tolerance 0.5 Ω at 100, 101 and 140 Ω,
one at a time. The JSON gives each search's outcome (finished, limit message or error text),
elapsed seconds, whether it ran again after the point limit (`mesh_retry`), the width found,
the initial and refined impedance and the WebAssembly heap the page shows, with the OS, CPU,
browser and the SIPI, engine and shared-package commits. It is a measurement, not a test,
and changes no limit.

```sh
python workbench/packaging/browser.py --engine . --shared <openphysics> \
  --output .validation/sipi-web --allow-engine-ref "$(git rev-parse HEAD)"   # setuptools >= 77
CHROME=<chrome or chromium> node tools/web_cost/browser_search_timing.mjs .validation/sipi-web \
  --out timing.json
```

The manual workflow **Browser search timing** (`.github/workflows/browser-search-timing.yml`)
runs it in the runner's Chrome on `ubuntu-latest`, `macos-15` and `windows-latest` and uploads
`browser-search-timing-<OS>` artifacts. It runs only when dispatched (Actions → Browser search
timing → Run workflow, or `gh workflow run browser-search-timing.yml --ref main`), never
on push or pull requests, and is not a required check. GitHub offers the dispatch only once
the workflow file is on the default branch, and the job runs only when dispatched on `main`
(a dispatch on another branch skips it), so it times the code on `main`. Its optional inputs
`template` and `targets` (for example `coupled_layered_grounded_coplanar` and `92,93,152`) are
passed to the tool's `--template` and `--targets`; left empty, it times the default template
at 100, 101 and 140 Ω.

Dispatched on 2026-12-09 on `main` `70b4e85` (run 48254398208, one run per target on each
runner; `tools/web_cost/results/browser-search-timing-ci-<os>-70b4e85.json`), all nine
searches finished within tolerance with the same widths and retry pattern as the Linux
runs above, with no page errors and no remote requests:

| Runner (image, CPU) | Chrome | 100 Ω | 101 Ω | 140 Ω | Engine load |
|---|---|---|---|---|---|
| `ubuntu-latest` (ubuntu26 20261129.15.1, x64 AMD EPYC 9V74, 4 CPUs) | 158.0.8127.88 | 139 s | 291 s | 263 s | 9.1–9.9 s |
| `macos-15` (macos15 20261130.0572.1, arm64 Apple M1 virtual, 3 CPUs) | 158.0.8127.89 | 134 s | 262 s | 196 s | 7.2–14.2 s |
| `windows-latest` (win25-vs2026 20261129.326.1, x64 Xeon Platinum 8573C, 4 CPUs) | 158.0.8127.89 | 124 s | 250 s | 226 s | 8.5–9.5 s |

Dispatched again on 2026-12-19 on `main` `2871637e` (run 50466967407;
`tools/web_cost/results/browser-search-timing-ci-<os>-2871637.json`): all nine searches
finished within tolerance with the same widths, the same initial and refined impedances on
every runner, and the same retry pattern (100 and 101 Ω ran again on the coarser mesh, 140 Ω
did not), with no page errors and no remote requests. The longest took 289 s, 32 % of the
fifteen-minute limit:

| Runner (image, CPU) | Chrome | 100 Ω | 101 Ω | 140 Ω | Engine load |
|---|---|---|---|---|---|
| `ubuntu-latest` (ubuntu26 20261214.36.1, x64 AMD EPYC 7763, 4 CPUs) | 159.0.8154.58 | 129 s | 273 s | 247 s | 8.8–9.6 s |
| `macos-15` (macos15 20261215.0602.1, arm64 Apple M1 virtual, 3 CPUs) | 159.0.8154.59 | 118 s | 224 s | 199 s | 5.8–7.7 s |
| `windows-latest` (win25-vs2026 20261213.340.1, x64 Xeon Platinum 8573C, 4 CPUs) | 159.0.8154.59 | 146 s | 289 s | 266 s | 9.2–11.8 s |

These are single runs on shared hosted runners, so the differences between them are not
attributed to the operating system. The workflow times the search only; the other
real-browser drivers in `workbench/tests/*-browser.mjs` run in the separate **Browser drivers**
workflow ([results per runner](BROWSER_DRIVERS.md#results)).

`--template NAME` times the width search of another catalog template with the same form
(default `coupled_coated_unbacked_coplanar`; give its targets with `--targets`). On
2026-12-19 it timed the second point-limit fallback template,
`coupled_layered_grounded_coplanar` (development staging of SIPI `1ba8695a`, openphysics
`668d7a53`, Pyodide 0.29.5, headless Chrome for Testing 158.0.8127.88 on Linux x86_64, Xeon
2.30 GHz with 4 vCPUs, a fresh page per target, one run each;
`tools/web_cost/results/browser-search-timing-linux-coupled_layered_grounded_coplanar-1ba8695a.json`). The targets
were fixed before the run from the default-mesh impedance of the catalog starting values
(92.19 Ω at 0.6 mm and 152.18 Ω at 0.15 mm, rounded, and 1 Ω above the first):

| Target | Outcome | Retry | Width | Refined | Time |
|---|---|---|---|---|---|
| 92 Ω | error: the target is not bracketed by the endpoint impedances | – | – | – | 22 s |
| 93 Ω | finished | yes | 0.5922 mm | 92.917 Ω | 194 s |
| 152 Ω | finished | no | 0.1518 mm | 152.144 Ω | 169 s |

At 93 Ω the refined check at 0.592 mm stopped at the point limit and the search ran again
on its coarser mesh, as `coupled_coated_unbacked_coplanar` does at 100 Ω. Both finished
searches were within the 0.5 Ω tolerance and took at most 22 % of the fifteen-minute limit;
the engine loaded in 7.1–7.3 s, with no page errors and no remote requests. 92 Ω is outside
the range of the search mesh (its impedance at 0.6 mm is above 92 Ω, although the default
mesh gives 92.19 Ω), so the page refuses it, as the native adapter does: a consequence of the
target choice, not of a time limit.

On the three runners (run 50466996456, `main` `2871637e`, the same targets;
`tools/web_cost/results/browser-search-timing-ci-<os>-coupled_layered_grounded_coplanar-2871637.json`)
each target ended as on Linux above: 92 Ω refused as not bracketed, 93 Ω found after the
retry and 152 Ω found without it, with the same widths and refined impedances (0.5922 mm,
92.917 Ω; 0.1518 mm, 152.144 Ω) on every runner, within the 0.5 Ω tolerance, with no page
errors and no remote requests. The longest took 251 s, 28 % of the fifteen-minute limit:

| Runner (image, CPU) | Chrome | 92 Ω (refused) | 93 Ω | 152 Ω | Engine load |
|---|---|---|---|---|---|
| `ubuntu-latest` (ubuntu26 20261214.36.1, x64 AMD EPYC 7763, 4 CPUs) | 159.0.8154.58 | 29 s | 251 s | 210 s | 9.3–10.4 s |
| `macos-15` (macos15 20261215.0602.1, arm64 Apple M1 virtual, 3 CPUs) | 159.0.8154.59 | 28 s | 196 s | 162 s | 9.3–10.0 s |
| `windows-latest` (win25-vs2026 20261213.340.1, x64 AMD EPYC 9V74, 4 CPUs) | 159.0.8154.59 | 27 s | 228 s | 195 s | 7.4–8.2 s |

Not measured: repeated runs.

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

The cost table first measured this template with the general starting values, which
fail; its old rows came from those failed runs. Measured again with its own values on
2026-12-19 ([web cost](../docs/packages/sipi/web_cost.md#per-template)):

| Estimate (`ui/cost-table.js`) | Before (failed runs, general values) | Now (its own values) |
|---|---|---|
| analyze | fast, 0 s (the run had no mesh) | moderate, 7.4 s (upper 17.2 s), 30,098 points |
| lossy line | moderate, 3.3 s (the run stopped with an error) | no estimate: the engine refuses the 18 µm plane at 0.1 GHz (skin depth) |
| width search | no row | no row (not offered) |

## Files and checks

* `packaging/cost_table.py` writes `ui/cost-table.js` from
  `tools/web_cost/results/cost-table.json` (one row per template and operation with its
  default `edge_size`; 17.8 kB, 3.2 kB compressed). `--check` fails when the module is
  out of date.
* `ui/cost.js` holds the lookup and the mesh-point model; `ui/search-advice.js` the
  refined-check advice.
* Tests: `node --test tests/cost.test.mjs`, `pytest tests/test_cost_table.py` and the
  browser check `node workbench/tests/cost-browser.mjs STAGED_DIR` (the guided and catalog
  searches at 0.01 Ω on the automatic mesh corrected on the refined mesh, with their
  summaries in English and Korean; the search advice of a reopened design on its fixed
  mesh in English and Korean; the expected time while calculating, a heavy
  catalog template saved for a computer on a 390 px phone, no limit note while a search
  well under fifteen minutes runs, the fifteen-minute note with the retry note while the
  search that can run twice runs, in English and Korean, after which the search is stopped
  by leaving the page, and the fifteen-minute note with the retry note on the hand-off of
  that search). The
  desktop estimate is checked by `tests/cost.test.mjs` for both runtimes, including the retry
  note of a search in the browser only. `tests/test_cost_table.py` keeps the browser and desktop
  limits equal and `tests/test_desktop.py` checks that a desktop job stops at its own limit. The advice is checked
  against the sentence derived in the test from the search history the page lists
  (same reply), so the check holds on the real engine and on the test harness alike;
  the harness's fixed history is checked as well when the harness engine is detected.
