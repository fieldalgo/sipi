# File round trips between the web app and the command line

[한국어](ROUNDTRIP.ko.md)

The web app writes only engine file formats, so its files open in the installed
package, the Windows application and `sipi`, and the other way round. These
checks keep it that way.

| Check | Needs | Time | Covers |
|---|---|---|---|
| `python -m pytest -q workbench/tests/test_roundtrip.py` | SIPI importable | ~2 s | each web file (guided pair v1/v2, catalog design, width search, study, model line, cascade, project) is accepted by `sipi validate`; adapter files are already the canonical bytes; the adapter reopens the CLI output unchanged; a CLI receipt for a Touchstone cascade opens consistently and matches the network view |
| `python -m pytest -q workbench/tests/test_roundtrip_run.py -m "not slow"` | field solver | ~30 s | `sipi run` on a v1/v2 section, a model line and a model line with a saved layer material of each kind (constant, wideband, Debye, table, principal axes) gives the adapter's results (1e-6 relative; S within 1e-7) and a consistent receipt |
| `… test_roundtrip_run.py -m slow` | field solver | ~2 min | `sipi run` on the saved width search finds the adapter's width and impedances |
| `node workbench/tests/roundtrip-browser.mjs STAGED_DIR` | staged workspace, Chrome | ~1 min | files saved by the browser engine equal `sipi validate` output byte for byte (the model lines, one with a Debye substrate from a saved material file, equal the browser engine's own canonical form); a material file saved in the browser reopens as the same bytes and equals the native engine's canonical text |
| `… roundtrip-browser.mjs STAGED_DIR --run` | as above, field solver | +~1 min | `sipi run` results agree with the browser's calculations within the native/Worker parity criteria, the material line included |
| `node workbench/tests/irdrop-browser.mjs STAGED_DIR` | staged workspace, Chrome, field solver | ~1 min | a DC voltage drop (`sipi.ir-drop/1`) saved and calculated in the browser: the file equals `sipi validate` output and the exported receipt agrees with `sipi run` of the file by the receipt comparison below ([power delivery](POWER.md#dc-voltage-drop)) |
| `node workbench/tests/irdrop-stack-browser.mjs STAGED_DIR` | staged workspace, Chrome, field solver | ~30 s | a DC voltage drop on three layers with vias (`sipi.ir-drop/2`) opened and calculated in the browser: the exported receipt agrees with `sipi run` of the file by the receipt comparison below ([power delivery](POWER.md#dc-voltage-drop)) |
| `node workbench/tests/decap-browser.mjs STAGED_DIR` | staged workspace, Chrome, the CLI | ~10 s | a decoupling capacitor selection (`sipi.decap-selection/1`) saved and run in the browser: the file equals `sipi validate` output, the exported receipt agrees with `sipi run` of the file by the receipt comparison below, and the status and chosen counts are the same ([power delivery](POWER.md#decoupling-capacitor-selection)) |
| `node workbench/tests/com-browser.mjs STAGED_DIR` | staged workspace, Chrome, the CLI | ~2.5 min | a COM estimate (`sipi.com-estimate/1`) saved and run in the browser for three channels: each file equals `sipi validate` output, each exported receipt agrees with `sipi run` of the file by the receipt comparison below, and the CTLE gain, transmitter FFE and settings count are the same ([COM estimate](COM.md)). An opened document saved again keeps every value, but not the sign of a zero (−0.0 becomes 0.0) or 0.0 versus 0 inside RLGC networks, so its bytes can differ |
| `node workbench/tests/plane-pair-browser.mjs STAGED_DIR` | staged workspace, Chrome, field solver | <1 min | the bare plane network of a `sipi.pdn/1` document calculated in the browser: its Touchstone file agrees with the native adapter of the same saved file within 1e-9 relative or 1e-12 absolute, and the exported receipt with `sipi run` by the receipt comparison below ([power delivery](POWER.md#bare-plane-network)) |
| `python -m pytest -q workbench/tests/test_ibis_table_adapter.py` | SIPI importable | ~2 s | `sipi table` in the web: stackup import, export, result tables and the IPC-2581 draft equal the CLI byte for byte, and import → export → import keeps the document; the IBIS package draft equals `sipi validate` output |
| `node workbench/tests/table-browser.mjs STAGED_DIR` | staged workspace, Chrome, `SIPI_PYTHON` | ~30 s | the same through the Saved analysis page in the browser engine: every table and draft file it saves equals the CLI's bytes |
| `python -m pytest -q workbench/tests/test_compare_receipts.py` | Python | <1 s | the receipt comparison below accepts last-digit differences and reports real ones |
| `python workbench/packaging/compare_receipts.py BROWSER.json CLI.json` | a receipt exported in the browser and the `sipi run` receipt of the same saved file | seconds | optional real-engine check: the `request` is byte-identical and every number agrees within 1e-9 relative or 1e-12 absolute |

`sipi.project/1` is not a `sipi validate` input; project checks reopen the
project and validate every design's input. Receipts identify their request,
not the engine build that ran them, so the web shows its own engine beside an
opened receipt rather than claiming a match. Engine identities appear with
results in the app (engine chip) and in exported calculation records.

Set `SIPI_CLI` when the CLI is not `python -m sipi` (for example an installed
`sipi` command).

Receipts and platforms: a receipt exported in the browser has the same `request`
bytes as `sipi run` builds for the same file. On the same platform the results are
byte-identical too. Between the browser engine (WebAssembly) and a native `sipi run`
the numerical libraries differ in the last digits: a 41-frequency model line through
an eye differed in 2,268 of 10,891 numbers, by at most 1.4e-11 relative and 6.1e-15
absolute, so the two files are not byte-identical. Reopening a receipt checks only its
request identity and input against itself and never recomputes results, so such a
receipt opens as consistent on either side.
