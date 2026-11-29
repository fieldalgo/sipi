# Browser engine bundle size: investigation

[한국어](README.ko.md)

This directory holds an investigation, not a product change. No page, Worker,
staging script or engine module is modified. The scripts measure what the
browser engine imports and calls, build reduced *measurement* copies of the
scipy wheel and an import-deferred *measurement* copy of `sipi`, and compare
load time, transfer size and results.

Inputs: this branch at `bb3709a` (engine source and adapter), openphysics
`96aad05f` (galerkin, meshine), staged Pyodide 0.29.5 with numpy 2.2.5,
scipy 1.14.1 and shapely 2.0.7. Native comparisons used Python 3.13 with
scipy 1.18.1. Load timings come from Pyodide under Node 22 on Linux (4 CPUs,
local files, no network), the median of three runs.

## Where the bytes are

| File | Bytes | gzip -9 | brotli 11 |
| --- | ---: | ---: | ---: |
| scipy wheel | 16.43 MB | 16.21 | 16.16 |
| pyodide.asm.wasm | 8.65 MB | 2.82 | 2.12 |
| numpy wheel | 2.82 MB | 2.79 | 2.78 |
| python_stdlib.zip | 2.42 MB | 2.38 | 2.37 |
| pyodide.asm.js | 1.07 MB | 0.22 | 0.18 |
| sipi, galerkin, meshine, array-api-compat wheels | 1.36 MB | 1.32 | 1.31 |
| shapely wheel | 0.83 MB | 0.83 | 0.83 |
| other (pyodide.js, lock file) | 0.14 MB | 0.04 | 0.03 |
| **Total** | **33.73 MB** | **26.61** | **25.78** |

Inside the scipy wheel (compressed): special 2.96 MB, the bundled OpenBLAS
(`scipy.libs`) 2.14, misc 1.91 (sample images), stats 1.84, optimize 1.29,
sparse 1.23, spatial 1.15, linalg 1.13, interpolate 0.53, io 0.51,
signal 0.42; `tests/` directories add up to 2.35 MB.

## What the engine imports and calls

`trace_imports.py` runs the Worker's import line and then the adapter actions
the web pages use: `catalog`, `catalog-analyze` for every one of the 72
registered templates with the catalog's starting values, `analyze`,
`template-document`, `network`, `study`, a conductor-loss `saved-analyze`
(`sipi.transmission-line/8` with the `modes` diagnostic) and a 100-ohm width
search (`design`).

- **Import.** In Pyodide, `import sipi` loads 668 numpy/scipy/shapely modules,
  including all of `scipy.stats`, `signal`, `interpolate`, `ndimage`,
  `integrate` and `optimize`. No action imports anything more afterwards
  (native: 80 of 80 steps, none imported a new module).
- **Why.** Sixteen time-domain startup modules import `scipy.signal.lsim` at
  module level, and `scipy.signal` alone imports stats, interpolate, ndimage
  and integrate. Eight modules import `scipy.optimize` functions at module level.
  galerkin and meshine import `scipy.special`, `scipy.spatial` and
  `scipy.constants` at module level.
- **Calls.** With a profiler over all 80 native steps, the actions called only
  `scipy.linalg`, `scipy.sparse` (including `csgraph` and SuperLU) and
  `scipy.optimize.linear_sum_assignment` (only the loss `modes` diagnostic).
  `lsim` was never called. The profiler does not see calls to ufuncs
  (`scipy.special`) or class construction (`cKDTree`), so those packages are
  treated as needed.
- **shapely.** It is imported by `import sipi` (`sipi/polygons.py`). Building
  the document of 18 of the 72 templates (all conformal-coated ones) calls
  shapely; a rectangular pair analysis calls it 0 times. Polygon import
  (`sipi.cross-section/3`) also depends on it.

## Options measured

Values: every quick step (three coated templates, pair analyze, document,
network, study, loss) gave a byte-identical result hash with each variant.
The full run (80 steps: all 72 templates, analyze, document, network, study,
loss and the 100-ohm search) in Pyodide gave byte-identical result hashes for
(a2) and for (b) + core + optimize/fft, against the current build.

| Variant | scipy wheel | Load to engine ready (Node) | Heap after import | Results |
| --- | ---: | ---: | ---: | --- |
| Current | 16.43 MB | 7.50 s (scipy 2.69 + import 3.10) | 109 MB | reference |
| (a1) drop `tests/` and unimported subpackages | 11.49 MB | 7.40 s | 109 MB | identical |
| (a2) keep only imported files | 10.80 MB | 7.16 s | 109 MB | identical |
| (b) deferred imports in sipi, unchanged scipy | 16.43 MB | 6.45 s (import 1.97) | 90 MB | identical |
| (b) + core wheel (imported files only) | 5.91 MB | 4.55 s (scipy 1.01 + import 1.94) | 75 MB | identical; loss needs the chunk below |
| (b) + core + optimize/fft chunk | 7.50 MB | — | — | identical, including loss |

"Load to engine ready" is runtime start + numpy/shapely + scipy package load +
the Worker's imports, from local files. It excludes download time, the
Worker's SHA-256 checks and wheel unpacking of the first-party wheels.

**(a) Reduced scipy wheel.** Saves 4.9–5.6 MB with no source change, but little
load time, because the large compiled modules are still imported. The wheel is
then a modified scipy build (BSD-3-Clause) rather than Pyodide's unmodified
package. It has to be loaded by URL with its own hash in the runtime manifest,
not through Pyodide's lock file. A code path that needs a removed file fails
with `ModuleNotFoundError`; values cannot silently change. Each engine update
needs the trace rerun, ideally as a CI check.

**(b) Deferred imports.** The prototype (`lazy_patch.py`) replaced 30 module-level
`from scipy.{signal,optimize,integrate,special,spatial} import …` lines in sipi
with functions that import on first call. Then `import sipi` needs only
`linalg`, `sparse`, `special`, `spatial` and `constants`. `optimize` and `fft`
load only for the loss `modes` diagnostic. This is the only option that also
shortens start-up (7.5 → 4.5 s with the core wheel, about 40%). A real change
would edit those sipi modules directly; the wrapper only supports calls, not
`isinstance` or attribute use. galerkin and meshine stay as they are. Pages
then need either the 7.50 MB wheel, or a 5.91 MB core plus a 1.59 MB chunk
that the Worker unpacks before a loss calculation; the second is not built.

**(c) shapely.** The wheel is 0.83 MB (0.65 MB of it GEOS), about 3% of the
transfer. Removing it would drop the 18 conformal-coated templates and polygon
import, or require loading it on demand. Facts only; the redistribution review
is handled separately.

**(d) Compression and caching.** The wheels and `python_stdlib.zip` are
already deflate-compressed, so HTTP gzip or brotli saves about 1% on them. Most
of the HTTP gain is `pyodide.asm.wasm` (8.65 → 2.12 MB brotli, 2.82 MB gzip)
and `pyodide.asm.js` (1.07 → 0.18 MB); the host must send these with
`Content-Encoding`, and `headers.json` does not say so yet. Repacking wheels
uncompressed (`ZIP_STORED`) and letting brotli compress them gives 18.3 MB for
the whole set (scipy 11.31 MB). With the (b) core wheel the set is about
10.4 MB (11.4 MB with the loss chunk). Repacking only pays off if the host
always applies brotli: uncompressed, the stored scipy wheel is 52 MB.
`static_site.py` already marks `engine/<id>/` immutable, so repeat visits read
from the HTTP cache until the engine changes. The Worker still hashes every
file on each load.

## Recommendation

1. Serve `pyodide.asm.wasm` and `pyodide.asm.js` with brotli (or gzip):
   about −6.5 MB of transfer with no code change. Add it to the host notes.
2. Defer the scipy imports in sipi that the web actions never call (`lsim`
   in the 16 startup modules first, then `optimize`, `integrate` and the
   sipi-only `special`/`spatial` uses). This is a small source change in the
   engine. It shortens start-up even with the unchanged scipy wheel, and it is
   what makes a much smaller wheel possible.
3. Afterwards, build a reduced scipy wheel from the Pyodide trace (core plus
   optimize/fft, 7.50 MB, one file), with the trace as a CI check.
4. Decide on stored wheels with brotli only with a host that guarantees
   brotli.
5. Keep shapely.

## Not verified

- Chromium end to end with a reduced wheel. Only Pyodide under Node was run;
  the Worker's `loadPackage` call and manifest would need changes.
- Download times over real networks, other browsers, phones.
- Whether `unpackArchive` loads the shared libraries of a scipy chunk;
  the prototype used `loadPackage` with a file path.
- The (a1) and (b)-core variants were compared on the quick steps only.
- Native-profiler blind spots (ufuncs, class construction) are covered only
  by keeping the packages that galerkin and meshine import.

## Reproduce

```sh
python workbench/bundle-study/wheel_sizes.py STAGED/runtime/scipy-*.whl
python workbench/bundle-study/compression.py STAGED/runtime/* STAGED/wheels/*   # needs brotli
PYTHONPATH=src:workbench/desktop python workbench/bundle-study/trace_imports.py --calls > native.json
node workbench/bundle-study/pyodide_trace.mjs STAGED/runtime WHEELS --out pyodide.json [--quick | --load-only] [--scipy REDUCED.whl]
python workbench/bundle-study/reduce_wheel.py SCIPY.whl OUT/SCIPY.whl --mode strip|imported --trace pyodide.json
python workbench/bundle-study/lazy_patch.py src/sipi COPY/src/sipi
```

`WHEELS` holds the sipi, galerkin, meshine and array-api-compat wheels
(`browser.py` stages them). The reduced wheels keep scipy's file name and
are measurement files, not distributable builds.
