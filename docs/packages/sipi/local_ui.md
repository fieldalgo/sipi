# Installed local workbench

[한국어](../../locales/ko/pages/packages/sipi/local_ui.md)

Use the local workbench to edit inputs, inspect a cross-section, and calculate
with the Python engine installed on your computer. Complete the
[first-run installation](../../local-install.md#install-the-development-build)
first. The normal wheel build includes the host and UI assets; Python and its
numerical dependencies are installed separately. This is the development build.
See [release readiness](../../release.md) for distribution status.

## Open the module workbench

In the environment where you installed SIPI, run:

```sh
python -m sipi gui --no-browser --port 0
```

1. Keep this terminal open. It prints a URL beginning with `http://127.0.0.1:`.
   Port `0` chooses an available local port; use the actual port in that URL.
2. To open the module workbench used in this handbook, insert **`sipi.html` after
   the final `/` and before `#token=`**, then open the modified URL in a browser.
   For example, the path changes from `/#token=…` to `/sipi.html#token=…`.
   Keep the printed token unchanged.
3. The token disappears from the address bar after the page stores it for that
   browser tab. Choose a module using its tab; do not append a route to the token.
   If you already opened the printed URL, you can change the path to `/sipi.html`
   in the same tab. To open a fresh tab, use the original printed token again.

The current launcher opens the guided cross-section page at `/` by default.
`python -m sipi`, `sipi`, and `sipi gui` start that page and try to open your default
browser. They do not currently select `/sipi.html` automatically. Using the explicit
URL above makes the route and the active engine clear.

## Run a first calculation

In **Impedance & stackup**, click **Add any cross-section** to choose a template
from the engine catalog. The [first microstrip exercise](tutorials/01-first-microstrip.md)
provides the geometry and a complete calculate → change width → save/reopen workflow.
Length fields in this catalog are **mm**; the underlying Python API and JSON
lengths are **metres**. Optional **Automatic** values use the engine's defaults.

Select **Show resolved geometry** on the drawing to see the section built from your current inputs. After changing a dimension, select it again to see the updated geometry. **Calculate impedance** solves the current inputs. After an edit, the previous result is marked **Out of date**;
calculate again before exporting it. The drawing is a schematic and may show only
part of the calculation box. Moved conductor labels use leader lines; they do not
change the geometry or saved dimensions.

| Tab | Use it for | Next reading |
| --- | --- | --- |
| Impedance & stackup | Cross-section impedance, geometry, and available design studies | [First microstrip](tutorials/01-first-microstrip.md), [accuracy](tutorials/06-reading-accuracy.md) |
| Loss & channel | Line models, Touchstone, mixed mode, cascades | [Channel tutorial](tutorials/10-cascading-a-channel.md) |
| Eye & signal quality | Saved NRZ/PAM4 eye analyses; experimental models | [Saved eye documents](tutorials/16-saved-eye-documents.md) |
| Power delivery | Plane-pair PDN impedance against a target; bounded model scope | [Power integrity and vias](../../reference/power.md) |

The standalone guided cross-section screen at `/` also remains available. Use its
form-specific instructions when performing a search or study; parameter limits
and numerical checks are part of that workflow. The module shell, catalog, and
project behavior are described in the [workbench guide](../../../workbench/SHELL.md).

## Save inputs and results

In the catalog, **Save design** saves a `sipi.template-section/2` input with its
resolved mesh; **Open design** restores editable inputs. **Export calculation record**
saves the current calculation separately. Keep both if you need to reproduce and
compare a run. An opened version-1 design retains its version and box rule.

The project bar can keep several designs in browser storage. **Export project**
writes a `sipi.project/1` file and **Open file…** reopens supported project/design
inputs. Reopening a project does not restore calculated result history: calculate
again. A saved input is not proof of convergence. See
[saved inputs and receipts](tutorials/05-saved-inputs-and-receipts.md) for the
headless route and [CLI reference](cli.md) for `sipi run` and `sipi validate`.

## IBIS-AMI models (experimental, regular Python installation)

> **Warning.** An AMI model library runs as native code with your user's
> rights. A separate process isolates crashes; it is **not** a sandbox. Run only
> models you trust.

The eye module can run the `AMI_Init` of IBIS-AMI models only when you start the
local workbench for that purpose:

```sh
sipi gui --allow-native-code --ami-ibs kit/serdes.ibs [--ami-ibs other.ibs ...]
```

- **This launch only.** The flag and the `.ibs` list live in that process. They
  are never stored, and no saved document, `.ibs`/`.ami` file, URL or browser
  setting can turn AMI runs on. `sipi` and `sipi gui` without the flag keep them
  off, as do the web app and the packaged Windows program.
- **You choose the files, at launch.** The terminal prints the statement and
  each `.ibs`. The page lists their models by an id the host makes for this
  launch; it never sends a file or library path, and the host refuses any
  request that tries.
- **Every run is confirmed.** **Check and run with AMI models…** in *IBIS-AMI
  models* (eye module) asks the host to check the eye document, the model and its
  parameters. A dialog then shows each library's full path and SHA-256, the
  `AMI_parameters_in` string it will receive, the corner, the order of stages and
  the warning, and nothing runs until you press **Run the model**. The
  confirmation expires after two minutes and works once; before the start the
  host checks again that the library, its SHA-256 and the parameter string are
  those shown (an `.ami` edited in between is refused). This dialog keeps a document or a
  stray click from starting a run; it is not a barrier against programs that
  already run with your rights.
- The run follows the same rules as [`sipi ami-eye`](ibis.md#eye-with-ami-models-sipi-ami-eye-regular-python-installation):
  the model replaces its side's equalizers (turn off the transmit FFE for a
  transmitter model, the receive CTLE and DFE for a receiver model), and with a
  transmitter model and aggressors the aggressor transmitters are taken to be
  copies of the victim's; the dialog and the result say so. The eye appears in
  the usual eye results; **Export AMI result** saves the `sipi.ibis-ami-eye/1`
  JSON. **Cancel calculation** ends the model's process too.
- **Limit.** **Exit**, Ctrl+C and **Cancel calculation** end a running model. If
  the host process is killed outright (for example from a task manager), its job
  process can keep running the model until the run's 60 s timeout ends it, and
  longer if that job process is killed too. Do not rely on killing the host to
  stop a model.

## Stop or troubleshoot

Press Ctrl+C in the launching terminal to stop the local server and its
calculation process. The guided cross-section page at `/` also has an **Exit** button. Closing a browser tab alone leaves the
server running. If a new browser tab reports that the engine is disconnected,
reopen the printed URL with its token. If the terminal process has stopped,
launch it again and use the new URL and token.

The host listens on loopback, checks Host/Origin/token, and runs calculations in
separate processes with cancellation and time limits. It is intended for local
use. Installed-wheel browser interactions have been verified on Linux;
Windows/macOS default-browser interaction requires separate acceptance testing.

For a source or editable installation without built UI assets, run
`python workbench/desktop/main.py` from the SIPI repository root with the matching
dependencies installed. The same `/sipi.html` path selection applies. A normal
wheel installation does not need the source checkout to launch. Importing `sipi`,
`--help`, and `--version` do not start the host.
