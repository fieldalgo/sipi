# Running every browser driver

[한국어](BROWSER_DRIVERS.ko.md)

The real-browser drivers in `workbench/tests` (every `*-browser.mjs` and `browser.mjs`) each
check one part of the workbench in headless Chrome. `workbench/tests/browser-drivers.json`
lists every driver in the modes its guide documents: the staged browser app, the native
application (`workbench/desktop/main.py`, `python -m sipi gui` or the `sipi gui` command of the
built wheel), its Worker mode against the same staged app, the pair variants, the extended and
layered-surface case sets, the record integrity check and the static site.
`workbench/tests/browser-drivers.test.mjs` keeps that list complete.

`workbench/tests/run-browser-drivers.mjs` runs the list one driver at a time and writes a
report. Run it from the repository root:

```sh
python workbench/packaging/browser.py --engine . --shared <openphysics> \
  --output .validation/sipi-web --allow-engine-ref "$(git rev-parse HEAD)"
python workbench/packaging/static_site.py --staged .validation/sipi-web --output .validation/site
# SIPI_PYTHON: a Python with the built engine and SIPI wheels installed (as in validate.yml);
# SIPI_CONSOLE: that installation's sipi command; CHROME: the browser.
CHROME=<chrome> SIPI_PYTHON=<python> SIPI_CONSOLE=<sipi> \
  node workbench/tests/run-browser-drivers.mjs --staged .validation/sipi-web \
  --site .validation/site --out .validation/browser-drivers [--shard I/N] [--only ID,ID]
```

The runner generates the case files (`extended_form_cases.py`, `layered_surface_cases.py`)
and a separate copy of the stage with `recording.py` altered for the integrity check, gives
each run a fresh output directory and its time limit from the list, stops the whole process
tree when the limit passes, and rewrites the report (default `OUT/report.json`) after every
run: status (passed, failed or timed out), exit code, duration and the tail of the output,
with the operating system, Node, Chrome version and commit. Before the runs it also records,
once, how long the things every driver starts take to start (`environment.startup`: a bare
Python start, `socket.getfqdn('127.0.0.1')`, which `http.server`'s bind calls, `python -m
http.server` and the drivers' own `static_server.py` until each prints its address;
`environment.chrome_launch_s`). After every run it records what is left on the machine
(`left`: TCP sockets by state and the number of Chrome, Python, Node and `sipi` processes; the
same once before the runs in `environment.before_runs`, and the Windows dynamic TCP port range in
`environment.dynamic_tcp_ports`), and the same at the moment a driver first writes a failed
network request (`at_network_failure`, while the driver is still running). Each run also has
`waits`: every `until(...)` wait of the driver (`workbench/tests/waits.mjs`, through
`SIPI_DRIVER_WAITS`) as a line when it starts and one when it ends, with its label, the time in
seconds since the driver started, its limit and, at the end, how long it took and whether it ended
with a value (past 1000 lines, the first and last 500 and the number left out; a wait still going when the run was stopped has only its start
line). A run that did not pass also has `failures`: the `failure.json` files its driver wrote to its
output directory (page status, errors and server log; each up to 20000 characters). These are
records for finding a cause; no wait or limit changes. It exits with 1 when
any run did not pass, and with 2 before any run when the selection names no run (an `--only` id
not in the list, or a `--shard` that is not `I/N` with 0 ≤ I < N). It reports; it changes no driver, limit or tolerance.

The manual workflow **Browser drivers** (`.github/workflows/browser-drivers.yml`) does the same
on `ubuntu-latest`, `macos-15` and `windows-latest`, in eight parts per operating system, and
uploads one report per part (`browser-drivers-<OS>-<part>`). It runs only when dispatched on
`main` (Actions → Browser drivers → Run workflow, or `gh workflow run browser-drivers.yml
--ref main`), never on push or pull requests, and is not a required check. The `runner` input
(`all` by default, or `ubuntu-latest`, `macos-15` or `windows-latest`) runs one operating system
alone, to check a change on the platform that failed. A result is recorded for the operating
system it ran on only.

## Results

Linux, local (2026-12-09, development staging and built wheels of `fedf8424`, the
accessibility change before the eight-part split; openphysics `ee736650`; headless Chrome
158.0.8127.88; Linux x86_64, Xeon 2.10 GHz, 4 vCPUs): all 121 runs passed, none failed or
timed out, in 3.85 h of driver time one after another. The longest were `browser:worker`
623 s, `cost` 575 s, `browser:native` 433 s, `pair-preview:worker` 380 s and `catalog-tools`
346 s. The run took three invocations (the first stopped at a 2-hour limit of the session
after 68 runs; the rest ran with `--only`). The eight parts of the workflow's split would
take 18–42 min each on this machine.

First dispatch, 2026-12-10, `main` `b83ac4ec` (run 48501817265; openphysics `7175a878`, the pin
at that commit; one run of the list per runner, in eight parts of 14–42 min each):

| Runner (image) | Chrome | Passed | Failed | Timed out | Driver time |
|---|---|---|---|---|---|
| `ubuntu-latest` (ubuntu26 20261129.15.1) | 158.0.8127.88 | 121 | 0 | 0 | 2.82 h |
| `windows-latest` (win25-vs2026 20261129.326.1) | 158.0.8127.89 | 117 | 4 | 0 | 3.41 h |
| `macos-15` (macos15 20261130.0572.1, arm64) | 158.0.8127.89 | 92 | 29 | 0 | 3.92 h |

Each result is for the runner it came from. The failures are recorded as they happened; the
causes below are what the output shows, and the drivers, limits and tolerances are unchanged.

- macOS, 12 staged and site drivers (`a11y`, `catalog-tools`, `channel`, `cost`, `eye`, `i18n`,
  `network-comparison`, `power`, `roundtrip`, `roundtrip-run`, `static-site`, `tdr`): `Timed out: server launch` at 30 s. These drivers wait 30 s for
  `python -m http.server` to print its address; the staged drivers that wait 120 s (`catalog`,
  `project-workspace`, `shell`, `worker-protocol`, `web-baseline`) passed, taking 72–149 s in
  all. The server on this runner took more than 30 s to start; why was not checked then (see
  the second dispatch: a 35 s reverse lookup).
- macOS, 15 Worker runs (`browser`, `extended-forms` ×2, `goal-failure`, the seven
  `material-*-form` drivers, `pair-failure`, `saved-controls` ×2, `study-csv`): the Worker's
  results differ from the reference computed by the macOS arm64 installation beyond the
  drivers' parity tolerances (1e-9 to 1e-10 relative; for example a capacitance entry
  −2.07317e-11 against −2.07310e-11, about 3e-5 relative). The same comparisons pass on the
  Linux and Windows runners. Not investigated further.
- macOS, `saved:native` and `saved:worker`: the first example offered is `rlc`, where the
  driver expects `constant-target`. Cause (found after the run): the driver pressed ArrowDown
  on the closed example list, and Chrome on macOS opens the list's menu on the arrow keys
  instead of changing its value (Blink `LayoutThemeMac::PopsMenuByArrowKeys()`; false on other
  platforms). The examples' order is unchanged; the driver now expects that behaviour on macOS.
- Windows, `record-ui:worker`: the exported record's `sipi-browser-runtime` hash does not match
  the hash the driver computes from the text it reads (`hashlib.sha256(text.encode())`). Cause
  (found after the run, reproduced on Linux with a stage whose `runtime-manifest.json` has CRLF
  line ends, as staging writes it on Windows): the record hashes the manifest as served, CRLF
  included, while the driver read it with `read_text()`, which folds CRLF to LF. The record was
  right; the driver now hashes the downloaded bytes.
- Windows, `browser:worker` (`CDP timeout Page.navigate`), `coated-unbacked:native` (`Failed
  to fetch` on save) and `pair-preview:native` (an assertion at line 110): one run each, not
  repeated; not reproduced on Linux, cause not found. The assertion at line 110 now reports the
  page's status text.

Second dispatch, 2026-12-11, `main` `6c0e5eee` (openphysics `7175a878`), one runner each, with the
start-up times and the two driver fixes above:

| Runner (image) | Run | Chrome | Passed | Failed | Timed out | Driver time |
|---|---|---|---|---|---|---|
| `macos-15` (macos15 20261207.0585.1, arm64) | 48795813839 | 158.0.8127.108 | 93 | 28 | 0 | 3.63 h |
| `windows-latest` (win25-vs2026 20261207.335.1) | 48795817879 | 158.0.8127.108 | 120 | 1 | 0 | 3.43 h |

- Start-up times, all eight parts: on macOS `socket.getfqdn('127.0.0.1')` took 35.01–35.05 s and
  `python -m http.server` 35.12–35.22 s to print its address (a bare Python start 0.02–0.08 s);
  on Windows 0.01 s and 0.10–0.17 s. Python's `HTTPServer` names itself with that reverse lookup
  while binding, so on this macOS runner every server start waited 35 s. The same 12 drivers
  timed out at 30 s. Since then the drivers serve the stage with `workbench/tests/static_server.py`
  (the standard handler and output, bound without the lookup), and the native workbench server
  binds without it too; their 30 s waits are unchanged.
- macOS `saved:native` passed; `saved:worker` passed the arrow-key step and failed later on the
  Worker parity comparison, the same difference as the 15 Worker runs above (all 15 failed
  again).
- Windows: `record-ui:worker` and the three one-off failures of the first dispatch passed.
  `unbacked:native` failed once on a save with `Failed to fetch`, the same symptom as
  `coated-unbacked:native` in the first dispatch; cause not found. Drivers now write a failed
  `/api/` request with Chrome's network error to their output.

Third dispatch, 2026-12-11, `main` `a8bcd286` (openphysics `7175a878`), one runner each, with the
static server and the native bind without the lookup:

| Runner (image) | Run | Chrome | Passed | Failed | Timed out | Driver time |
|---|---|---|---|---|---|---|
| `macos-15` (macos15 20261207.0585.1, arm64) | 48836009887 | 158.0.8127.108 | 104 | 17 | 0 | 3.02 h |
| `windows-latest` (win25-vs2026 20261207.335.1) | 48836014067 | 158.0.8127.108 | 116 | 5 | 0 | 3.25 h |

- macOS: `static_server.py` printed its address 0.11–0.22 s after launch in all eight parts
  (`python -m http.server`, still measured for comparison, 35.14–35.25 s). All 12 drivers that
  timed out on the server launch got past it: 11 passed, and `roundtrip-run` now fails on its
  native-against-browser capacitance comparison (`C parity`, `roundtrip-browser.mjs` line 89).
  The other 16 failures are the Worker parity difference (the 15 runs above and `saved:worker`).
  No run that passed before failed.
- Windows: `unbacked:native` passed. Five runs failed that had passed in the second dispatch.
  - `project-history:native`, `buried-coplanar:native` and `pair-preview:native-installed`: the
    page's `/api/job` poll failed with `net::ERR_NO_BUFFER_SPACE` (Windows `WSAENOBUFS`, out of
    socket resources). The page reported it as `Failed to fetch` or the download never came. All
    three came 683–1836 s into their part, after other runs. Cause not found; the runner now
    records the sockets and processes left after each run (above) so that the next dispatch can
    show whether they pile up.
  - `material-correlated-form:native` finished its checks and then failed to remove its Chrome
    profile (`EBUSY … lockfile`): Chrome still held the lock 400 ms after it was stopped, and
    Windows does not unlink an open file. The drivers now retry that removal (Node `maxRetries:
    5`).
  - `material-goal-form:worker` line 71: the driver read whether the form was disabled with a
    separate CDP call after clicking Apply. The page disables it on the click and enables it
    again when two Worker checks finish, which can happen before that call arrives. The driver
    now reads the state in the same call as the click; the assertion is the same.

Worker parity on macOS (cause below, in Known platform mesh difference): the native result of the case
`coupled_coated_grounded_coplanar` computed on Linux is bit for bit the value the Worker gives on
macOS (`z_even` 70.19611176008112). The macOS native reference (70.20293390290016) is the one that
differs. Earlier mesh studies (`tools/mesh_diagnostics`) saw macOS native meshes diverge through
Delaunay ties and one-ULP length differences. On Linux, forcing meshine's `candidate_order:
"canonical"` alone moves this value by about 4e-5 relative. The manual workflow **Platform
fingerprint** (`.github/workflows/platform-fingerprint.yml`, `workbench/tests/platform_fingerprint.py`)
records on each runner, as exact binary values:
- library versions;
- math and NumPy results on fixed inputs;
- the meshes and line results of that case, as shipped and with each tie-ordering option.
- for the same case with the `stable` option, every internal step of `meshine.generate`
  (`workbench/tests/meshine_probe.py`): Delaunay, triangle data, target sizes, classification,
  encroachment, neighbour queries, candidate separation and smoothing, with the SHA-256 of each
  input and output and the arrays themselves. The first step whose inputs agree and outputs differ
  between two runners is where their meshes part. meshine itself is unchanged.
- with the `probe_templates` input, the same steps for chosen catalog templates (space-separated
  names; `NAME:refined` for the refined mesh without the point limit, hashes only), built as
  `tools/point_limit/measure.py` builds them; the name `ir_drop_guide` records the copper plane of
  the DC voltage drop guide instead (default mesh only).
- the round hole of the `plane-pair` driver's document (`workbench/tests/plane_pair_probe.json`):
  the vertices `meshine.Circle` builds from `np.cos` and `np.sin`, its projection of the chord
  midpoints onto the circle, and the meshes of that document (node coordinates and hashes) with its
  lowest mode eigenvalues.
- with the `parity_fixtures` input, the native fixtures of the Worker parity drivers
  (`workbench/tests/parity_fingerprint.py`): each fixture script, run unchanged as its driver runs
  it, with every mesh in call order (node and triangle counts and a hash) and a hash of the
  script's output with every number as `float.hex`. Where a driver fails on one runner, comparing
  the files shows whether its meshes already differ or only its results.

The records are for comparing runners. The parity tolerances and references are unchanged.

Fourth dispatch, 2026-12-11, `main` `8204b817`, `windows-latest` (win25-vs2026 20261207.335.1,
run 48858380980): 119 passed, 2 failed, none timed out, 3.23 h.

- `material-correlated-form:native` passed with no `EBUSY`. It had failed once before, so this
  is weak evidence for the retry.
- `material-goal-form:worker` failed before the Apply step, on `CDP timeout Page.navigate`. This
  is the same symptom as `browser:worker` in the first dispatch.
- `polygon:native` failed on `net::ERR_NO_BUFFER_SPACE` (`Failed to fetch`). The three runs that
  failed this way in the third dispatch passed.
- The after-run record rules out a pile-up:
  - `TIME_WAIT` peaked at about 400 of the 16384 dynamic ports;
  - no Chrome or Python process was left after any run;
  - `ESTABLISHED` stayed at 10–12.

Windows `net::ERR_NO_BUFFER_SPACE` and `CDP timeout Page.navigate`: cause unknown. They are
intermittent: 1–3 runs per dispatch, a different driver each time. Sockets do not pile up from run
to run. They are not investigated further; the runner keeps the record taken at the moment of the
failure (`at_network_failure`). Verdicts and limits are unchanged.

## Known platform mesh difference (macOS native)

The **Platform fingerprint** run 48918798557 (`main` `f5553b76`; Python 3.13.17, NumPy 2.5.5 and
SciPy 1.18.1 on all three runners) found the cause of the macOS Worker parity difference above.
With the shipped ordering (`candidate_order="stable"`), Linux and Windows build the same mesh for
`coupled_coated_grounded_coplanar`, bit for bit (11253 nodes, `z_even` 70.19611176008112), although
some Windows math results differ from Linux by one ULP. macOS arm64 native resolves a Delaunay tie
differently and builds another mesh (11252 nodes; coordinates first differ at index 1290), giving
`z_even` 70.20293390290016, 9.7e-5 relative. The Worker on macOS gives the Linux value. Neither
mesh is physically more correct; the parity drivers assume that both sides mesh alike.

With `candidate_order="canonical"` all three runners build the same mesh (11264 nodes, `z_even`
70.19914087368778). A local Linux measurement of switching the product to it (preserved, not
merged, on branch `measure/canonical-candidate-order`) found:
- 8 tests changing verdict with tolerances unchanged: 6 cross a 5 % mesh-convergence gate (two
  tests, and four tests sharing one fixture), one refusal case is solved instead of refused, and
  one test asserts the `stable` contract;
- `generate` taking 1.2–4.9 times as long, depending on the call site;
- the accuracy-estimate factors still meeting their registered criteria.

The product keeps `stable`. On macOS, 17 drivers fail and stay visible as failures: the 16 Worker
parity runs and `roundtrip-run` (`C parity`), all from this difference (see below); `irdrop`,
`irdrop-stack` and `plane-pair`, below, fail there too, 20 drivers in all, `irdrop-stack` by
inference. Verdicts,
tolerances and references are unchanged. Further work on the ordering belongs to the meshing
engine (OpenPhysics).

The Platform fingerprint run 51705672538 (`main` `c8eb4c09`, `parity_fixtures: true`; NumPy 2.5.5
and SciPy 1.18.1 on all three runners) ran the fixture scripts of the 16 Worker parity drivers
natively and recorded each mesh and each output. All 162 meshes of the 15 scripts differ on macOS
from Linux, 159 of them already in the number of nodes or triangles, and each script differs from
its first mesh on. In the traced case the first step whose inputs agree and whose outputs differ is
the Delaunay call: the same points give other triangles. Delaunay uses only additions,
multiplications and comparisons, so this is the tie choice described above, not a math-library
difference. Windows builds all 162 meshes bit for bit as Linux does, although 24 of its math and
BLAS functions give other last digits; 9 of the scripts' outputs differ from Linux in their last
digits, within the drivers' 1e-10 relative tolerance. The Worker differences on macOS are of the
size of a mesh difference (1.7e-5 relative in `browser:worker`, Browser drivers run 51656682997). `roundtrip-run` is traced by
inference: its fixture is built in the browser, so the probe cannot run it, but the same template
is meshed natively by `sipi run`. Making the native mesh the same on every platform needs a change
in the mesher; until then these 16 drivers and `roundtrip-run` are known failures on macOS.

DC voltage drop (`irdrop`, added 2026-12-24) is a known difference (macOS native mesh, Qhull
near-tie of a circle pad's vertices; first divergence at Delaunay call 0, run 51570484317). In the Browser drivers run 51557315598 (`main` `d25bd92d`), the browser receipt of the
guide's plane and the native `sipi run` receipt agree on Linux and Windows (34,614 numbers, largest
relative difference 4.5e-12 and 4.1e-12). On macOS the comparison covers 34,599 numbers: the macOS
native mesh has another number of nodes or triangles, and the triangle order differs from element 8
on. The Platform fingerprint run 51570484317 (`main` `16d2c6d0`, `probe_templates="ir_drop_guide"`;
NumPy 2.5.5 and SciPy 1.18.1 on all three runners) shows where. The first call whose inputs agree
and whose outputs differ is Delaunay call 0 on macOS. The 104 input points are bit for bit the
same, but 30 of the 202 triangles differ: inside the 32-gon of the `mem` pad (centre (50, 8) mm,
radius 1.5 mm) Linux fans from one vertex and macOS from its neighbour. These 32 points lie on one
circle only to 1.2e-14 relative, so the tie is near, not exact. Qhull treats such near-ties as ties
on every runner, so its output holds 43–44 edges that are not exactly Delaunay. The exact tie of
the rectangular slot's four corners is resolved alike on all three. The macOS mesh has 3292 nodes
against 3293, and the drops differ by 9e-7 and 1.4e-6 relative. Windows keeps the Linux topology in
every Delaunay call. From call 14 on, the last digits of some angles, and later of circumcentres and
centroids, differ, so the nodes move by about one unit in the last place. Its drops agree within
8e-15. The driver keeps failing on macOS; the comparison and its tolerance are unchanged.

The bare plane network driver (`plane-pair`) is a known difference on macOS too, from the same Delaunay
tie choice. In the Browser drivers run 52046772656 (`main` `af5f140c`) it fails on macOS only: the
macOS native mesh of its document has 4466 nodes and 8737 triangles, the browser mesh 4472 and 8749,
the Linux native mesh byte for byte. The mode eigenvalues then differ by up to 2.3e-5 relative and S
at the 25 given frequencies by up to 5.6e-5 relative (2.4e-7 absolute), and the two resonance seeds by
4.8e-7 and 1.2e-7 relative. The Platform fingerprint run 51705672538 already recorded this macOS mesh
(4466 nodes). A trace of every Delaunay call of the document's native mesh on the three runners
(OpenPhysics measurement run 52058141452, engine at the pin plus a measurement branch; SIPI `abb70736`)
shows where: the first call, Delaunay call 0, gets bit-identical input points on macOS and Linux and
returns another set of triangles. The size targets of that first round differ from Linux in their last
digits on macOS and on Windows, but Windows keeps the Linux topology in every call and builds the Linux
mesh. The driver keeps failing on macOS; the comparison and its tolerance are unchanged.

The multilayer DC voltage drop driver (`irdrop-stack`, added 2026-12-31) fails on macOS in the Browser
drivers run 52956417893 (`main` `38084906`). Its comparison covers 351,959 numbers there against
352,311 on Linux, where the browser and native receipts agree within 2.8e-12 relative. That is the
symptom of `irdrop`: the macOS native mesh has another number of nodes or triangles. The meshes were not
compared directly, so the shared cause, the Delaunay tie choice on the circle pads, is inferred, not
traced. The driver keeps failing on macOS; the comparison and its tolerance are unchanged.

## Resolved platform mesh difference (Windows native, plane pair)

**Resolved** from the engine pin OpenPhysics `51fa5e89` (openphysics#907). `meshine.Circle` now computes
its vertices and projections with integer arithmetic, rounded once and correctly to binary64, instead of
libm's `sin`, `cos` and `hypot`. On Windows, libm's `sin` of the vertex angle nearest π/4 was one ulp
above Linux's, so vertex 4 of the hole, mesh node 20, moved by one ulp and the meshes parted from that
node on (Platform fingerprint run 51623547249). With the fix, the Platform fingerprint run 51636341692
(a branch pinned to the fix, not merged) gives the same Circle vertices on Linux, macOS and Windows.
Windows native then builds the Linux plane-pair mesh, byte for byte (`d6b9e6d2…`, `1791b3b1…`), as the
browser does. The driver passes on Windows from this pin (Browser drivers run 52044780265, `main`
`abb70736`). The record below is kept as it was found.

The bare plane network driver (`plane-pair`, added 2026-12-24) fails on Windows only. On Windows,
the native mesh of its document (the example plane pair with every port open, a 25-point sweep and
the round hole at (75, 20) mm, radius 5 mm, 32 segments, a `meshine.Circle`) differs from the mesh
on Linux and in the browser:
- the node and triangle counts are the same (4472, 8749), but the hashes differ: Windows native
  `0a7aefed…` and `c725a259…`, the browser `8fa1a93c…` and `1791b3b1…`, which is also the Linux
  native mesh, byte for byte (Browser drivers run 51597160140, `main` `74a8b015`);
- the lowest 14 mode eigenvalues then differ by up to 9.3e-6 relative, S at the 25 given
  frequencies by up to 2.0e-5 relative (1.6e-7 absolute), and the two resonance seeds the engine
  adds by 9.3e-7 and 4.2e-7 relative, so the frequency grids differ.

The difference is in the mesh (meshine, OpenPhysics), not in the mode solve or the seed
positions. The circle's vertices come from `np.cos` and `np.sin` and its refined nodes are projected
onto it, and Windows has given last-digit differences there before (`irdrop` above), so the circle is
the likely place where the meshes part; the Platform fingerprint record of the circle shows where.
The pre-registered criterion of the driver (web against native within 1e-9 relative or 1e-12
absolute) is not met on Windows and stays as it is; Linux meets it. The driver keeps failing on
Windows until the mesh is the same there.
