# Saved circuit inputs

[한국어](../../locales/ko/pages/packages/sipi/circuit_document.md)

[Saved network transformations](network_document.md) are also accepted as `network-transform` inputs.
[Saved network assembly](network_assembly.md) is accepted as `network-assembly`.

[Overview](overview.md) · [Terminations](termination.md) · [Touchstone](touchstone.md)

`CircuitDocument` in `sipi.circuit_document` stores the network definition,
excitation and all explicit source/load impedances in strict `sipi.circuit/1`
JSON. It runs the existing line and termination engines. It introduces no new
material model, file I/O, network access or UI.

```python
from sipi.circuit_document import CircuitDocument

network = dict(kind='rlgc', frequency_hz=[0, 1e6, 1e9],
    R=[[10]], L=[[400e-9]], G=[[0]], C=[[100e-12]],
    length_m=1, reference_ohms=50, names=['signal'])
doc = CircuitDocument(network,
    excitation={'kind': 'sources', 'voltages': {'near:signal': 1}},
    terminations={'near:signal': 50, 'far:signal': 100})
restored = CircuitDocument.loads(doc.dumps())
result = restored.analyze()
# DC: source 1 V, total series resistance 160 ohms.
# result.response.voltage[0] = [0.6875, 0.625] V
# result.response.current[0] = [0.00625, -0.00625] A (into network)
# result.response.network_power[0] = 0.000390625 W
```

At DC this is a 1 V source in a 160 Ω series circuit. The terminal voltages are
`[0.6875, 0.625]` V, the currents into the network are `[0.00625, -0.00625]` A,
and `network_power[0]` is 0.000390625 W.

## Schema

The top-level object has exactly `schema`, `network`, `excitation`, `terminations`.
`schema` is `"sipi.circuit/1"`. Every object rejects unknown or missing fields;
JSON duplicate keys and NaN/Infinity are rejected. `from_dict` accepts JSON values,
not Python complex numbers, NumPy arrays or non-string object keys. No text is
executed. `to_dict()` returns a fresh copy; construction snapshots all inputs.

`network` is exactly one of:

| `kind` | Other required keys | Meaning |
|---|---|---|
| `rlgc` | `frequency_hz`, `R`, `L`, `G`, `C`, `length_m`, `reference_ohms`, `names` | Existing uniform-line API; explicit conductor name array, SI RLGC, scalar common reference |
| `touchstone` | `text`, `ports`, `port_names` | Embedded supported single-ended Touchstone S text; positive integer count and explicit name array, in file order |
| `transmission-line` | `document` | Complete [shared-mesh line document](line_model.md), including its schema; explicit perfect/surface conductor choice |
| `volume-line` | `document` | Complete [matched finite-metal/dielectric document](volume_line.md), including its schema and all volume mesh settings |
| `network-transform` | `document` | Complete [saved transformation sequence](network_document.md), including an optional assembly source |
| `network-assembly` | `document` | Complete [saved explicit assembly](network_assembly.md), with final current port metadata |
| `lumped-network` | `document` | Complete [passive RLC branch input](lumped_network.md); no geometry extraction |

The first two kinds hold supplied network data. The two line kinds retain the geometry,
materials, sampling, length and reference; they extract RLGC/S during `analyze()`.
Resolved nested defaults are saved by the original document validators. Sources
and loads are checked against the documented port names and frequency count
**before meshing**. The result's actual port order and frequency samples must
match those inputs. Input acceptance does not bypass later extraction failures.

Nested `transmission-line` inputs accept both version 1 and version 2. Version 2
retains the explicit [smooth, Hammerstad or causal-Huray selection](roughness.md),
along with the dielectric dispersion, sphere populations and resolved mesh.
The outer circuit schema remains `sipi.circuit/1`; it does not downgrade the
inner schema or flatten roughness into frequency-independent resistance.
[Loaded rough-line example](../../../examples/sipi/loaded_rough_line.py) saves
and restores a dispersive coupled line with complex mismatched loads, then
computes NEXT/FEXT against the actual incident voltage. Its limits remain
frequency-domain ratios, not peak-time crosstalk or measured coupon accuracy.

`excitation` has one of two exact shapes:

- `{"kind":"sources", "voltages":{...}}`: nonempty map of port names to
  Thevenin peak voltages in V; multiple sources and zero excitation are supported.
- `{"kind":"crosstalk", "aggressor":"...", "near_victim":"...", "far_victim":"..."}`:
  three distinct explicit names. It uses a 1 V peak Thevenin source at the
  aggressor and the incident-voltage normalization in the termination contract.

`terminations` is a map, possibly empty, of names to finite passive impedances in
Ω. A missing port uses its own reference impedance. An absent source is zero.
Zero impedance is supported. Opens/infinity, active negative resistance, coupled
load matrices, nonlinear drivers and automatic physical pairing are unsupported.

A source or impedance value is a finite real scalar/length-F array, or
`{"real":..., "imag":...}` with both components finite real scalars or both
length-F arrays of the same shape. Booleans, strings and null are not numbers.
Scalars apply at every frequency. Canonical output writes all complex values as
explicit real/imag objects; it never serializes language-specific complex syntax.

## Version 2: default panel lines

Each nested `sipi.transmission-line/8` below may also be a [`sipi.transmission-line/9`](default_line.md#version-9-the-recovered-method-by-name), including one that names `volume-p1-recovered`; its recovery controls are written into the saved document and the line runs unchanged, bit-identical to the line alone. Older versions refuse /9 as they refuse /8.

Explicit `sipi.circuit/2` has exactly the fields of version 1. Its
`transmission-line` network also accepts a
[`sipi.transmission-line/8`](default_line.md) document, whose conductor
currents default to the panel method. It also accepts a nested
[`sipi.network-assembly/2`](network_assembly.md) or
[`sipi.network-transforms/3`](network_document.md) that contains one. Normalization writes the line's
`current_method` and, for the panel method, its panel controls into the saved
circuit, without a field solve. Analysis runs that line document unchanged: the
extracted network, R/L/G/C and terminal response are bit-identical to analyzing
the same transmission-line/8 on its own and terminating its network.

Version 1 is unchanged and keeps refusing a nested transmission-line/8,
network-assembly/2 or network-transforms/3 with a `nested ... requires`
message, including a transmission-line/8 inside a version-1 assembly or a
version-1 or 2 transformation. A version-2 circuit without transmission-line/8
normalizes to the version-1 content with only the schema name changed and
gives the same results. Lines 1 to 7 are accepted by both versions.

<!-- example: not run, fragment, line8 is a transmission-line/8 document prepared as on the default-line page -->
```python
from sipi.circuit_document import CircuitDocument

circuit = CircuitDocument(dict(kind='transmission-line', document=line8.to_dict()),
    excitation={'kind': 'sources', 'voltages': {'near:signal': 1}},
    terminations={'far:signal': 100}, schema='sipi.circuit/2')
```

## Version 3: transmission-line/10

Explicit `sipi.circuit/3` is `sipi.circuit/2` that also admits a nested [`sipi.transmission-line/10`](default_line.md#version-10-per-face-roughness-between-two-grounds), and a nested [`sipi.network-assembly/3`](network_assembly.md) or [`sipi.network-transforms/4`](network_document.md) that contains one. A per-face stripline line runs unchanged, bit-identical to the line alone. Versions 1 and 2 keep refusing /10 with `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`, so their saved documents and results do not change. A version-3 document without /10 is the version-2 document with only the schema name changed.

## Version 4: stored results (network-result)

Explicit `sipi.circuit/4` is `sipi.circuit/3` that also reads a `network-result` network: a stored network as Touchstone text (`touchstone`: `text`, `ports`, `port_names`) with its origin (`provenance`: `node`, `definition_sha256`, `request_id`, recorded and checked for form only). It is read exactly as a `touchstone` input, so results are bit-identical to the same document with that Touchstone network. It also nests network-assembly/4 and /5 and network-transforms/5. Versions 1 to 3 refuse it with `network-result requires circuit/4, network-assembly/5, network-transforms/5 or network-band/4`, so their documents and results do not change. The [project graph](project_graph.md#result-references-stage-1) writes these inputs from the current result of another node.

## Execution and outputs

`CircuitDocument.from_dict(data)` and `.loads(text)` validate inputs.
`.dumps()` returns deterministic sorted JSON; `.to_dict()` copies it.
`.analyze()` returns `CircuitResult`:

- `input_json`: exact canonical input used for this calculation.
- `response`: `TerminatedNetwork`, including terminal V/I, waves, source/load
  arrays, power and residual diagnostics with the original peak/DC conventions.
- `network`: that response's network snapshot.
- `crosstalk`: `Crosstalk` for that excitation, otherwise `None`.
- `extraction`: the line result for a geometry-backed kind, the transformation
  result for network-transform, the assembly result for network-assembly, otherwise
  `None`; original component diagnostics remain nested.

Exceptions from mesh, material, skin-resolution, conditioning and residual checks
remain failures; no partial-success fallback, extrapolation or silent model change
is introduced. This is an **input** schema, not a persistent result format.
Input identity alone does not make different engine versions bitwise identical.

## Verification and reproduction

```sh
OPENPHYSICS_REQUIRE_CROSSCHECK=1 python -m pytest -q tests/sipi/test_circuit_document.py
python -m pytest -q tests/sipi/test_default_line_containers.py
python examples/sipi/circuit_document.py
```

The DC circuit above is checked against an independent series-resistor solution
at relative tolerance 1e-10. Four input routes are restored from JSON and checked
against their direct APIs: S absolute difference <=1e-12, terminal V/I relative
1e-10; the deliberately nonreciprocal four-port fixture also checks NEXT/FEXT
absolute difference <=1e-12 and unequal references. Tests cover complex arrays,
multiple sources, input isolation, duplicate/unknown fields, invalid ports before
meshing and propagation of the finite-metal skin-depth rejection.

The version-2 composition checks exercise all three roughness choices with
both source and crosstalk excitation. Nested inputs, including dispersion and
mesh settings, survive replay; S uses absolute 1e-12, terminal V/I relative
1e-10 and NEXT/FEXT absolute 1e-12. Invalid or mixed-version roughness inputs
and forbidden DC surface inputs must fail before meshing.

On Linux, Python 3.12.14, NumPy 2.5.4 and SciPy 1.18.1 (2026-10-30),
all 57 circuit-document checks and 648 related SIPI/documentation/reference
checks passed without skips. The loaded rough-line example also executed.
This is local engine verification, not a full-repository or deployment check.

Those direct-API checks verify composition and serialization, not independent
physics accuracy. Use the linked line, material, network and termination contracts
for their analytical/reference-tool acceptance and geometry/frequency limits.
No measurement agreement or browser/portable execution is established by these
Python checks. [Executable example](../../../examples/sipi/circuit_document.py).

## Version 5: transmission-line/11

Explicit `sipi.circuit/5` is `sipi.circuit/4` that also admits a nested [`sipi.transmission-line/11`](default_line.md#version-11-per-face-roughness-on-a-microstrip), and a nested [`sipi.network-assembly/6`](network_assembly.md) or [`sipi.network-transforms/6`](network_document.md) that contains one. A per-face microstrip line runs unchanged, bit-identical to the line alone. Versions 1 to 4 keep refusing /11 with `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`, so their saved documents and results do not change. A version-5 document without /11 is the version-4 document with only the schema name changed.

## Version 6: transmission-line/12

Explicit `sipi.circuit/6` is `sipi.circuit/5` that also admits a nested [`sipi.transmission-line/12`](default_line.md#version-12-corner-power-face-panels-on-a-microstrip), and a nested [`sipi.network-assembly/7`](network_assembly.md) or [`sipi.network-transforms/7`](network_document.md) that contains one. A microstrip with per-face metals on corner-power panels runs unchanged, bit-identical to the line alone. Versions 1 to 5 keep refusing /12 with `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`, so their saved documents and results do not change. A version-6 document without /12 is the version-5 document with only the schema name changed.

## Version 7: transmission-line/13

Explicit `sipi.circuit/7` is `sipi.circuit/6` that also admits a nested [`sipi.transmission-line/13`](default_line.md#version-13-three-extrapolation-levels-on-a-microstrip), and a nested [`sipi.network-assembly/8`](network_assembly.md) or [`sipi.network-transforms/8`](network_document.md) that contains one. A microstrip with per-face metals on three-level corner-power panels runs unchanged, bit-identical to the line alone. Versions 1 to 6 keep refusing /13 with `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`, so their saved documents and results do not change. A version-7 document without /13 is the version-6 document with only the schema name changed.

## Version 8: transmission-line/14

Explicit `sipi.circuit/8` is `sipi.circuit/7` that also admits a nested
[`sipi.transmission-line/14`](default_line.md#version-14-metal-bands-of-the-bottom-plane)
(and, where this container nests them, `sipi.network-assembly/9` or `sipi.network-transforms/9`
holding one); it runs unchanged. Versions 1 to 7 keep refusing /14 with `nested transmission-line/14 requires
circuit/8, network-assembly/9, network-transforms/9, network-band/8 or line-length-design/8`,
so their saved documents and results do not change.
