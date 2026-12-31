# IBIS buffer data (experimental)

[한국어](../../locales/ko/pages/packages/sipi/ibis.md) · [Lumped networks](lumped_network.md) · [Network assemblies](network_assembly.md)

`sipi.ibis` reads the basic content of an IBIS `.ibs` file so that the
values a practitioner already has (edge times, output resistance, die and
package capacitance and inductance) can be reused. It is experimental and
read-only: nothing is simulated from the buffer model, and the drafts it makes
must be reviewed before they are run.

```python
from sipi.ibis import loads_ibis, edge_times, output_resistance, eye_tx_draft, package_draft

text = """[IBIS Ver] 7.1
[File Name] demo.ibs
[Component] DEMO
[Package]
R_pkg 0.25 0.2 0.3
L_pkg 2.0nH 1.5nH 2.5nH
C_pkg 0.5pF 0.4pF 0.6pF
[Pin] signal_name model_name R_pin L_pin C_pin
1 DQ0 drv NA NA NA
[Model] drv
Model_type Output
C_comp 1.5pF 1.2pF 1.8pF
[Voltage Range] 1.8V 1.7V 1.9V
[Pulldown]
-0.5 -25mA -20mA -30mA
 0.0   0     0      0
 0.5  25mA  20mA   30mA
[Ramp]
dV/dt_r 1.08/0.12n 1.0/0.15n 1.2/0.1n
dV/dt_f 1.08/0.11n 1.0/0.14n 1.2/0.1n
R_load = 50
[End]
"""
ibis = loads_ibis(text)
model = ibis.models['drv']
assert edge_times(model)['ramp']['rise'] == 0.12e-9
assert abs(output_resistance(model, 'Pulldown') - 20.0) < 1e-12
tx = eye_tx_draft(model)['tx']          # {'model': 'builtin', 'rise': {...}, 'ffe': None}
package = package_draft(ibis, 'DEMO', [0.0, 1e9, 5e9], pin='1')
assert package['status'] == 'draft-needs-review'
```

## What is read

- Header keywords: `[IBIS Ver]` (must be first; 5.x–7.x, others are read and
  reported), `[File Name]`, `[File Rev]`, `[Date]`, `[Source]`, `[Notes]`,
  `[Disclaimer]`, `[Copyright]`; `[End]` must be last.
- `[Component]` with `[Manufacturer]`, `[Package]` (R_pkg, L_pkg, C_pkg) and
  `[Pin]` (signal_name, model_name and optional R_pin, L_pin, C_pin).
- `[Model]` with Model_type, Polarity, Enable, Vinl, Vinh, Vmeas, Cref, Rref,
  Vref and C_comp (also the per-rail C_comp variants); `[Voltage Range]`,
  `[Temperature Range]` and the reference keywords; the V-I tables
  `[Pulldown]`, `[Pullup]`, `[GND Clamp]`, `[POWER Clamp]`; `[Ramp]`
  (dV/dt_r, dV/dt_f, R_load); `[Rising Waveform]` and `[Falling Waveform]`
  with their fixture values and V-t tables.
- Every value has typ, min and max columns where the format has them; `NA` is
  `None` (NaN in tables) and the typ column cannot be NA. Numbers take the
  scale letters T, G, M, k, m, u, n, p, f (decimal scaling, so `1.5n` is the
  correctly rounded 1.5e-9); unit letters after them are ignored.
- `[Comment Char]` changes the comment character; keyword names ignore case
  and treat spaces and underscores alike. Lines longer than 120 characters are
  refused unless `max_line_length=None`. Non-ASCII text, missing columns,
  non-increasing tables and malformed numbers are refused with the line number.

## What is not read (reported)

Any other keyword or `[Model]` parameter is listed in `unsupported` with its
first line and count: for example `[External Model]`, `[External Circuit]`, `[Model Selector]`, `[Submodel]`,
`[Diff Pin]`, `[Series Pin Mapping]`, `[Driver Schedule]`, `[Receiver
Thresholds]`, `[Model Spec]`, `[Composite Current]`, `[ISSO PU]`/`[ISSO PD]`,
package-model keywords such as `[Define Package Model]` and EBD board
descriptions. Separate package (`.pkg`) and EBD files are not read.

## IBIS-AMI parameter files

An IBIS-AMI model comes as an `.ibs` file whose `[Model]` holds an
`[Algorithmic Model]` block, an `.ami` parameter definition file and compiled
executables (`.dll`/`.so`). SIPI reads the two text files and **never loads or
runs an executable**, so this also works in the browser. Running `AMI_Init` is a
separate, opt-in step for a regular Python installation (below).

```python
from sipi.ibis import loads_ibis
from sipi.ibis_ami import loads_ami, ami_parameters_in, parse_parameter_string, ami_capabilities

ibs = """[IBIS Ver] 7.1
[File Name] serdes.ibs
[Component] SERDES
[Pin] signal_name model_name
1 TXP tx
[Model] tx
Model_type Output
C_comp 1.0pF 0.8pF 1.2pF
[Algorithmic Model]
Executable Linux_gcc12_64 tx.so tx.ami
Executable Windows_VisualStudio17_64 tx.dll tx.ami
[End Algorithmic Model]
[End]
"""
ami_text = """(tx
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "7.1"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value False))
  )
  (Model_Specific
    (taps
      (-1 (Usage In) (Type Tap) (Range -0.1 -0.25 0))
      (0 (Usage In) (Type Tap) (Range 0.8 0.5 1.0))
    )
    (swing (Usage In) (Type Integer) (List 600 800 1000) (Default 800)
      (List_Tip "low" "mid" "high"))
  )
)
"""
executables = loads_ibis(ibs).models['tx'].algorithmic
assert [(e.os, e.bits, e.executable) for e in executables] == [('Linux', 64, 'tx.so'),
                                                              ('Windows', 64, 'tx.dll')]
ami = loads_ami(ami_text)
report = ami_capabilities(ami, executables)
assert report.init_returns_impulse and not report.getwave_exists
text = ami_parameters_in(ami, {('Model_Specific', 'swing'): 1000})
assert text == '(tx (taps (-1 -0.1) (0 0.8)) (swing 1000))'
assert parse_parameter_string(text, ami)[('Model_Specific', 'swing')] == 1000
```

- `loads_ibis` reads each `Executable`, `Executable_Tx` and `Executable_Rx` line
  of `[Algorithmic Model]` into `IbisModel.algorithmic` (`AmiExecutable`:
  direction, the `Platform_Compiler_Bits` fields os, compiler and bits, the
  executable and the `.ami` file). A block that breaks the file rules is not
  read: `Executable` on an I/O model or `Executable_Tx/_Rx` on another one, a
  `Platform_Compiler_Bits` that is not `os_compiler_32|64`, an absolute path or
  `..`, a repeated platform, the same `.ami` file for Tx and Rx, a second
  `[Algorithmic Model]` in one `[Model]`, one under `[Submodel]` or a missing
  `[End Algorithmic Model]`. By default (`algorithmic='report'`) such a block
  is listed in `unsupported` and `IbisFile.problems` gives
  `[Algorithmic Model] (line N: reason)`, so the rest of the file still reads;
  `algorithmic='strict'` raises `ValueError` instead. Models without a read
  block have `algorithmic == ()`.
- `sipi.ibis_ami.loads_ami(text)` parses the parameter tree into `AmiFile`
  (`Reserved_Parameters`, optional `Model_Specific`, groups and `AmiParameter`
  entries with Usage, Type, Format and typed values). It checks the Usage
  (In, Out, Info, InOut, Dep), Type (Float, Integer, String, Boolean, Tap,
  UI) and Format (Value, Range, List with List_Tip, Corner, Increment, Steps,
  Table with Labels and per-column Types, Gaussian, Dual-Dirac, DjRj) words,
  which Types each Format takes, the Default rules (member of the allowed
  values, not with Value, Usage Out or the Table and jitter formats), that
  `Init_Returns_Impulse` and `GetWave_Exists` are present, and that
  Reserved_Parameters comes first from AMI_Version 5.1. A file without
  AMI_Version is read as older than 5.1. Errors give the line and column. Files
  are ASCII, at most 4 MiB and 64 levels deep. `dumps_ami` writes the tree back.
- `ami_parameters_in(ami, selections, corner='typ')` builds the
  `AMI_parameters_in` string for `AMI_Init`: the root name and the Usage In and
  InOut parameters with the chosen or default values, grouping kept, Table rows
  flattened. Selections are checked against the List, Range, Corner and
  Increment/Steps values. `parse_parameter_string` reads such a string (or an
  `AMI_parameters_out` string with `usages=('Out', 'InOut')`) back.
- `ami_capabilities(ami, executables)` reports AMI_Version, whether `AMI_Init`
  returns an impulse response and whether `AMI_GetWave` exists, the platforms
  of the executables and the Reserved_Parameters names it does not recognise.
  Only the three required reserved parameters are checked for meaning; other
  reserved names are recognised by name, and version limits of individual
  reserved parameters (other than Usage Dep from 6.1) are not checked.

The module uses only the Python standard library and is not exported from
`sipi`. The IBIS 8.0 rules are used as interface facts; no specification text
is reproduced. Its tests use hand-written files only.

## Running AMI_Init (regular Python installation)

> **Warning.** This runs native code from the model's library with your user's
> rights. A separate process keeps a crashing or hanging model from stopping
> SIPI; it is **not** a security sandbox. Run only models you trust.

It runs only from a regular Python installation (the command line or your own
scripts), because it starts a second Python interpreter. The browser engine
cannot load native libraries, and the packaged desktop program (a compiled
Windows executable) has no interpreter to start; both raise
`AmiNativeCodeUnavailable`. The `sipi ami-eye` command below runs a saved eye
document through it, and `sipi gui --allow-native-code` offers the same run in the
eye module ([local workbench](local_ui.md#ibis-ami-models-experimental-regular-python-installation)).

`sipi.ibis_ami_run.run_ami_init(ibs_folder, executable, impulse, parameters_in,
aggressors=(), allow_native_code=False, timeout=60.0)` calls a model's
`AMI_Init` and then `AMI_Close` in a child Python process and returns
`AmiInitResult`: the equalized impulse on the same grid, equalized aggressor
columns, `AMI_parameters_out` and the model's message. `ami_pulse` turns the
impulse into a pulse for `statistical_eye`, `bit_eye` and the other eye functions.

<!-- example: not run, needs a compiled AMI model -->
```python
from pathlib import Path
from sipi.eye_diagram import statistical_eye
from sipi.eye_engine import TimeGrid, impulse_response
from sipi.ibis import loads_ibis
from sipi.ibis_ami import loads_ami, ami_parameters_in
from sipi.ibis_ami_run import run_ami_init, ami_pulse

folder = Path('vendor_kit')                      # your own model kit, on your own computer
model = loads_ibis((folder / 'serdes.ibs').read_text(encoding='ascii')).models['rx']
entry = next(e for e in model.algorithmic if e.os.lower().startswith('linux') and e.bits == 64)
ami = loads_ami((folder / entry.ami_file).read_text(encoding='ascii'))

grid = TimeGrid(unit_interval=100e-12, samples_per_ui=32, window_ui=64)
channel = impulse_response(grid, channel_spectrum)   # the channel's transfer on grid.frequency
result = run_ami_init(folder, entry, channel, ami_parameters_in(ami), allow_native_code=True, timeout=60)
eye = statistical_eye(ami_pulse(result.impulse))
print(result.message, eye.height, eye.width)
```

- Nothing runs unless `allow_native_code=True` is passed; otherwise
  `AmiNativeCodeNotAllowed` is raised. Reading `.ibs` and `.ami` files never
  imports the runner.
- Before anything runs, the executable must resolve inside the `.ibs` folder
  (symbolic links included), be a regular file, have 64 bits like this Python,
  and match this system's library format (ELF on Linux, PE on Windows, Mach-O
  on macOS) and machine (x86-64 or arm64). Otherwise `ValueError` is raised.
- Units: AMI models work on samples of a continuous impulse response (a unit
  impulse is one sample of 1/sample_interval), SIPI on per-sample weights. The
  runner passes weights/dt and returns samples·dt, with dt the grid's spacing;
  `symbol_time` is the grid's unit interval.
- Limits: `timeout` 0.1–3600 s (the child is killed when it expires);
  `msg` and `AMI_parameters_out` at most 1 MiB each; 2–2^24 samples; at most 64
  aggressor columns. The child's standard output and error are drained while it
  runs and only their last 64 KiB are kept. There is no memory limit. On
  Windows a timeout ends the child only, so processes a model starts itself may
  keep running (on Linux and macOS the child's whole session is ended).
- `AmiRunError.kind` says what went wrong: `crashed`, `timeout`, `failed` (a
  function returned 0; the model's message is kept), `output_too_large`,
  `bad_output` or `load_failed`; a child that exits with a nonzero status after
  `AMI_Close` (for example while the library unloads) is also `crashed`.
  `AMI_Close` is called once after every `AMI_Init` that returned.
- Not supported: `AMI_GetWave`, `AMI_Resolve`, 32-bit models, and an AMI model
  inside the `sipi.eye/1` document. The module is experimental and not exported
  from `sipi`. SIPI's tests run only a small model of our own, compiled during
  the tests; no vendor model is included or run.

## Eye with AMI models: `sipi ami-eye` (regular Python installation)

> **Warning.** As above: the model's native code runs with your user's rights,
> and the separate process is **not** a security sandbox. Run only models you
> trust. `--allow-native-code` must be typed on every run; no saved document,
> `.ibs` or `.ami` file, environment variable or setting can give it.

`sipi ami-eye` reads a saved `sipi.eye/1` document (unchanged) and runs the
`AMI_Init` of a Tx model, an Rx model or both, then the document's eye. The AMI
choice is given on the command line only, never stored in the document.

```sh
sipi ami-eye eye.json --allow-native-code \
    --rx-ibs kit/serdes.ibs --rx-model serdes_rx --rx-param Model_Specific.ctle_boost=6 \
    --output ami-eye.json
```

- **Direction.** `--tx-…` and `--rx-…` name the side; the file must agree:
  `Executable_Tx` serves only Tx and `Executable_Rx` only Rx; a plain
  `Executable` serves Rx for Model_type Input or Input_ECL and Tx for the other
  types. When several executables suit this system, name one with
  `--tx-executable`/`--rx-executable`. `--tx-param`/`--rx-param PATH=VALUE` set
  In and InOut parameters by their `.ami` path and are checked against their
  Type, Format and range.
- **Chain** (IBIS 8.0 section 10.2, Statistical Simulation Reference Flow). The
  Tx model receives the channel impulse without any equalization (network
  transfer times the document's `tx.rise`); the Rx model receives the Tx output
  (the Tx model's, or the document's `tx.ffe`); the eye uses the last output. A
  side given as a model **replaces** that side's document equalizers, which must
  then be null: `tx.ffe` for a Tx model, `rx.ctle` and `rx.dfe` for an Rx model.
  With a Tx model only, the document's `rx.ctle` and `rx.dfe` still apply after
  it. The command prints the chain, for example
  `channel -> tx.rise -> tx AMI_Init -> rx.ctle -> rx.dfe`.
- **Crosstalk.** Synchronous aggressors become extra columns of the same
  `AMI_Init` call; the model's filtering applies to them too. For an Rx model
  this is the reference flow. For a Tx model, the aggressor transmitters are
  taken to be copies of the victim's (as the document's `tx.ffe` already
  assumes): exact for a Tx model that does not adapt to its input. This
  assumption is printed and recorded (`aggressor_tx: "victim-copy"`). More
  aggressors than the model's `Max_Init_Aggressors` (0 when absent) is refused.
- **Refused before anything runs**, with the reason: a model declaring
  `Init_Returns_Impulse` False (it needs `AMI_GetWave`, which SIPI does not
  support); `analysis.equalization_search`, `tx.edge_jitter` or a free-running
  aggressor in the document; a document equalizer on a model's side. A model
  with `GetWave_Exists` True runs on `AMI_Init` alone, and the result says so.
- **Before the run** it prints each library's resolved path and SHA-256 and the
  statement; the hash is checked again right before each `AMI_Init`.
- **Result.** A new `sipi.ibis-ami-eye/1` JSON: `eye` is the same object as an
  eye run's result; `ami` holds the chain, `aggressor_tx`, each side's `.ibs`
  and library SHA-256, model, direction, `parameters_in`, `parameters_out`, the
  model's message, `close_returned` and `getwave_not_used`, the statement, notes
  and limits. It is a result only; `sipi run` and `sipi validate` refuse it.
- **Exit status**: 0 success; 2 without `--allow-native-code` (nothing runs, not
  even a field solve), in a compiled program, or for a refused input; 1 when the
  model or the calculation fails; 3 when the output cannot be written (an
  existing path is never overwritten).
- The same run is offered by the local workbench started with
  `sipi gui --allow-native-code --ami-ibs FILE.ibs`, with a confirmation before
  every run ([local workbench](local_ui.md#ibis-ami-models-experimental-regular-python-installation)).
- **Limits**: the library hash and its load are separate steps, so a file
  swapped between them is not caught; libraries the model loads itself are not
  hashed; one `AMI_Init` per side, `AMI_GetWave` is never called. The runner's
  limits above also apply.

## Helpers

- `edge_times(model, corner)` gives the 20–80 % rise and fall times from
  `[Ramp]` (its dt) and from each waveform table (20 % and 80 % between the
  table's first and last value, linear interpolation), and the
  waveform-minus-ramp difference. The two come from different loads and
  fixtures, so they are reported separately rather than merged.
- `output_resistance(model, table, corner, at_v=0)` is |dV/dI| of a V-I table
  at the operating point: central difference when `at_v` is a sample, else
  the secant of the bracketing samples. Pullup tables are referenced to the
  pullup supply.
- `eye_tx_draft(model, corner, source='ramp'|'waveform', edge)` returns a `tx`
  fragment for the eye document (`model: builtin`, Gaussian edge with that
  t20_80) with review notes: the eye's Gaussian edge only approximates the buffer.
- `package_draft(ibis, component, frequency_hz, pin=None, model=None, corner)`
  returns a validated `sipi.network-assembly/1` document die – C_comp to ground
  – series R and L – C to ground – pin, with pin RLC replacing package values
  when given and missing values listed. It is not run.

Test files are small synthetic `.ibs` files written for the tests; vendor
models are licensed and are not included. The IBIS specification text is not
reproduced; only keyword names are used.

The web workbench reads IBIS files in the eye module (**Transmitter from IBIS**): it shows
what was read, sets the transmitter rise time from `eye_tx_draft` and saves the
`package_draft` document. The same functions run there, so the values and the draft are
those of this page; see [the eye module](../../../workbench/EYE.md).
