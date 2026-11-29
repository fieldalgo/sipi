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
| `headers.json` | intended response headers per path | — |
| `THIRD-PARTY.json` | bundled third-party files, sources, SHA-256, review state | — |
| `build-report.json` | app and engine identities, manifest SHA-256, CSP, sizes | — |

`<app-id>` is derived from the app files; `<engine-id>` is the first 12
characters of the engine commit and the Pyodide version. A new app build that
keeps the engine reuses the same engine directory, so returning visitors do not
download the engine again. To publish, merge a new build into the existing tree
and replace only `index.html`; keep earlier `app/` and `engine/` directories
while open pages may still use them.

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
marks third-party files as reviewed. Public hosting waits for that review.

Not included yet: an offline Service Worker, measurements in Firefox, Safari and
on phones, and any deployment.
