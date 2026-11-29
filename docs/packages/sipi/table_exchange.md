# Stackup and result tables (CSV)

[한국어](../../locales/ko/pages/packages/sipi/table_exchange.md)

PCB and laminate work often passes stackups, material values and result tables
around as spreadsheets. `sipi table` converts between those tables and the
existing versioned JSON documents. A table is only a transport format: import
always produces an existing document, which that document's own strict loader
then checks, and nothing is solved. Defaults, mesh settings and tolerances are
those of the documents; the table adds none.

| Direction | Command | Accepts | Produces |
|---|---|---|---|
| table → input | `sipi table import stackup.csv` | `stackup/1` table | `sipi.cross-section/1` or `/2`, `sipi.template-section/1` or `/2`, `sipi.transmission-line/2` |
| input → table | `sipi table export input.json` | the four documents above | `stackup/1` table |
| receipt → table | `sipi table results result.json` | `sipi run` receipt | `result/1` tables |

`--output` and `--max-input-bytes` behave as in [saved-input commands](cli.md):
an existing output path is never overwritten (exit 3), a rejected table or
document exits 2 with the reason on stderr, and `-` means stdin/stdout.
`export` and `results` take `--bom` to start the file with a UTF-8 byte order
mark, which some spreadsheet programs need to show non-ASCII names correctly.

```sh
sipi table import stackup.csv --output line.json
sipi run line.json --output result.json
sipi table results result.json --output result.csv
sipi table results result.json --section propagation --output loss.csv
sipi table export line.json --length-unit um --frequency-unit GHz --output check.csv
```

The Python functions are in `sipi.table_exchange`:
`stackup_table_to_json(text)`, `json_to_stackup_table(text, length_unit=,
frequency_unit=, layer_order=)`, `receipt_to_result_table(text, section=)` and
`read_result_table(text)`. Table errors raise `TableError`, a `ValueError`.

## File rules

- UTF-8, comma-separated, CRLF on output; a leading byte order mark is accepted.
  Semicolon-separated files are rejected with that reason.
- The first nonempty row is the version row: `#sipi-table,stackup/1` or
  `#sipi-table,result/1`. Other versions are rejected.
- After that, a row whose first cell starts with `#` is a comment. Empty rows and
  trailing empty cells (as spreadsheets write them) are ignored.
- `[name]` alone on a row starts a section. The next row is its header and the
  rows after it are data until the next section. Each section appears at most once.
- A header cell is `name` or `name[unit]`. Numbers use `.` as the decimal point,
  no thousands separators, optional exponent (`1.5e-3`). `nan`, `inf` and decimal
  commas are rejected.
- Key/value sections have the header `key,value,unit`; the unit cell may be empty
  for text values or dimensionless numbers (`-` is also accepted).
- Error messages name the CSV line, the section and the column or key.

### Units

| Quantity | Units | Stored as |
|---|---|---|
| length | `m`, `mm`, `um`, `mil`, `in` | m |
| frequency | `Hz`, `kHz`, `MHz`, `GHz` | Hz |
| conductivity | `S/m`, `MS/m` | S/m |
| impedance | `ohm` | ohm |
| angle | `deg` | degree |
| dimensionless | empty or `-` | — |

Units are case-sensitive. Conversion is decimal: `100` in `um` becomes the
correctly rounded double nearest 1e-4 m, not the product `100*1e-6`.
`oz` is rejected because a copper weight is not a thickness; enter the
fabricator's nominal thickness in `um`. Export writes the shortest decimal text
that reads back to exactly the stored double in the chosen unit, so an exported
table imports to byte-identical JSON in every unit.

## `stackup/1` sections

A cross-section needs `[layers]`, `[traces]` and `[box]`; `[mesh]` is optional.
Adding all of `[line]`, `[frequencies]` and `[conductor]` makes a
`sipi.transmission-line/2`. `[template]` instead of the geometry sections makes
a `sipi.template-section/1` or `/2`, chosen by its required `box_rule` row.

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
tan_delta,0.01
```

```csv
#sipi-table,stackup/1
# 2-layer microstrip, values from the laminate datasheet

[layers]
name,thickness[um],eps_r,tan_delta
air,500,1,0
substrate,500,4,0.02

[traces]
name,x[mm],width[um],layer,face,thickness[um],ground
signal,0,400,substrate,top,35,false

[box]
key,value,unit
width,2,mm
bottom,ground
top,open
sides,open
layer_order,top-down

[mesh]
key,value,unit
edge_size,5,um
far_size,0.2,mm
grade,0.1

[line]
key,value,unit
length,1,in
reference,50,ohm

[frequencies]
frequency[GHz]
0.1
2.5
10

[conductor]
key,value,unit
kind,surface
conductivity,58,MS/m
relative_permeability,1
ground_thickness,35,um
roughness,groiss
roughness_rms,0.4,um
```

This example runs as shown. The surface conductor refuses a mesh whose
surface-current flux error exceeds 5 % ("refine the mesh"); here an
`edge_size` of 20 um fails that check and 5 um passes it.

- `[layers]`: `name`, `thickness`, `eps_r`, `tan_delta`, one row per dielectric
  layer. `[box] layer_order` is required and states whether rows run
  `top-down` (as fabricator sheets usually do) or `bottom-up` (the JSON order).
- `[traces]`: `name`, `x` (centre), `width` (bottom face), `thickness`, `ground`
  (`true`/`false`), optional `top_width`, and either `y` (bottom face) or
  `layer` plus `face` (`bottom` or `top` of that layer). Copper thickness is the
  trace `thickness`. A `top_width` column keeps `sipi.cross-section/2`.
- `[box]`: `width`, `bottom`/`top`/`sides` (`ground` or `open`), `layer_order`.
- `[mesh]`: any of `edge_size`, `far_size`, `grade`, `min_angle` (`deg`).
- `[line]`: `length`, `reference` (`ohm`). `[frequencies]`: one `frequency` column.
- `[conductor]`: `kind` `perfect` alone, or `surface` with `conductivity`,
  `relative_permeability`, `ground_thickness` and `roughness` — `smooth`,
  `hammerstad` or `groiss` (with `roughness_rms`), or `cannonball-huray` (with
  `rz_10point`). The surface conductor and roughness models keep their own
  validity limits; see [roughness](roughness.md) and [line JSON](line_model.md).
- `[template]`: a `template` row naming a [section template](design.md), a
  `box_rule` row, then one row per parameter. A length unit converts to m; an
  empty or `-` unit keeps the number as saved (SI). An empty value is `null`.
  `box_rule` is required because it changes the geometry: `v1` makes
  `sipi.template-section/1` (v1 default boxes); `v2` makes
  `sipi.template-section/2`, the default `TemplateSectionDocument`, whose
  `box_width`, `air_height` and `lower_air_height` (where the template has them)
  are resolved by the v2 rule and stored. Export of a /2 document writes those
  resolved values and `box_rule,v2`, so the table re-imports to the same JSON
  under any later box rule.

Not representable as a table, and rejected on export with a reason: polygon
sections (`sipi.cross-section/3`), dispersive material models, causal-Huray
lists, per-face and boundary conductor models, and transmission-line versions
other than /2. Keep those as JSON.

## `result/1` tables

`sipi table results` reads a complete receipt (`sipi.execution-receipt/1` from
`sipi run`, or its `sipi.execution/1`). Values are SI with the unit in each
header, written as the shortest text that reads back to the same double.
Failed or incomplete receipts are rejected.

| Input schema | Sections |
|---|---|
| cross-section, template-section/1–/2 | `[matrices]` row, column, C, C0, C_loss, L; `[modes]` mode, z, eps_eff, delay |
| transmission-line/1–/7 | `[rlgc]` frequency, row, column, R, L, G, C; `[propagation]` frequency, mode, z_real, z_imag, eps_eff, delay, alpha, loss, conductor_loss, dielectric_loss |
| impedance-study/1–/4 | `[study]` index, `parameter:<name>`…, impedance, error_type, error; `[summary]` |
| impedance-design/1–/4 | `[design]` quantity, parameter value, target, value, refined value and residuals; `[history]` |

Mode rows come from the existing `rlgc_propagation` contract and no new solve:
one conductor gives `single`; an exchange-symmetric pair gives `differential`
(Zdiff = 2·Zodd) and `common` (Zcomm = Zeven/2). `delay` is the phase delay
β/ω in s/m and `eps_eff` is (c·β/ω)². The loss split is the existing exact
power partition, in dB/m. For a single cross-section the `[modes]` row repeats
the receipt's `z0_ohm`, `eps_eff` and `delay_s_per_m` exactly. A pair whose
extracted matrices are not equal on the diagonal to 1e-12 (an asymmetric mesh
is enough) keeps its `[rlgc]`/`[matrices]` rows, and the mode table is left
empty with an `# omitted:` comment giving the reason; no approximate
symmetrization is applied. DC rows are omitted from `[propagation]`.

`--section NAME` writes only that table with one header row and no version
row, for direct use in a spreadsheet or plotting tool.

## Design notes and proposals

These parts are designs only; nothing below is implemented in this change.

**Local UI connection.** The workbench's **Saved analysis** view already opens
raw JSON for registered contracts and runs it through the engine host (local
Python) or the browser Worker. The proposal adds three actions there: *Import
table* reads a chosen CSV file as text, has the engine side call
`stackup_table_to_json` and places the canonical JSON in the existing editor
(the document loader stays the only validator; its message is shown with the
CSV line); *Export table* calls `json_to_stackup_table` on the current input;
*Result tables* calls `receipt_to_result_table` on the shown receipt, with a
section picker for `--section`. Downloads stay explicit, as for other exports.
No new schema, project field or stored state is needed. The module imports only
the standard library at load time (the engine and NumPy are imported when
needed), so the browser Worker needs no new package. The basic forms and the
pair preview are not changed by this proposal.

**Optional `.xlsx`.** CSV stays the exchange format. If workbooks are needed,
the proposal is an optional extra `sipi[xlsx]` with `openpyxl==3.1.5` (MIT,
251 KB pure-Python `py2.py3-none-any` wheel) and its dependency
`et-xmlfile==2.0.0` (MIT plus Python-licensed standard-library code, 18 KB,
`py3-none-any`). Pure-Python wheels install the same way on Linux, macOS and
Windows and can be loaded in Pyodide; this must be checked against the pinned
Pyodide release before adoption, and both licence files must be added to
[third-party software](../../third-party.md). One sheet per section with the same
headers keeps the CSV rules. A standard-library writer (zip + XML) is the
alternative if only export is needed.

**Production data (research only).** IPC-2581 (IPC, XML) carries a stackup in
its CAD data: an ordered layer list with layer function and thickness, and
material specifications that can hold dielectric constant, loss tangent and
conductor properties; Rev B added stackup exchange. The standard document is an
IPC publication, so its terms of use must be checked before any implementation
is based on it; the consortium's membership is free. Work needed: an XML reader
limited to the stackup part, mapping dielectric and conductor layers onto
layers and trace thickness/position (a copper layer maps to trace `thickness`
and `y`, not to a dielectric layer), unit attributes, and rejection of
properties without a SIPI equivalent. The Gerber job file (`.gbrjob`, JSON,
published free by Ucamco) also lists a top-to-bottom material stackup with
thickness, material, dielectric constant and loss tangent; it is simpler to read
and a reasonable first target. Neither format carries trace geometry or
impedance targets in a way that fixes a cross-section, so an import would fill
`[layers]` and copper thicknesses and still need traces from the user.
