# File round trips between the web app and the command line

[한국어](ROUNDTRIP.ko.md)

The web app writes only engine file formats, so its files open in the installed
package, the Windows application and `sipi`, and the other way round. These
checks keep it that way.

| Check | Needs | Time | Covers |
|---|---|---|---|
| `python -m pytest -q workbench/tests/test_roundtrip.py` | SIPI importable | ~2 s | each web file (guided pair v1/v2, catalog design, width search, study, model line, cascade, project) is accepted by `sipi validate`; adapter files are already the canonical bytes; the adapter reopens the CLI output unchanged; a CLI receipt for a Touchstone cascade opens consistently and matches the network view |
| `python -m pytest -q workbench/tests/test_roundtrip_run.py -m "not slow"` | field solver | ~5 s | `sipi run` on a v1/v2 section and a model line gives the adapter's results (1e-6 relative; S within 1e-7) and a consistent receipt |
| `… test_roundtrip_run.py -m slow` | field solver | ~2 min | `sipi run` on the saved width search finds the adapter's width and impedances |
| `node workbench/tests/roundtrip-browser.mjs STAGED_DIR` | staged workspace, Chrome | ~1 min | files saved by the browser engine equal `sipi validate` output byte for byte (the model line equals the browser engine's own canonical form) |
| `… roundtrip-browser.mjs STAGED_DIR --run` | as above, field solver | +~1 min | `sipi run` results agree with the browser's calculations within the native/Worker parity criteria |

`sipi.project/1` is not a `sipi validate` input; project checks reopen the
project and validate every design's input. Receipts identify their request,
not the engine build that ran them, so the web shows its own engine beside an
opened receipt rather than claiming a match. Engine identities appear with
results in the app (engine chip) and in exported calculation records.

Set `SIPI_CLI` when the CLI is not `python -m sipi` (for example an installed
`sipi` command).
