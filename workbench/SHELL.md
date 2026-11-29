# Application shell

[한국어](SHELL.ko.md)

`ui/sipi.html` is the start of the single SIPI application: one page with module
tabs, one calculation engine and a status bar. The local server serves it at
`/sipi.html` (after the origin in the printed launch URL, before `#token=…`), and
the browser staging copies it with the other pages. `index.html`, `saved.html`
and `pair-preview.html` are unchanged and remain available.

## Modules and routes

| Tab | Route | Content |
|---|---|---|
| 1 Impedance & stackup | `#/impedance` (default) | the differential-pair workspace of `pair-preview.html` |
| 2 Loss & channel | `#/channel` | not available yet |
| 3 Eye & signal quality | `#/eye` | not available yet |
| 4 Power delivery | `#/power` | not available yet |

Routes use the URL fragment, so a static host needs no rewrite rules. A route
names a screen only; inputs are never put in the URL. An unknown route opens
the impedance module. Switching tabs keeps each module's state.

The impedance module reads the markup of `pair-preview.html` and mounts the same
code (`mountPairPreview`), so both pages behave the same except for out-of-date
results (below). The calculation requests, limits and saved files are those
documented in [PAIR_PREVIEW.md](PAIR_PREVIEW.md).

## Engine, progress and results

- The engine chip in the header names the engine that produced the results:
  SIPI version and, in the browser, the engine commit. It opens a panel with the
  shared commit, Pyodide version, asset-manifest SHA-256 and WebAssembly heap
  (browser) or the build information (installed or Windows host). Before the
  first browser calculation the engine is not loaded; **Load the engine now**
  loads it without calculating.
- The status bar shows the loading stage (with verified megabytes), then the
  elapsed calculation time, then the duration of the last calculation, or that
  it failed or was cancelled. Cancelling still stops the Worker (browser) or the
  calculation process (local host); the next browser calculation reloads the engine.
- After an edit, a result stays visible but is marked **Out of date**, struck
  through and dimmed, and cannot be exported or kept as comparison A until it is
  calculated again. The standalone `pair-preview.html` still hides it.

## Width searches on phones

On a constrained device (a phone or tablet-sized touch screen, a browser that
reports at most 4 GB of memory, or a mobile user agent), width searches and
studies are not started. The module reports that the calculation is limited to a
computer, and **Save input for a computer** downloads the search as a saved
document (`sipi-width-search.json`, built by the engine without a field solve).
Open it in the SIPI desktop application or run `sipi run sipi-width-search.json
--output result.json`. Single calculations and conductor loss still run on the
device. The device test is a rule of thumb, not a measurement of free memory.

## Checks

```sh
node --test workbench/tests/jobs.test.mjs
node workbench/tests/shell-browser.mjs STAGED_DIR
```

The browser check covers routing and history, placeholders, loading and
calculation status, the engine identity and manifest hash beside results,
out-of-date marking, a desktop width search, the phone hand-off and its saved
file, a phone calculation, phone layout overflow and absence of remote requests.
