# Static site build

[한국어](STATIC_SITE.ko.md)

`packaging/static_site.py` lays out a staged browser workspace (the output of
`packaging/browser.py`) as a versioned static site. It writes a directory only:
it does not upload, configure a host, register a domain or send telemetry.

```sh
python workbench/packaging/browser.py --engine ENGINE --shared SHARED --output .validation/web
python workbench/packaging/static_site.py --staged .validation/web --output .validation/site
node workbench/tests/static-site-browser.mjs .validation/site
```

`browser.py` stages only a clean engine checkout at `packaging/engine-ref.txt`. To
stage a branch head for development tests, name its full commit explicitly:
`--allow-engine-ref <40-character sha>`; the manifest then records
`engine_ref: {pinned, staged}` and the status "development staging: engine commit
differs from engine-ref.txt", and the default behaviour is unchanged. Wheels are
built with the running Python's setuptools, which must be 77 or newer for the
PEP 639 license fields in `pyproject.toml` (for example a virtual environment
with `pip install 'setuptools>=77'`); an older one stops staging with that message.

| Path | Content | Cache |
|---|---|---|
| `index.html` | forwards to the current app, keeping the `#/route` | `no-cache` |
| `app/<app-id>/` | pages, scripts, styles, `worker.js`, notices | immutable |
| `engine/<engine-id>/` | `runtime-manifest.json` and exactly the files it lists | immutable |
| `docs/` (with `--docs`) | complete English and Korean documentation, search and local assets | `no-cache` |
| `headers.json` | intended response headers per path | — |
| `THIRD-PARTY.json` | bundled third-party files, sources, SHA-256, review state | — |
| `build-report.json` | app and engine identities, manifest SHA-256, CSP, sizes | — |

`<app-id>` is derived from the app files; `<engine-id>` is the first 12
characters of the engine commit and the Pyodide version. A new app build that
keeps the engine reuses the same engine directory, so returning visitors do not
download the engine again. To publish, merge a new build into the existing tree
and replace only `index.html`; keep earlier `app/` and `engine/` directories
while open pages may still use them.

## Documentation under /docs/

Build the reviewed SIPI documentation with `python tools/build_docs.py`, then
pass the complete bilingual HTML directory to the static-site packager:

```sh
python workbench/packaging/static_site.py --staged .validation/web --docs _build/docs/html --output .validation/site-with-docs
```

The result serves English at `/docs/` and Korean at `/docs/ko/`. It copies the
HTML, search indexes, local assets and license notices unchanged; `.buildinfo`,
doctrees, raw source copies and hidden build files are excluded. Without
`--docs`, the existing app-only output remains unchanged.

The input must be a complete build from `tools/build_docs.py`: its
`build-info.json` needs the full source commit, both languages and the page count.
The documentation source commit must equal the staged manifest's SIPI
`engine_commit`; a mismatch is refused before site files are written.
The packager checks the language entries, search files, local assets, page count
and every local HTML link and heading before writing the site. Symlinks and
links outside the documentation tree are rejected. External source links remain
at the revision recorded by the documentation build.

`build-report.json` adds a `docs` record with the documentation source commit,
receipt and file-tree hashes, page and file counts, and byte size. The engine
commit remains a separate field. Stage the app and build the documentation from
the same reviewed SIPI revision before publication. The app ID, engine ID,
manifest pins, integrity
attributes and runtime redistribution review are unchanged.

Replace the entire deployed `docs/` directory when updating it, so removed
pages do not remain available. Documentation paths revalidate (`no-cache`);
the app and Worker Content-Security-Policy headers retain their existing path
scope. This option prepares a deployable directory; it does not upload it or
complete the browser runtime's redistribution review. GitHub Pages documentation
publishing is a separate workflow; see [documentation](../docs/documentation.md).

## Integrity

- Every page pins the SHA-256 of its engine manifest
  (`<meta name="sipi-runtime-manifest">`) and names the engine directory
  (`<meta name="sipi-engine-base">`). The Worker refuses a manifest with another
  hash before fetching anything it lists, and checks every listed file against
  its SHA-256 and size.
- The Worker fetches each listed file once. Pyodide receives exactly those
  checked bytes: `pyodide.js` and `pyodide.asm.js` run from them, and the
  WebAssembly module, standard library, lock file and packages are served from
  memory. Any other engine request inside the Worker is refused. A file changed
  on the server after the check can no longer be loaded.
- Page scripts and styles carry Subresource Integrity (`sha384`). An import map
  adds integrity for the modules they import, where the browser supports it.

## Content-Security-Policy

Pages carry a meta tag; `headers.json` repeats it for hosts that set headers:
`default-src 'self'; script-src 'self' 'sha256-…' 'wasm-unsafe-eval';
style-src 'self'; img-src 'self' data: blob:; connect-src 'self' blob:;
worker-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'`.
The hash allows only the import map. No `'unsafe-eval'` or `'unsafe-inline'`
is needed in Chromium; other browsers are not yet checked. A meta policy does
not reach the Worker; a host that sets headers should give `worker.js` the
policy in `headers.json`, which also allows the Worker's own `blob:` scripts.

## Third-party files

`THIRD-PARTY.json` lists every bundled engine file with its source and hash,
the Pyodide packages and the notices file. It copies the
`redistribution_review` recorded by `browser.py` unchanged; this build never
marks third-party files as reviewed itself. `browser.py` writes the internal
review text (not a legal review) only when the staged third-party files, native
file lists, supplemental notices and first-party NOTICE texts match the digest
recorded in `packaging/redistribution_review.py`; any other bundle gets
`incomplete; internal validation only`. The manifest's
`redistribution_review_digest` is the digest that bundle gave.

Not included yet: an offline Service Worker, measurements in Firefox, Safari and
on phones, and any deployment.
