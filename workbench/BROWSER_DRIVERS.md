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
with the operating system, Node, Chrome version and commit. It exits with 1 when any run did
not pass. It reports; it changes no driver, limit or tolerance.

The manual workflow **Browser drivers** (`.github/workflows/browser-drivers.yml`) does the same
on `ubuntu-latest`, `macos-15` and `windows-latest`, in eight parts per operating system, and
uploads one report per part (`browser-drivers-<OS>-<part>`). It runs only when dispatched on
`main` (Actions → Browser drivers → Run workflow, or `gh workflow run browser-drivers.yml
--ref main`), never on push or pull requests, and is not a required check. A result is
recorded for the operating system it ran on only.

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
  all. The server on this runner took more than 30 s to start; why was not checked.
- macOS, 15 Worker runs (`browser`, `extended-forms` ×2, `goal-failure`, the seven
  `material-*-form` drivers, `pair-failure`, `saved-controls` ×2, `study-csv`): the Worker's
  results differ from the reference computed by the macOS arm64 installation beyond the
  drivers' parity tolerances (1e-9 to 1e-10 relative; for example a capacitance entry
  −2.07317e-11 against −2.07310e-11, about 3e-5 relative). The same comparisons pass on the
  Linux and Windows runners. Not investigated further.
- macOS, `saved:native` and `saved:worker`: the first example offered is `rlc`, where the
  driver expects `constant-target`.
- Windows, `record-ui:worker`: the exported record's `sipi-browser-runtime` hash does not match
  the hash the driver computes from the text it reads (`hashlib.sha256(text.encode())`).
- Windows, `browser:worker` (`CDP timeout Page.navigate`), `coated-unbacked:native` (`Failed
  to fetch` on save) and `pair-preview:native` (an assertion at line 110): one run each, not
  repeated.
