# 5. Save and rerun a calculation with `sipi run`

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/05-saved-inputs-and-receipts.md)

<span id="saved-inputs-sipi-run-and-receipts"></span><span id="5-saved-inputs-sipi-run-and-receipts"></span>

[Tutorials](README.md) · Previous: [4. Estimate impedance yield](04-tolerance-and-yield.md) ·
Next: [6. Check numerical sensitivity](06-reading-accuracy.md)

Save a 0.35 mm microstrip as `microstrip.json`, validate it without solving,
then run it to create `receipt.json`. You will inspect the result and request
identity, and repeat the calculation with the same installed build. Use a
fresh working directory so the output names below are available.

Versioned saved documents cover sections, lines with materials and metal,
design goals, studies and circuits. They preserve resolved inputs, including
defaults, so another run can use the same settings. Preserve the exact
software build alongside them as explained at the end of this page.

## Save an input

`TemplateSectionDocument` saves a template name and its parameters. The current
version, `sipi.template-section/2`, also writes the resolved box and mesh, so
the file does not depend on defaults that may change later:

```python
import json
from pathlib import Path
from sipi.template_document import TemplateSectionDocument

section = TemplateSectionDocument("microstrip",
    dict(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3, thickness=35e-6))
Path("microstrip.json").write_text(section.dumps(), encoding="utf-8")
saved = json.loads(Path("microstrip.json").read_text(encoding="utf-8"))
print(saved["schema"], saved["box_rule"], saved["parameters"]["box_width"])
```

## Run it from the command line

Choose **one** of the next two blocks: they perform the same commands and
write the same output files. If you run the shell block, skip the Python
alternative and continue at **Read the receipt**.

```sh
sipi validate microstrip.json --output canonical.json
sipi run microstrip.json --output receipt.json
```

`validate` checks the input and writes its canonical form without solving.
`run` solves it and writes a receipt. `python -m sipi` is the same command.
If you are following along in Python, use this alternative instead of the
shell block above; it also lets the documentation tests exercise the CLI:

```python
import subprocess
import sys

for command in (["validate", "microstrip.json", "--output", "canonical.json"],
                ["run", "microstrip.json", "--output", "receipt.json"]):
    subprocess.run([sys.executable, "-m", "sipi", *command], check=True)
```

The exit code is 0 when the run completed; the
[command reference](../cli.md) lists the others. Output files are never
overwritten: choose a new name for each run.

## Read the receipt

```python
receipt = json.loads(Path("receipt.json").read_text(encoding="utf-8"))
execution = receipt["execution"]
print(receipt["schema"], execution["status"])
print({key: float(f"{value:.6g}") for key, value in execution["result"].items()
       if isinstance(value, float)})
print("request", receipt["request"]["request_id"][:16], "...")
assert execution["status"] == "complete"
```

A receipt (`sipi.execution-receipt/1`) holds the canonical input, the run
controls (evaluation budget, input size limit), a request identity computed
from those two, and the result. A failed run keeps its error and any rows that
were computed. See [saved execution requests](../execution_request.md) and the
list of [inputs that can be run](../execution.md).

## Reproduce it

With the same installed build, running this input again gives the same
request identity and result in this example:

```python
from sipi.execution_request import SavedExecutionRequest

again = SavedExecutionRequest(Path("microstrip.json").read_text(encoding="utf-8")).run()
assert again["request"]["request_id"] == receipt["request"]["request_id"]
assert again["execution"]["result"] == execution["result"]
```

The receipt does not record which build of SIPI and of the engine ran it.
Several development builds can share a version number, so keep the wheel
files' SHA-256 hashes next to your inputs and receipts
([development](../../../development.md)).

To exchange stackups and results with spreadsheets, see
[stackup and result tables](../table_exchange.md); to group inputs and their
receipts, see [templates and projects](../template_document.md).
