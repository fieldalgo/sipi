# Power distribution network on a plane pair (experimental)

[한국어](../../locales/ko/pages/packages/sipi/pdn.md) · [Plane-pair impedance](plane_pair.md) · [Saved execution](execution.md) · [Decap selection](decap_selection.md)

`sipi.pdn` connects decoupling capacitors and a regulator to the ports of one
[plane pair](plane_pair.md), gives the impedance a load sees, and judges it
against a target impedance. Its input is the saved document `sipi.pdn/1`, run
with `sipi validate` and `sipi run` like every other saved input. It is
**experimental**: not exported from `sipi`, and its names, defaults and schema
may change.

```python
import numpy as np
from sipi.dielectric import WidebandDielectric, dielectric_to_dict
from sipi.pdn import PdnDocument

def square(x, y, w):
    return dict(polygon=[[x - w/2, y - w/2], [x + w/2, y - w/2], [x + w/2, y + w/2], [x - w/2, y + w/2]])

document = PdnDocument(
    dict(outline=dict(polygon=[[0, 0], [0.1, 0], [0.1, 0.08], [0, 0.08]]),
         holes=[dict(circle=dict(center=[0.075, 0.02], radius_m=5e-3, segments=32))],
         separation_m=100e-6,
         dielectric=dielectric_to_dict(WidebandDielectric(4.2, 0.02, 1e9)),
         conductor=dict(conductivity_s_per_m=5.8e7, thickness_m=35e-6, surface_impedance="finite")),
    [dict(name="ic", shape=square(0.020, 0.020, 2e-3), role="load", model=None),
     dict(name="c1", shape=square(0.026, 0.020, 2e-3), role="decap",
          model=dict(capacitance_f=1e-6, esr_ohms=0.010, esl_h=0.5e-9, mounting_inductance_h=0.3e-9)),
     dict(name="vrm", shape=square(0.090, 0.070, 2e-3), role="vrm",
          model=dict(resistance_ohms=2e-3, inductance_h=20e-9))],
    np.geomspace(1e4, 1e9, 200),
    target=dict(kind="ripple", voltage_v=1.0, ripple=0.05, current_step_a=2.0, frequency_hz=[1e4, 1e8]))

result = document.analyze()
result.passed            # False: the target is not met
result.checks[0]         # largest |Z|, its frequency, the bands above the target
result.z_load            # (F, loads, loads) ohm on result.frequency
result.network()         # the bare planes as a LineNetwork
text = document.dumps()  # sipi.pdn/1; PdnDocument.loads(text) reads it back
```

[`examples/sipi/pdn_target_impedance.py`](../../../examples/sipi/pdn_target_impedance.py)
runs a pair with three capacitors and a regulator (1.5 s on four cores).

## Model

Each port of the pair has a role:

| `role` | Connected between the planes | `model` |
|---|---|---|
| `load` | nothing; its impedance is the result | `null` |
| `decap` | `ESR + j omega (ESL + mounting L) + 1 / (j omega C)` | `capacitance_f`, `esr_ohms`, `esl_h`, `mounting_inductance_h` |
| `vrm` | `R + j omega L` to an ideal source | `resistance_ohms`, `inductance_h` |
| `open` | nothing | `null` |

With Z the bare planes' matrix and `y = 1 / z` at component ports (0 elsewhere),

    Z_loaded = (Z^-1 + diag(y))^-1 = (1 + Z diag(y))^-1 Z.

`connect_shunts(z, {port index: z_branch(f)})` does this for any Z; `Decap` and
`Vrm` give `impedance(frequency)`. Component values are constants: no bias or
temperature dependence, no coupling between capacitors other than through the
planes. The mounting inductance is a number you supply; the patch itself already
carries the planes' spreading inductance.

## Target impedance

`target_impedance(voltage, ripple, current_step)` is `V ripple / dI`. The
document's `target` is

- `{"kind": "ripple", "voltage_v", "ripple", "current_step_a", "frequency_hz"}`, or
- `{"kind": "impedance", "impedance_ohms", "frequency_hz"}`,

with `frequency_hz` a `[low, high]` band or `null` for the whole sweep. Band ends
inside the sweep become samples. A load passes when `|Z_loaded[load, load]|` is at
most the target at every sample in the band. Each `TargetCheck` holds the
largest value, its frequency, the margin and the violation bands (first and last
sample of every run above the target).

Only samples are judged. To keep a narrow peak between samples from being
missed, `analyze` adds samples (`refine_frequencies`):

- next to every sample that is a local maximum of a load's `|Z|`, at the
  geometric midpoints of both adjacent intervals, until both neighbours are
  within `tolerance` (default 1 %) of it. A parabola through three such samples
  can exceed the middle one by at most an eighth of that.
- at the midpoint of every interval in the band across which `|Z|` crosses the
  target, until the interval is narrower than 0.1 %.

The procedure is deterministic. It stops at `max_added_frequencies` (default
1000) or the frequency budget; then `refinement["complete"]` is false and the
samples added last went to the highest peaks. Two limits remain, each with an
optional switch (off when absent, see the document fields):

- A peak that no sample hints at (no local maximum among the given samples) is
  not found. `refinement.seed_resonances` adds the bare planes' resonances
  inside the sweep as samples before refining (`"modal"` and `"cavity"`; they
  count against `max_added_frequencies`, lowest first). Components move the
  peaks away from those frequencies, so a seed is a starting point for the
  refinement, not the peak. With 8 samples over 3.5 decades on low-loss planes,
  refinement alone added nothing and left the largest `|Z|` 69 % low; with seeds
  it was within 0.04 % (14 seeds, 68 samples added). Without seeds, give at
  least some tens of samples per decade.
- Between two samples above the target, a narrow dip below it is not searched
  for, so violation bands can be too wide; they do not lose a violation that the
  samples show. `refinement.minima` also refines local minima of samples above
  the target, so a dip that a sample hints at is followed down and splits the
  band where it goes below the target. `output.violation_details` lists for
  every band its sample count, `widest_gap` (largest relative spacing between
  its samples), `minimum_ohms` and `dips`: `"refined"` when the minima were
  refined to completion, else `"unsearched"`. A dip narrower than `widest_gap`
  that no sample shows is not excluded in either case; the result's
  `target.notes` says so whenever the details are listed.

With `"modal"` and `"cavity"` an added sample costs a sum over modes; with
`"direct"` it costs one factorization.

## Saved document `sipi.pdn/1`

Exactly these fields, all required in the saved form (`PdnDocument(...)` fills
the defaults):

| Field | Content |
|---|---|
| `schema` | `"sipi.pdn/1"` |
| `plane_pair` | `outline`, `holes` (list), `separation_m`, `dielectric`, `conductor` |
| `ports` | list of `name`, `shape`, `role`, `model` |
| `frequency_hz` | increasing, above zero |
| `target` | see above, or `null` |
| `solver` | `method` (`modal`, `direct`, `cavity`), `mode_ratio` (3), `cells_per_wavelength` (20), `cavity_lobes` (8), `mesh` = `edge_size_m`, `far_size_m` (`null` = default), `grade` (0.15) |
| `refinement` | `max_added_frequencies` (1000; 0 turns it off), `tolerance` (0.01) |
| `budgets` | `max_nodes` (30000, at most 50000), `max_modes` (400, at most 400), `max_ports` (100, at most 100), `max_frequencies` (5000, at most 5000) |
| `reference_ohms` | reference of the plane network output (50) |
| `output` (optional) | `plane_network` and `violation_details`, both true or false |

Optional fields are written only when given. A document without them has the
same bytes, request identity and result form as before they existed (pinned by
a test); the optional switches of `refinement` are `seed_resonances` and
`minima`. With `output.plane_network` false the result leaves out
`plane_network` and keeps the load impedance, target assessment and diagnostics
(15 kB instead of 0.42 MB for 7 ports at 31 frequencies).

- A shape is `{"polygon": [[x, y], ...]}` or
  `{"circle": {"center": [x, y], "radius_m", "segments"}}`, in metres.
- `dielectric` is a `sipi.dielectric/1` document (`constant`, `debye`,
  `wideband`, `table`). A causal model is recommended; a constant loss tangent
  loads, and the run reports its Kramers–Kronig mismatch as a warning.
- `conductor` is `conductivity_s_per_m` (or `null` for lossless planes),
  `thickness_m` and `surface_impedance` (`"skin"` or `"finite"`, see
  [plane-pair impedance](plane_pair.md#conductor-loss)).

Loading checks every field, the placement of shapes and the budgets that can be
known without a mesh (ports, frequencies), and builds no mesh. Unknown or missing
fields, duplicate JSON keys, nonfinite numbers and booleans as numbers are
refused. `analyze` raises `PdnBudgetError` before the eigenmode solve when the
mesh has more nodes than `max_nodes` or the sweep needs more modes than
`max_modes`, and before any mesh when ports² × the most frequencies the run may
hold (given, band ends, `max_added_frequencies`, capped by `max_frequencies`)
exceeds

- 12,500,000 in any case (100 ports at 1,250 frequencies, 50 at 5,000), or
- 500,000 when the result includes the plane network (22 ports at 1,000
  frequencies, 10 at 5,000); the message names `output.plane_network: false`.

Measured (four cores, `"modal"` unless noted, edge size 0.5 mm for 100 ports):

| Ports × frequencies | Plane network | Time | Peak memory | Result |
|---|---|---|---|---|
| 10 × 400 (`"cavity"`) | yes | 0.7 s | 0.19 GB | 1.8 MB |
| 30 × 5,000 | yes | 5.7 s | 0.94 GB | 202 MB |
| 100 × 200 (`"cavity"`) | yes | 2.1 s | 0.46 GB | 91 MB |
| 45 × 5,000 | no | 5.3 s | 0.84 GB | 0.4 MB |
| 100 × 1,000 | no | 10.0 s | 0.87 GB | 0.1 MB |
| 100 × 5,000 | no | 16.8 s | 3.4 GB | 0.4 MB |

The plane network takes 46 bytes of JSON per complex value, and a run holds
about 68 bytes per port pair and frequency at its peak; the two limits keep a
result below about 23 MB and a run below about 1 GB. The second and third
rows (with the network) and the last row are now refused. With more than 16 ports the
sums over modes use matrix products (100 ports at 200 frequencies with
`"cavity"`: 2.1 s instead of 116 s); at 16 ports or fewer nothing changed. Under `execute_saved` / `sipi run`, the `"direct"` method counts one
evaluation per frequency (given, band ends and `max_added_frequencies`) against
`max_evaluations`; `"modal"` and `"cavity"` are bounded by the document's own
budgets.

The execution result holds `frequency_hz` (given and added), `port_names`,
`port_roles`, `plane_network` (S of the bare planes), `load_ports`,
`load_impedance_ohms`, `target` (value, `passed`, one check per load, `coverage:
"frequency-samples-only"`), `refinement`, `modes`, `mesh` and `diagnostics`
(passivity, Kramers–Kronig mismatch, skin depth, port sizes, warnings).

## Validation (`tests/sipi/test_pdn.py`)

Measured on 2026-11-29, Linux, Python 3.12, pinned engine.

| Case | Reference | Criterion | Measured |
|---|---|---|---|
| P1 finite copper, thin limit, f = 1e-6, 1e-4, 1e-2 × the crossover | `1 / (sigma t) + j omega mu0 t / 3` | 1e-11, 3e-9, 3e-5 | 8.9e-14, 8.9e-10, 8.9e-6 |
| P1 finite copper, thick limit, f = 100 × the crossover | `(1 + j) / (sigma delta)` | 2e-8 | 4.1e-9 |
| P1 strip 100 × 2 mm, both copper models, 10 kHz to 1 GHz | open line in closed form with the same surface impedance, Z21 | 3e-5 | 6.5e-6 |
| P1 regulator 1 mΩ at the far end of the strip, 10 Hz and 100 Hz | `R + 2 L_eff / (sigma t w)` = 48.95 mΩ | 1e-3 | −1.2e-4 (`"skin"` gives 1.08 mΩ) |
| P2 `connect_shunts` | parallel combination; one-shunt closed form | 1e-12 | passed |
| P2 four capacitors and a regulator on a 7-port pair, 60 frequencies | the same circuit joined port by port with `connect_networks` and `lumped_network` | 1e-10 of the largest \|Z\|; 1e-7 entry by entry | 1.8e-12; 1.1e-9 |
| P3 parallel R-L-C peak, Q = 200, 81 samples over four decades | peak value and frequency | within 0.125 %; 9 passes, 18 samples | −7.0e-5; frequency 3.0e-5 |
| P3 document, 60 samples over 5.3 decades | 4990-sample sweep | largest \|Z\| within 2e-3; violation band edges within 4e-3 | +3.5e-4 (165 samples added; the 61 samples alone: −40 %) |
| P4 modal against direct through `execute_saved`, plane with a hole | each other | 1e-3 | 2.3e-4 |

| H1 8 samples over 3.5 decades, low-loss planes, load and open port | 4000-sample sweep with seeds and refinement | with seeds within 2e-3; without: nothing added | +4.0e-4 with seeds; −69.2 % without |
| H1 the same with tan delta 0.02 | the same | with seeds within 2e-3 | −2e-4 and 4 of 5 violation bands; refinement alone −23.1 % and 1 band |
| H1 seeds from the FEM modes | seeds from the closed-form modes | largest \|Z\| 5e-3, its frequency 2e-3 | −1.6e-4, 5.9e-6 |
| H2 `minima` on the P3 document case | 4990-sample sweep | six bands, edges within 4e-3 | six bands, 2.1e-3 (28 more samples) |
| H3 result without the plane network | the result with it | equal apart from that key | equal |
| H3 size limits | refused before meshing | message names the counts and the remedy | passed |
| H3 mode sums by matrix products (20 ports) | the einsum | 1e-10 | 2e-13 |
| H4 document without optional fields | bytes, request id and result keys from before the fields | identical | identical |

In the P3 document case the refined result has five violation bands and the
dense sweep six: the dense sweep finds a dip below the target from 180.5 to
183.2 MHz that lies between two refined samples above it (second limit above).
With `refinement.minima` the dip is found (H2).

## In the browser runtime

Under Pyodide 314.0.8 on Node 22 (Python 3.14, wasm32, numpy 2.4.6, scipy
1.18.0, shapely from the same distribution; `array-api-compat`, galerkin,
meshine and sipi as pure-Python sources) the code ran unchanged, sparse
eigenmode solve included, with the same numbers as the native run. Measured on
2026-11-29:

| Case | Native | Pyodide |
|---|---|---|
| Import of `sipi.pdn` | 0.7 s | 4.1 s |
| The example (5 ports, 5822 nodes, 14 modes, 200 + 82 frequencies) | 0.74 s | 1.3 to 1.8 s |
| The same pair to 3 GHz on 31246 nodes: mesh | 2.9 s | 5.0 s |
| ...: 400-frequency modal sweep (103 modes) | 4.4 s | 15.9 s |
| ...: 200 more frequencies on the same modes | 0.012 s | 0.030 s |
| Memory | 0.35 GB peak | 0.58 GB wasm heap (1.06 GB process) |

Loading numpy, scipy and shapely took 4.5 s. This was Node, not a browser, and a
single run of each case.

## Limits

- One plane pair; no vias, no other layers. A component is an ideal series
  branch at one port.
- The regulator is a linear output impedance; its control loop and the load's
  current spectrum are not modelled.
- The judgement covers the samples (given and added), not a continuous band.
- Limits of the plane model itself are on the [plane-pair page](plane_pair.md#limits).
