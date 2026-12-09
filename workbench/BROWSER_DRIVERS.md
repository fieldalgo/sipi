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

macOS and Windows: not run yet; the first dispatch follows once the workflow is on `main`.
