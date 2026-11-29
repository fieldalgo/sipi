# Browser runtime baseline

[한국어](WEB_BASELINE.ko.md)

`tests/web-baseline-browser.mjs` measures a staged browser workspace (the output
of `packaging/browser.py`) in headless Chrome/Chromium. It records timings; it
does not check numerical values, and it is not an acceptance test.

```sh
node workbench/tests/web-baseline-browser.mjs STAGED_DIR OUTPUT.json [--design] [--mobile]
```

Set `CHROME` if Chrome/Chromium is not on `PATH`, and `SIPI_PYTHON` for the
static server's Python. Through the page's own `BrowserTransport`, the script runs:

- `analyze` for the four pair-preview presets;
- the conductor-loss pair of requests for each preset (`document`, then
  `saved-analyze` of a `sipi.transmission-line/8` line at 1, 5 and 10 GHz with
  `modes`), as the preview does;
- with `--design`, one 100 Ω width search on the surface preset and one
  calculation after it;
- a cancellation during a calculation, then one calculation that includes the
  engine reload.

`OUTPUT.json` (`sipi.web-baseline/1`) keeps the manifest SHA-256, engine and
shared commits, Pyodide and browser versions beside every row. Each row has
the wall time and the Worker's `runtime` fields (initialisation, calculation,
WebAssembly heap). `transfers` lists every same-origin path with its request
count and network bytes; `repeated` names paths requested more than once.
`--mobile` sets a 390×844 mobile viewport only.

## Limits of this measurement

- One machine and one browser per record. Firefox, Safari and real phones need
  their own records.
- Chrome's CPU throttling does not apply to dedicated Workers, so it cannot
  stand in for a slow phone; use real devices.
- Timings depend on the staged engine commit; compare records only with the
  same manifest hash.

## First record: runtime only (2026-11-29)

This container had no galerkin/meshine build, so no engine was staged. The
following was measured with Pyodide 0.29.5 and its numpy, scipy and shapely
files, staged as `packaging/browser.py` stages them (Chromium 1243 headless,
4-core 2.3 GHz Xeon, local static server):

| Item | Value |
|---|---|
| Pyodide runtime + numpy/scipy/shapely files | 32,369,355 bytes (gzip -6: 25,301,176) |
| Largest files | scipy wheel 16.4 MB, `pyodide.asm.wasm` 8.6 MB, numpy wheel 2.8 MB, stdlib 2.4 MB |
| SIPI source, zipped | about 0.75 MB (wheel not built here; galerkin/meshine not measured) |
| Load Pyodide | 1.36–1.61 s (3 runs) |
| `loadPackage` numpy/scipy/shapely | 1.94–2.23 s |
| `import numpy, scipy.sparse.linalg, shapely` | 1.07–1.11 s |
| Total before the engine import | 4.43–4.77 s |
| WebAssembly heap after the imports | 90,439,680 bytes |
| CSP `script-src 'self' 'wasm-unsafe-eval'` (no `'unsafe-eval'`) | loads (Chromium only) |

With a plumbing-only stub engine, the script showed that the current Worker
requests every runtime file twice per engine load: once for its SHA-256 check
and again when Pyodide loads it. A cache-permitting server answers the second
request from the HTTP cache; a server that sends `Cache-Control: no-store`
would double the transfer. The static site build removes the second request: the Worker now gives Pyodide the checked bytes ([STATIC_SITE.md](STATIC_SITE.md)). The engine timings (first engine load about 7.5 s,
3.3–3.7 s per loss preset, about 2 min and 1.3 GB for a width search) come
from earlier sessions and are not re-measured here.
