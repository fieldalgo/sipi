# IBIS buffer data (experimental)

[한국어](../../locales/ko/pages/packages/sipi/ibis.md) · [Lumped networks](lumped_network.md) · [Network assemblies](network_assembly.md)

`sipi.ibis` reads the basic, non-AMI content of an IBIS `.ibs` file so that the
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
first line and count: for example `[Algorithmic Model]` (IBIS-AMI),
`[External Model]`, `[External Circuit]`, `[Model Selector]`, `[Submodel]`,
`[Diff Pin]`, `[Series Pin Mapping]`, `[Driver Schedule]`, `[Receiver
Thresholds]`, `[Model Spec]`, `[Composite Current]`, `[ISSO PU]`/`[ISSO PD]`,
package-model keywords such as `[Define Package Model]` and EBD board
descriptions. Separate package (`.pkg`) and EBD files are not read.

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
