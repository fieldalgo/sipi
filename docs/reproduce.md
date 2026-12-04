# Save, reproduce and automate a calculation

[한국어](reproduce.ko.md)

Use the command-line tool to turn a fabricator's stackup into a reviewable result. This example starts with a stripline specified in millimetres and micrometres and ends with its impedance and delay in a single CSV row. It uses the installed `sipi` command. See [installation and first run](getting-started.md) to set it up.

## From a stackup CSV to a result row

**1. Save the stackup in a new directory as `stackup.csv`.** Copy the table below or use the [example CSV file](_static/examples/stackup.csv). The dielectric fills a 0.5 mm gap between the two reference planes. The strip is 200 µm wide and 17.5 µm thick. The `v2` box rule records how the template chooses the surrounding box.

```csv
#sipi-table,stackup/1
[template]
key,value,unit
template,stripline
box_rule,v2
width,200,um
plane_spacing,0.5,mm
eps_r,3.7
thickness,17.5,um
```

**2. Import, validate, then run.** Execute these commands from the directory containing the CSV. Each named output needs a fresh filename.

```sh
sipi table import stackup.csv --output section.json
sipi validate section.json --output canonical.json
sipi run canonical.json --output receipt.json
sipi table results receipt.json --section modes --output modes.csv
```

The import converts the declared units to SI and produces a `sipi.template-section/2` input. Validation writes its canonical JSON without solving a field. The third command computes the result and saves the receipt. The fourth reads that receipt to export the mode table, so exporting a second view requires no new solve.

**3. Inspect `modes.csv`.** Its header is `mode,z[ohm],eps_eff,delay[s/m]`. On this example, the single mode is about **53.77 Ω**, its effective permittivity is **3.7** and its delay is **6.416 ns/m**. The CSV stores the delay in seconds per metre, about `6.416e-9`. Dropping `--section modes` exports the full result table including the matrices. [CSV units and supported schemas](packages/sipi/table_exchange.md)

## Use a receipt in a batch calculation

This script starts another run from the canonical input and reads its saved receipt. It checks the exit code and the execution status before printing a single-line impedance. Run it beside `canonical.json` and use a fresh output filename for each run.

<!-- example: not run, reads canonical.json from the preceding CLI steps -->
```python
import json
from pathlib import Path
import subprocess
import sys

output = Path("batch-receipt.json")
subprocess.run(
    [sys.executable, "-m", "sipi", "run", "canonical.json", "--output", str(output)],
    check=True,
)
execution = json.loads(output.read_text(encoding="utf-8"))["execution"]
if execution["status"] != "complete":
    raise ValueError(execution["status"])
print(f'{execution["result"]["z0_ohm"]:.2f} ohm')
```

For the example the script prints `53.77 ohm`. With a study or fit, also inspect its failed rows, limits or `accepted` field where applicable. Exit code 1 can carry a failed or incomplete receipt with useful evidence. Exit 2 indicates an input, usage or request-preparation issue. Exit 3 indicates an output problem such as a filename that already exists. Keep the receipt and stderr when an automated run fails. [CLI exit codes and budgets](packages/sipi/cli.md)

## What to keep for a rerun

| What you need later | Keep | How to use it |
|---|---|---|
| Run the same question | Original stackup and saved input, canonical JSON, controls such as diagnostics and evaluation budget | Give the calculation input to `sipi run` again. Use a new output filename. |
| Review what a particular run returned | Receipt, exact SIPI/dependency build identifiers and SHA-256 of the wheel files actually used | Read the stored `execution` and request identity. Two invocations with the same inputs and controls can share a request ID. |
| Reopen or compare A/B designs | A saved execution record with original input, host run ID and declared artifacts, or a saved project with labelled alternatives | Open the stored record without solving. Rerun explicitly if you want a fresh result. Keep units, ports, mesh settings and comparison limits with the versions. |

A CSV result provides selected columns for a spreadsheet. Keep the receipt and canonical input beside it so a reviewer can recover all the inputs and results. For a spreadsheet without CSV conversion, the optional XLSX support reads and writes workbooks. An IPC-2581 import produces a draft stackup that needs the missing geometry and simulation choices filled in before calculation. [Requests](packages/sipi/execution_request.md) · [Execution records](packages/sipi/execution_record.md) · [Project files](packages/sipi/project_io.md) · [Read the results](interpretation.md)
