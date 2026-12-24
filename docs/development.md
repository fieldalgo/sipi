# Development

[한국어](development.ko.md)

See [product and calculation boundaries](architecture.md) for responsibility
ownership and the proposed order of extracting a headless line library.
The existing package/API remains unchanged.

See [release readiness and checklist](release.md) for the state of the PyPI,
browser and Windows release paths, the version and changelog rules and
`tools/check_release.py`.

See [isolated mesh candidate diagnostics](../tools/mesh_diagnostics/README.md)
for exact-source original/candidate builds, installed payload checks and
cross-platform refinement traces. That diagnostic keeps its historical source manifest and runtime references;
its preparation command does not select the current product dependency.
Original numerical criteria remain unchanged.

SIPI uses externally installed galerkin and meshine packages. For coordinated development,
install their wheels built from the commit in `dependencies.json`, then install this project
with `python -m pip install --no-deps .`. The pinned commit is a development baseline,
not evidence that equivalent packages have been published to PyPI.

Unreleased development commits can share a package version. Record the exact
SIPI commit and wheel SHA-256, plus the dependency artifacts, with numerical
results; a version string alone cannot identify such a build.

Run `PYTHONPATH=src python -m pytest -q tests/sipi` for the source suite (set
`$env:PYTHONPATH="src"` first in PowerShell). Build a wheel and install it in a clean
environment, copy tests outside the checkout and run the same suite there. Include
scikit-rf 2.2.0 for independent network checks and scikit-fem 12.0.2 for
independent finite-element comparisons. Both are test-only dependencies in
`sipi[test]` and explicitly installed by CI. Installing ordinary galerkin wheels
does not install their reference-tool extras. Set `OPENPHYSICS_REQUIRE_CROSSCHECK=1`
to reject missing reference tools instead of skipping those checks.
`integration/test_geometry_adapters.py`
checks the versioned geometry contract with the matching simcase reader; run it explicitly.

`tests/docs/test_examples.py` runs every fenced `python` block of README.md and `docs/`
(English and Korean): the blocks of one page run in order in one namespace, in a fresh
temporary directory, one case per page. Run it with `PYTHONPATH=src python -m pytest -q
tests/docs`; it takes about 50 minutes on one Linux core. A Korean page whose code
matches its English page block for block is not run again. A block that cannot run on
its own (a fragment that uses names prepared elsewhere, a step after a shell command)
is marked on the line just before its fence with
`<!-- example: not run, <reason> -->`, the same in English and Korean. A block whose
field solves take minutes is marked `<!-- example: slow, <reason> -->` instead: it runs, after
the page's other blocks before it, only when `SIPI_SLOW_EXAMPLES=1`, which CI sets only in the
dispatched full validation (the daily run), so pull requests do not pay for it; a later
unmarked block must not use its names. The same module
runs each script of `examples/sipi` as `__main__` in a fresh temporary directory. The
installed-artifact runner copies README.md, `docs/` and `examples/` beside the tests, so in CI the
examples run once per platform against the installed wheels, in the partitioned
installed suite; the source suite (`tests/sipi`) does not collect them.

Do not import `scipy.signal`, `scipy.optimize`, `scipy.integrate`,
`scipy.interpolate`, `scipy.stats` or `scipy.ndimage` at module level in
`src/sipi`; import them inside the function that calls them. `import sipi`
then stays small for the browser engine, which loads it before every first
calculation (`scipy.signal` alone pulls in stats, interpolate, ndimage and
integrate). `tests/sipi/test_import_footprint.py` checks this in a fresh
interpreter. Tests that replace such a function patch the scipy attribute, for
example `monkeypatch.setattr(scipy.signal, 'lsim', fake)`.

`provenance.json` identifies every file in the original extraction snapshot and its
upstream SHA-256. That snapshot preserved the numerical implementation and fixtures;
subsequent commits extend the independent engine. Use the exact commit and wheel
hash to identify later builds, without rewriting the original provenance record.
The extraction did not publish the website, create a Windows EXE or establish new
platform support. Original source history remains at the recorded upstream commit.

## Exact installed-artifact validation

Install `threadpoolctl==3.6.0` for the unshipped numerical-runtime observer and
`pyyaml==6.0.3` for the workflow checks, then run `python -m pytest -q tools/tests` for the
validation tools. They include
`test_json_schemas.py`, which fails until `schemas/` matches
`PYTHONPATH=src python tools/json_schemas.py` (see
[JSON Schemas for saved documents](packages/sipi/json_schemas.md)); regenerate after
adding or changing a saved document version. `test_api_reference.py` fails until the
generated [API reference](packages/sipi/api.md) is current, and `test_api_docstrings.py`
fails when a public name has no docstring or no units for a physical parameter, when a
default its docstring states (`x defaults to 3`, `x (default 3)`) is not the signature's
default, when its docstring names a misspelled parameter or leaves a parameter or field
unnamed, when a public name whose own code raises an exception does not say so, when its
docstring does not name an exception type it lets through from the SIPI functions it calls
(a heuristic that follows calls three levels deep), when a public function has no `Returns:`
paragraph, when a public name is mentioned on no page of `docs/packages/sipi` besides the
generated reference (`WITHOUT_USER_PAGE` lists the reasoned exceptions), or when a
public function appears in no example that `tests/docs` runs, or when a public class neither
appears in such an example nor names one in an `Example:` paragraph; intended
default differences are listed in its `EXCEPTIONS`, and passed-through types no caller can
meet, with the reason, in its `UNREACHABLE`. After installing
exact first-party wheels, run `python tools/check_installed.py --wheels WHEEL_DIRECTORY`.
The directory must contain exactly one wheel each for sipi, galerkin, meshine and
simcase. The last package is used only for geometry contract integration tests.
The runner uses a fresh process outside the checkout, clears PYTHONPATH, checks
import origins and compares installed payload bytes with each wheel. Identical
version numbers alone do not establish that the correct code was tested.
Installer-rewritten RECORD files are excluded; code, metadata, licenses and other
wheel payload files are checked. Extra installed Python modules are rejected.

`.validation/installed.json` records status, failing phase/error, artifact SHA-256,
checked file counts and runtime versions. Previous XML is removed before starting;
a failed launch/audit leaves a failed JSON report, not an old passing XML. A failed
numerical test keeps its fresh failing JUnit report. These checks verify artifact
identity, not the physical accuracy or upstream provenance of an arbitrary wheel;
the existing numerical/reference tests and pinned build remain required.

The current coordinated baseline uses galerkin and meshine 0.0.2 development
wheels. The declared range also retains the earlier 0.1 development line;
neither range nor version proves that an unreleased API is present. Build from
the exact dependency commit and retain wheel hashes. The boundary-panel API
is a shared galerkin capability; changing this pin alone does not select it
for existing SIPI calculations.

SIPI reaches the shared boundary-panel solvers only through the public
`galerkin.panel_electrostatics` module. Its arguments are SI: `box_size` is the
rectangle's (width, height) in m, and conductors are selected with
`ground_indices`, `signal_indices` or `signal_index`. `CrossSection` lengths
are already in m, so SIPI passes the same numbers without conversion, and the
results are the internal solvers' result objects, bit for bit. Saved
shape-panel requests keep their `width` and `height` keys.

Give large parametrized test inputs short explicit `ids`. Pytest puts the node
ID in `PYTEST_CURRENT_TEST`; Windows limits an environment-variable value to
32767 characters. Keep the actual large input and its rejection criterion intact.

## Continuous validation

The full validation runs on manual runs, among them a daily one on `main` (17:41 UTC;
`validate-daily.yml` dispatches it only when `main` moved since the last successful
dispatched run): source and installed-artifact regression in
separate Linux, macOS and Windows jobs, with twenty-four partitions per suite (144 jobs, about
67 runner hours). Pushes to `main` run a smaller set (user decision, 2026-12-05): the Linux
installed suite in full (wheel build, every test and the documentation examples, twenty-four
partitions) and one quick installed check each on macOS and Windows, which runs from the
installed wheels only the units recorded at most 5 s on that platform
(`tools/check_installed.py --quick-seconds 5`, through `tools/pytest_shard.py
--sipi-quick-seconds`; 663 and 644 of 1105 units on macOS and Windows, about 7.5 minutes of recorded time); the
coverage job then requires every Linux installed partition. Ready pull requests run less
still (user decision, 2026-12-23, `decisions/2026-12-23-sipi-pr-fast-tests-main-full.md`):
only the Linux source suite, in eight parts, of the units recorded at most 30 s in
`durations-linux.json`, every unit the table does not record (a new test) and every unit of
the test modules the pull request changes (`tools/pytest_shard.py --sipi-fast-seconds=30
--sipi-changed-files=PATH`, the changed files listed by `git diff --name-only HEAD^1 HEAD` on
the merge commit). With the tables of 2026-12-22 that is 473 of 685 source units (469 recorded
at most 30 s and 4 the table does not record yet), 19,417 of 27,011 cases, about 43 minutes of
recorded time, 4–6 minutes per part. The first such run (pull request #149, run 51514664875)
took 14.5 minutes from start to finish, 8 test jobs and 84 runner minutes, against 32–39
minutes, 27 jobs and about 600 runner minutes for the earlier pull-request set. A pull request builds no wheel and runs no installed
suite, documentation example or macOS and Windows check; its parts install the pinned engine
and SIPI from source. The coverage job requires, with `tools/check_shards.py --fast`, that the
eight parts together ran every case of that subset exactly once; main pushes and manual runs
still need every collected case. A test of more than 30 s is therefore first run on `main`,
after merging, unless its module changed: a failure that only it, the installed suite, the
documentation examples or the macOS and Windows checks show is found by the main push run,
and one that only the full macOS or Windows suites show by the next daily run, up to a day
after merging, and fixed on `main`; run the full matrix on a branch with
`gh workflow run validate.yml --ref <branch>` before merging a platform-sensitive change (paths,
clocks, encodings, binaries, installation). Documentation examples marked `slow` run only
in this full validation; a failure there shows the same way, as a failed daily Validate run on
`main`, and is fixed on `main` likewise. Each
job retains a six-hour limit. Each platform has its own table,
`tools/shards/durations-<linux|darwin|win32>.json` (seconds per unit from the JUnit XML
of complete CI runs on that platform), because the same tests take different times on
each runner. A unit is a whole test module, keeping module fixtures together, except
in the modules the table lists under `split`, whose cases are separate units; only
modules whose expensive cases share no module fixture are split (today the two
harmonic corner-face panel-line modules, six independent 5–14 minute line solves
each). The guard corner-conductor module stays one unit: its module fixture is one 32-panel
field solve, and its refinement test solves the same 32-panel field again and a 48-panel one
(about 1, 1 and 2.5 fixture times, nearly all of the module), so any split recomputes the
fixture and adds time without shortening the unit that holds the refinement test. Recorded units go largest first to the partition with the least recorded time;
a unit missing from the table keeps the stable SHA-256 of its module path (of its node
ID in a split module).
All cases are collected before
selection; a partition does not relax numerical criteria or mark omitted cases
as skipped. It runs for ready pull
requests, main pushes and pushes to the current independent-repository development
branch, so pre-merge validation can run without opening a pull request. Every job
retains the pinned independent references, wheel/sdist build, validation-tool checks
and failure reports (the wheel/sdist build on main pushes and manual runs only). The installed suite includes geometry-contract checks. These
checks do not publish packages, executables or websites.

Validation uploads explicitly allow the hidden `.validation` directory while
restricting artifact paths to `.validation/*.xml`, `.validation/installed.json`
and `.validation/*-shard.json`. Each platform/suite/partition has its own artifact.
Without that option, the upload action excludes
the generated reports even when the tests wrote them successfully. Source
checkouts, wheels and other hidden files are not artifact inputs.

Development branch pushes retain the running validation and keep the newest
pending run. This permits incremental commits to be backed up without
cancelling their in-flight platform evidence. Pull-request updates still
cancel obsolete runs. On `main` a running validation is never cancelled and at most one run
waits, the newest: a later push replaces the waiting one (`queue: single`, user decision,
2026-12-23; until then every waiting main run was kept), so each validated main head is the
newest one when its run starts. A completed older commit
does not establish validation of a newer branch head.

`tools/pytest_shard.py` is an opt-in validation plugin, not a runtime dependency.
The ordinary local pytest and installed-check commands remain unpartitioned.
For an individual source partition, append `-p tools.pytest_shard
--sipi-shard-count=24 --sipi-shard-index=0
--sipi-shard-report=.validation/source-shard.json` to the source command above;
use indices 0 to 23 in separate runs with fresh report paths. The running platform's
table is used unless `--sipi-shard-durations=<linux|darwin|win32>` names another. For the
installed runner, use `--shard-count=24 --shard-index=0`; it copies the plugin and the
durations tables outside the checkout and still audits all four wheels and clears
PYTHONPATH.

The table entries of `tests/docs/test_examples.py` are recorded by CI: about 43, 48 and 54
minutes in all on Linux, macOS and Windows, including the slow examples, the longest page 4.0,
4.1 and 4.5 minutes (the 2026-11-29 tables recorded 37, 47 and 48 minutes; the local estimates
before them summed to 65, 74 and 85). The largest recorded part is 22.7/24.7/30.4 minutes on
Linux/macOS/Windows; a run's parts vary more, because large units vary between runs.

Refresh the tables about once a month, or when the coverage job warns about missing units
(user decision, 2026-12-22; a person runs it, no workflow does). From the repository root,
with `gh` signed in, download several recent completed daily Validate runs (about five), each
with `python tools/refresh_durations.py download --run <id> --dir <empty directory>`, then run
`python tools/refresh_durations.py build --dir <directory> <directory> ...` and open a pull
request with the three changed tables. Large units vary from run to run by up to about half
their time, so one run predicts the next run's partitions poorly. Averaged over several runs
(user decision, 2026-12-23), the longest partition of a run not used for the table came out
1.8 to 3.3 minutes shorter on average. `download` refuses a run without every
`validation-<os>-<source|installed>-<0..23>` artifact unless `--allow-incomplete` is given
(for example when one runner never started). It unpacks only the report files and records
the run, event, branch, commit, date, engine pin and missing artifacts in `run.json`.
`build` reads only those directories. For each platform (`ubuntu-latest` and `linux`,
`macos-15` and `darwin`, `windows-latest` and `win32`) each complete suite of each run is
one `--update` group of `tools/pytest_shard.py`, so a unit's time is the mean over the
suite runs that have it. A suite with a missing partition or a collection error is left out
of that run only, and the table's source line names it. The collected node IDs are the
manifests' `all_nodeids` of the newest run, and the split modules are the current table's.
The same directories give the same tables byte for byte. The same by hand is `python tools/pytest_shard.py
--table <table> --update <os>-source-*/source.xml --update <os>-installed-*/installed.xml
--split <the split modules> --collected collected.txt --source "<run, commit, date, files>"`.
A unit's time is the mean over the runs that have it; cases no longer collected are left
out. Each table records its source and command.
`tools/tests/test_shard_durations.py` checks the format, the deterministic plan, the
balance bound and that no unit exceeds 1.1 times a twenty-fourth of its table.

The manifest (`sipi.pytest-partition/3`) retains every original node ID, its
collection hash, the name and the SHA-256 of the canonical durations table it used, the
selected IDs, completed IDs and exit status. Existing manifests are refused, and missing
or partial execution cannot establish a passing suite. `tools/check_shards.py`
requires all indices, identical original collections, one table named by every
partition (with `--durations-table`, the expected one) and equal to the checkout's,
selections equal to the plan computed from it, exact disjoint coverage
and successful completion of every selected case. The plans of different platforms
differ, but the evidence of each platform and suite must still cover every collected
case exactly once. Its explicit `--collect-only`
mode verifies discovery only and reports `executed: false`.
The workflow's final coverage job checks all six platform/suite groups, each against
its platform's table, and the shared source/installed product collection. A failed or interrupted partition
fails that check even when its other partitions pass. A last step of that job,
`tools/check_shards.py --warn-missing` on the installed manifests of the platforms that ran,
warns without failing about collected units that a durations table does not record: one
GitHub warning per table naming the first ten, the full list in the log and a count per table
in the job summary (user decision, 2026-12-22). Such a unit is still partitioned and covered,
by its path hash, but the quick check on that platform leaves it out; refresh the tables
(below) when the warnings appear. Check names include the
partition index; required-check configuration must be reviewed before integration.
This scheduling change does not fix existing numerical failures, certify a new
platform or guarantee that future test growth fits the time limit.
With three partitions, the largest partition held 4.7 hours of recorded
test time on Linux, and runner speed varied enough that Linux and Windows
jobs exceeded six hours and were cancelled. With eight, the same module
times give at most 2.1 hours per partition. Validate run 45965021952 recorded
854 minutes of Linux source test time in eight hash-assigned partitions of 84 to
148 minutes, and jobs of 72 to 210 minutes across the three platforms. The same
module times balanced over sixteen partitions give 53 minutes each; runner speed
still varies, and a module absent from the table is not balanced, so later growth
must be checked again.

Validate run 46099046636 then took 108 minutes: sixteen parts planned from that Linux table
gave jobs with median/maximum 50/85, 47/104 and 63/108 minutes on Linux, macOS and Windows,
because macOS and Windows times differ from Linux and two panel-line modules of 34 to 84
minutes could not be split. With each platform's own table from that run, the split
modules and the studies moved to the dispatch-only job, the largest recorded part is
45/48/57 minutes with sixteen parts and 30/34/38 minutes with twenty-four (twenty: 36/39/45;
twenty-eight: 25/34/32). Twenty-four is used: the macOS floor is one conductor module of
33.6 minutes whose module fixture is shared, so more parts no longer help there, and the
same test varied up to about 1.5 times between runs. The wall time of a run with
twenty-four parts, and whether all 144 jobs (48 on macOS) start together, are not yet
measured.

The paired surface-conductor and Cannonball refinement tests record
`conductor_refinement` JSON in their JUnit testcase properties before checking
convergence. The record includes the geometry, resolved coarse/fine meshes,
frequency samples, R/internal-L/C0 matrices, separate boundary loss factors,
current integrals and numerical-library versions. It serializes existing results
without extra field solves. Retain failed XML when comparing platforms: a small
flux mismatch does not by itself bound resistance error. The original mesh
fixtures, 5% resistance-change gate and current-return checks remain unchanged.

Browser saved-study checks write `study-N.json` before numerical parity assertions.
Each record preserves the exact input, actual downloaded result and native
reference, including failed rows. Preserve a failing run in its own directory;
reruns use a new directory. These records diagnose differences without changing
the parity gate or accepting a failed runtime.

Manual workflows that check out fieldalgo/openphysics at the pin in `dependencies.json` and
build it are listed in `tools/tests/test_dispatch_workflows.py`. Examples are `Browser drivers`
and `Browser search timing`. Each pull request checks that every listed workflow keeps the
following conditions:
- `workflow_dispatch` is its only trigger;
- every job runs on `main` only;
- `permissions` is `contents: read`;
- it uses no secrets and no cache (every `actions/setup-node` step sets
  `package-manager-cache: false`), and no local action or reusable workflow;
- the other checkout has no persisted credentials and its ref is the output of the pin step,
  whose script is exactly the one in that test.

Action names are compared without regard to case. Add a new workflow of this kind to that list
in the same pull request: the test fails on any workflow whose only trigger is
`workflow_dispatch` and that is in neither that list nor its exemptions (each with a reason; an
exempt workflow checks out no other repository).

The separate `Numerical platform checks` workflow runs a focused installed-wheel
suite on Linux, macOS and Windows when its selected development-branch paths
change. It audits imported payloads against four first-party wheels, records all
built wheel hashes, exact commits/tree and numerical-library versions, then runs
reactive-state limits/original invariants and original conductor convergence
checks. Both groups run even if the first group fails; failures still fail the job.
This focused suite supplements full regression and does not establish release
or executable support.

Set `SIPI_NUMERICAL_MESH_OUTPUT` to a fresh output directory to retain the actual
coarse/fine vacuum meshes used by `tests/sipi/test_crosscheck_conductor_p2.py`.
This opt-in test instrumentation saves nodes, triangles, ordered signal names,
signal node sets and ground nodes in compressed NPZ files, without another mesh
generation. Load with `numpy.load(path, allow_pickle=False)`. For replay, construct
`galerkin.Mesh(nodes, triangles, {})` and pass the saved signal/ground sets to
`sipi.conductor.surface_current_factors`; these snapshots do not contain a
dielectric model. Existing files are never overwritten. JUnit properties contain
the file SHA-256 and the computed boundary quantities. CI uploads the two groups'
original XML, environment JSON and mesh snapshots even when a test fails.

At `8694e70`, the focused installed run passed the same 220 reactive-state
cases on all three platforms. The seven conductor/reference cases passed on
Linux and Windows; macOS retained three original PCB refinement failures.
See the [conductor observations](packages/sipi/conductor.md) for the actual-mesh
replay and its limits. These results describe this selected suite and exact
commit, not the full regression status of later commits.

### Finite-resolution studies (dispatch only)

The corner-face finite-resolution studies solve six complete lines each (base, finer
dielectric mesh, finer panels, both, and two wider outer boxes) and took 6 to 60 minutes per
case on one runner. They are defined only with `SIPI_RESOLUTION_STUDIES=1` and run in the
dispatch-only `resolution-studies` job of the validation workflow (`gh workflow run
validate.yml --ref <branch> -f resolution_studies=true`) on Linux, macOS and Windows. In the
regular partitions each study's base line is solved and must reproduce the values recorded
with the study in `tests/sipi/reference_data/resolution_studies/finite-resolution-studies.json`
within a matrix-relative 1e-9. The mesher may triangulate exact cocircular ties differently by
platform (macOS in the recorded runs), so the record keeps one variant per dielectric mesh
(SHA-256 of nodes and triangles). A mesh equal to a variant must match it within 1e-9; a
mesh matching no variant, such as a new runner image's triangulation, is compared with the
closest variant within a matrix-relative 1e-4, above the largest recorded difference between
the two meshes (2.2e-5) and a hundred times below the 1% study criterion. The JUnit property
`resolution_study_reproduction` records which path was taken. The accuracy and
convergence checks therefore stay in the regular suite as reproduction of the studied
resolution, and the study criteria themselves are unchanged.

| Module | Study test (cases) | Linux CI time | Criterion, checked when the study job runs | Regular partitions |
| --- | --- | --- | --- | --- |
| `test_two_ground_harmonic_three_active_corner_face_resolution` | `test_actual_layered_three_signal_finite_comparisons` [0] | 40.0 min | Six lines, four current solves; every comparison: each R, L_internal, L_external, C, G, C0 entry within 1% of the larger magnitude at every frequency | Base line reproduces the record (1e-9) |
| `test_two_ground_harmonic_guard_corner_face_resolution` | `test_actual_layered_two_signals_and_guard_finite_comparisons` [0] | 39.3 min | Same | Same |
| `test_two_ground_linear_corner_face_resolution` | `test_actual_layered_one_and_two_signal_finite_comparisons` [0], [1] | 5.8, 22.1 min | Same | Same, for both cases |

`tests/sipi/test_resolution_study_record.py` checks, without field solves, that the record
holds an accepted outcome for every case on all three platforms, that every recorded copy is
assigned to a mesh variant, and that the study tests exist only with the gate. After the
study job, regenerate the record from its JUnit XML (or that of a Validate run with the gate)
with `PYTHONPATH=src python
tests/sipi/reference_data/resolution_studies/generate_finite_resolution_studies.py --junit
<platform>/<suite>=<xml> ... --source "<run>"`; the generator also solves each base line
locally and requires it to match the variant of its own mesh.

The durations tables leave out the study cases (`--collected` with the node IDs collected
now); the reproduction tests are recorded with their modules. Computed from the current
tables (`tools/shards/durations-<linux|darwin|win32>.json`, the mean of the daily full
Validate runs of 2026-12-18 to 12-22), the installed suite records about 545, 593 and 730
minutes on Linux, macOS and Windows, a mean of 22.7, 24.7 and 30.4 minutes per partition of
twenty-four. That includes about 12, 11 and 18 minutes of slow documentation examples, which
only the daily run executes; without any documentation examples, which the source suite does
not run, about 502, 545 and 676 minutes. Earlier figures are in the changelog.

Five further heavy tests compared several resolutions or ran a study through another path.
Each was read and decided as below. Times are minutes in Validate run 46099046636 (main
`b2cbb002`), source/installed, on Linux, macOS and Windows.

| Test | What it checks | Time (min) | Decision | Regular suite now |
| --- | --- | --- | --- | --- |
| `test_two_ground_linear_corner_face_line_study.py::test_actual_scalar_sweep_refinement_and_complex_closed_forms` | The actual three-sample sweep at 32 panels per edge; for each sample R, L and C0 again at 64 and 128 panels, consecutive levels within rtol 1%; closed-form characteristic impedance and propagation constant at every level (rtol 1e-12); the row value equals Z0 | 20/35, 22/21, 45/35 | Split. The 64/128-panel refinement is a resolution study: the unchanged test runs only with `SIPI_RESOLUTION_STUDIES=1` | `test_actual_scalar_sweep_closed_forms_and_recorded_base`: the same sweep, closed forms and value check at 32 panels, and reproduction of each sample's R, L, C0 and Z0 recorded with the study (`linear-line-study-base.json`; 86 s locally) |
| `test_two_ground_harmonic_three_active_corner_face_resolution_document.py::test_actual_saved_finite_resolution_receipt` | The recorded three-active study's six lines (same inputs, same 1% criteria) run through `SavedExecutionRequest`; requires a complete, accepted receipt | 39/29, 33/32, 59/51 | Study, run a second time: dispatch-only. The saved path's complete, failed, disagreeing, interrupted, CLI and record behaviour is already checked field-free in the same module | `test_saved_document_runs_the_recorded_study` (field-free): the saved base line is the recorded study's base input, the outer lines, refined panel and budget are the study's; the resolution module reproduces that base line |
| `test_two_ground_harmonic_guard_corner_face_resolution_document.py::test_actual_saved_finite_resolution_receipt` | The same for the guard study | 25/25, 34/37, 46/30 | Same | Same |
| `test_two_ground_harmonic_guard_corner_conductor.py::test_real_physical_faces_and_whole_currents_refine_without_floor[0]` | Physical-face and whole current factors (C0, face and whole parts) at 32 and 48 panels per edge within 1%, and the module's own 32-panel path equal to the shared solve | 9/15, 12/12, 23/18 | Kept: the only check of these modules' current path with real fields (the other tests reuse the shared solve through a stub), and nothing recorded to reproduce | Unchanged. Time review: the 32-panel call repeats the module fixture's solve, but that repetition is the exact shared-solve check; the 48-panel level is the criterion. No reduction without changing what is checked |
| `test_two_ground_harmonic_three_active_corner_conductor.py::test_real_physical_faces_and_whole_currents_refine_without_floor[0]` | The same for three active conductors | 7/10, 30/21, 12/23 | Kept, as above | Unchanged, as above |

The line-study record keeps, per sample, the base level once per dielectric mesh: Linux and
Windows share one mesh, macOS another (R, L and C0 come from the boundary panels and agree
within 1.4e-14 across all six copies). The reproduction takes the same exact (1e-9) and
closest-variant (1e-4) paths as the corner-face studies and writes
`resolution_study_reproduction`. Regenerate it after a study run with `PYTHONPATH=src python
tests/sipi/reference_data/resolution_studies/generate_linear_line_study_base.py --junit
<platform>/<suite>=<xml> ... --source "<run>"`, which also solves the base sweep locally and
requires it to match the variant of its own mesh. The `resolution-studies` job also runs the
two saved-document receipts and the line-study refinement.

## Explicit two-ground development capability

The shared revision in `dependencies.json` supplies the generic two-ground
Laplace boundary capability. SIPI owns the metal laws, dielectric extraction,
[saved line](packages/sipi/two_ground_panel_line.md),
[paired goal](packages/sipi/two_ground_pair_goal_document.md) and
[manufacturing study](packages/sipi/two_ground_pair_study.md).
The current development revision may exist only on a local coordinated branch;
build its package wheels explicitly. Do not assume public CI can fetch it before
the shared branch is available. No existing calculation silently selects this
method. Source/installed tests establish only their stated cases and platform.

## Scalar mesh lengths and dependency identity

The development baseline in `dependencies.json` uses scalar `math.hypot`
lengths in four small-angle lattice operations. This avoids a BLAS
CPU-dispatch reduction difference at those operations. It preserves existing
coordinates, candidate-order contracts, mesh settings and numerical gates.
The two-ground capability remains an external galerkin API; SIPI remains an
independent consumer of individual shared package wheels.

This change does not guarantee identical meshes on every platform, resolve
cocircular triangulation or establish convergence of the original macOS
conductor cases. Revalidate the exact dependency artifacts for each consumer;
selected CPU-path or browser comparisons do not replace full regression or
physical references. Build all shared wheels from the recorded commit and
retain their hashes, including when their version strings have not changed.
The local development commit is not evidence of a published package or an
available remote build. No mesh fixture, runtime reference or numerical
acceptance threshold is regenerated by this dependency update.

## Short-panel arithmetic in the pinned dependency

The coordinated baseline retains accepted unequal-panel logarithmic integrals
exactly. Entries failing the original 32/64-point quadrature check are evaluated
again using local coordinates and must meet the same `1e-12` criterion. This
avoids losing tiny target motion at a large coordinate origin. Existing solver
controls, interpolation orders, panel grading and saved document contracts stay
unchanged. The independent shared checks cover one short/long geometric pair
in both source orders, with 60/80-digit reference integration and geometric
invariants. This arithmetic correction does not qualify new physical models,
arbitrary section accuracy or additional platforms.

## Two-level corner extrapolation for saved documents

From OpenPhysics `12c97b47` the engine's grounded corner solve extrapolates over
three levels by default ((value(n/2) − 18·value(n) + 32·value(2n)) / 15); its
two-level combination 2·value(2n) − value(n) stays available, bit for bit, as
`extrapolation_stages=2`. `sipi.transmission-line/12` and
`sipi.grounded-corner-face-panel-transmission-line/1` were measured with two
levels, so SIPI asks for two explicitly: `extrapolation_stages` is an argument of
`grounded_corner_face_current_factors` and `grounded_corner_conductor_loss_by_face`
(default 2), not a saved panel control, and the documents' results are unchanged
byte for byte. A SIPI build refuses an engine without the argument.

## Ground bands in the pinned dependency

OpenPhysics `ee736650` (pinned before `7175a878`) added the grounded-bottom band solvers
(`solve_grounded_corner_rectangle_ground_bands`, openphysics#665) that
`sipi.grounded-corner-face-panel-transmission-line/3` uses, and optional worker
threads for the corner solves (`OPENPHYSICS_GALERKIN_THREADS`, unset means one
thread). Against the previous pin `12c97b47`, R, L, G and C of
`sipi.transmission-line/12` and `/13` (microstrip, and `/13` coupled pair),
corner face line version 1 (coupled pair) and the constant-panel face line are
byte-identical (SHA-256 of the four arrays), so no saved document or result
changes.

## Two-ground ground bands in the pinned dependency

OpenPhysics `7175a878` (pinned before `4155d576`) added the two-ground band solvers
(`solve_two_ground_rectangle_ground_bands` and
`solve_two_ground_corner_rectangle_ground_bands`, openphysics#677) that version 2
of the two-ground face panel lines uses. Its other galerkin change since
`ee736650` is the wording of a 3D heat balance refusal. Against `ee736650`, R, L,
G and C of the two-ground face panel line version 1 (constant panels), the
two-ground corner face panel line version 1 (single and pair), the bottom-ground
corner face line version 1 (pair) and the constant-panel bottom-ground face line
are byte-identical (SHA-256 of the four arrays), so no saved document or result
changes.

## Layer stack reader in the pinned dependency

The pinned OpenPhysics `38b01574` adds `simcase.stack`, which [`sipi.stack`](packages/sipi/stack.md) calls, and
physmat's copper and aluminum temperature tables, which the stack reads. Its other changes since `668d7a53` are
engine modules SIPI does not call, such as iterative 3D solver paths (GMRES, MINRES) in galerkin and 3D
contact, plasticity and hyperelasticity documents in simcase; meshloom's sources are the same. Against `668d7a53`, nine SIPI results computed with the
same SIPI source are byte-identical (SHA-256 of the arrays, Linux x86_64, Python 3.12.3, one thread):
- C and L of a microstrip and of a coupled microstrip;
- S of the four-layer via, both the via model and `sipi.via_tm0`;
- S of the six-layer stub via and of the board via of the via pages;
- the power loss and the four drops of a power plane.

No saved document or result changes.

## Portable circles in the pinned dependency

The pinned OpenPhysics `51fa5e89` (from `38b01574`) carries openphysics#907: `meshine.Circle` computes
its vertices and the points it projects with integer arithmetic, rounded once and correctly to
binary64, instead of libm's `sin`, `cos` and `hypot`, which differ in the last bit between platforms.
On Windows, a hole's vertex at the angle nearest π/4 moved by one ulp, and the native mesh of a plane
pair with a round hole differed from the Linux and browser meshes. With this pin, the Platform
fingerprint (run 51636341692, on a branch pinned to the fix) gives the same Circle vertices on Linux,
macOS and Windows, and the same plane-pair mesh on Windows as on Linux and in the browser. On Linux,
the fix changes no SIPI mesh. Measured with the engine at `38b01574` and with the fix applied to it,
the plane-pair driver's document, the DC voltage drop guide and three ground-via ring radii give the
same mesh SHA-256 and the same numbers.

The pin also brings everything else on OpenPhysics main since `38b01574` (2101 commits). That includes
meshine refinement changes, among them keeping the final mesh conforming Delaunay through smoothing,
which change SIPI meshes by themselves (same node counts in these cases). Against `38b01574`, with the
same SIPI source (Linux x86_64, Python 3.13.2, NumPy 2.2.5, SciPy 1.14.1, one thread), relative
differences are:
- the coupled coated coplanar pair of the Platform fingerprint (11253 nodes): Z and ε_eff up to
  3.9e-7 with the `stable` and `canonical` orderings;
- the plane-pair driver's document (4472 nodes): the 14 lowest mode eigenvalues up to 1.2e-6, the
  frequencies the engine adds up to 4.6e-8, S up to 1.1e-7 absolute;
- the DC voltage drop guide (3293 nodes): drops and resistances up to 2.7e-7, peak current density
  1.0e-6;
- ground-via ring equivalent radii by FEM (4 and 6 vias, and 1): up to 8.5e-7.

These are mesh-level changes, far below the documented accuracy of each result. Saved documents keep
their schemas; a saved result reproduces within those differences, not byte for byte.

## Modal ports and frequency sweeps in the pinned dependency

OpenPhysics `668d7a53` (the pin before `38b01574`) adds to `galerkin.maxwell3d` the driven solve with caller-supplied
TEM port modes (`solve_modal_ports_3d`, `tangential_face_mass_3d`) and reduced-model frequency sweeps
(`sweep_scattering_3d`), which `sipi.ports3d` can use. Its other changes are engine modules SIPI does not
call. Against `4155d576`, C and L of a microstrip and of a coupled microstrip, and S of the four-layer
via (both the via model and `sipi.via_tm0`), the six-layer stub via and the board via of the via pages
are byte-identical (SHA-256 of the arrays, Linux x86_64, Python 3.13, NumPy 2.5.5, SciPy 1.18.1), so no
saved document or result changes.

## Axisymmetric electromagnetic documents in the pinned dependency

OpenPhysics `4155d576` (pinned before `668d7a53`) adds the simcase document kinds `em.tm0_axisymmetric` and
`em.eddy_current_axisymmetric` (openphysics#719), which `sipi.via_tm0` uses through `simcase.run`
(simcase stays an integration-only dependency, imported when a TM0 via is solved). It also adds
engine modules SIPI does not call and refuses a mesh control whose selector resolves to nothing.
Against `7175a878`, C and L of a microstrip and of a coupled microstrip, and S of the four-layer via,
the six-layer stub via and the board via of the via pages are byte-identical (SHA-256 of the arrays),
so no saved document or result changes.

## Grounded corner solve time in the pinned dependency

The shared revision OpenPhysics `45aaaaf9` (and the pinned `12c97b47`, whose two-level
path is the same code) runs the bottom-ground corner
solve behind version 12's default in 0.55 to 0.65 of its earlier time with
bit-identical results: the two extrapolation levels reuse the smooth image kernels,
the constant half-space quadrature orders share one pass, and residual sums pass
Python floats to `math.fsum`. No SIPI result, document, threshold or reference
changes; the version-12 times in the [default line](packages/sipi/default_line.md)
table are re-measured with it.

## Wall-scaled panel boxes in the pinned dependency

The pinned shared revision no longer refuses a panel conductor cluster nearer
the side/top walls than its extent. Such clusters, in both the bottom-ground
and two-ground solvers, interpolate the wall and plane images on boxes no
wider than each conductor's distance to them, with the same 1e-10 check;
more than 256 boxes is refused before a field solve. Clusters admitted before
give bit-identical results. Panel diagnostics add `smooth_interpolation_boxes`
only when boxes were used. On the near-wall execution line of the tests,
panel C0 differed from an independent P2 volume solution by 4.4e-4 on its
saved 731-node mesh and by 5.8e-5 on the 3076-node default mesh.

## Two-ground interpolation boxes in the pinned dependency

The pinned shared revision repeats a failed one-box interpolation check of the
two-ground panel solver once on plane-scaled boxes, with the same settings and
1e-10 limit. Inputs that passed before give bit-identical results; coupled,
layered and broadside striplines that were refused now solve. SIPI two-ground
current diagnostics add `smooth_interpolation_boxes` and
`single_box_matrix_error` only when that repeat was used, so earlier outputs
keep their keys.

## Units and naming in the pinned dependency

The pinned shared revision merges OpenPhysics main with the units and naming
batch steps L2 and L3 under the existing shared development branch, keeping
every earlier shared commit and SIPI's previous pin as ancestors. SIPI imports
the assembly and solve kernels (`assemble_stiffness`, `assemble_mass`,
`assemble_load`, `solve_dirichlet`, the 3D stiffness and edge matrices) from
`galerkin.kernels`. The IR-drop solve uses the SI argument names and passes
each sink as an inward current density, the exact negation of the previous
outward value. The galerkin capacitance cross-check passes
`relative_permittivity`. Public SIPI calculation names, inputs and results are unchanged; only the
geometry adapter `to_geometry_v1` writes the format 0.3 parts the pinned simcase
reads ([overview](packages/sipi/overview.md)).

With the previous and the new pinned wheels, the 16 example scripts printed
byte-identical output and the test collection kept the same node IDs. The
stored scikit-fem comparison script keeps its recorded hash and runs against
its recorded product commit. This dependency update does not qualify a new
physical model, platform or published package.
