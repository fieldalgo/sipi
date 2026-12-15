# Saved network transformations

[한국어](../../locales/ko/pages/packages/sipi/network_document.md)

Explicit [version 2](saved_fixtures.md) also saves cascade and known-fixture removal.
Version 1 below remains the constructor default and keeps its canonical inputs.

`NetworkTransformDocument` stores one network input and an ordered sequence of
reference changes and passive port reductions. Existing line extraction and
network APIs perform the calculations; saving a sequence adds no new physics.

```python
from sipi import NetworkTransformDocument
source = dict(kind='rlgc', frequency_hz=[0, 1e9, 5e9],
              R=[[0]], L=[[250e-9]], G=[[0]], C=[[100e-12]],
              length_m=.01, reference_ohms=50, names=['trace'])
plan = NetworkTransformDocument(source, operations=[
    dict(kind='renormalize', reference_ohms=[75, 120]),
    dict(kind='terminate-ports', loads={'far:trace': 'open'}),
])
result = NetworkTransformDocument.loads(plan.dumps()).analyze()
# result.network has one port, near:trace, referenced to 75 ohms.
```

The result has one port, `near:trace`, referenced to 75 Ω.

The strict schema `sipi.network-transforms/1` has exactly `schema`, `network`
and `operations`. The base network uses the existing [circuit network input
contracts](circuit_document.md): `rlgc`, inline `touchstone`,
`transmission-line`, `volume-line`, [lumped-network](lumped_network.md), or [network-assembly](network_assembly.md).
Their complete input and validity
requirements are preserved. A transformation cannot itself be a base network;
there are no recursive plans, file paths, URLs, expressions or network access.

`operations` contains 1–32 objects, in execution order:

| `kind` | Other required fields | Meaning |
|---|---|---|
| `renormalize` | `reference_ohms` | Positive real scalar or one reference per current port; canonical JSON saves the full vector |
| `terminate-ports` | `loads` | Nonempty map from current port names to open, short or finite passive impedances; at least one port must remain |

An open/short load uses the literal string `"open"`/`"short"`. Finite loads
use a real number or `{ "real": ..., "imag": ... }`, with both components
scalar or both arrays of length F. Canonical JSON saves both components even
for real values. Negative resistance is rejected. No omitted port is loaded.
Names and reference-vector sizes are checked **after each preceding step**.
There is no automatic reorder, interpolation, model selection or port mapping.

Unknown/missing fields, duplicate JSON keys, nonfinite values, boolean numbers,
unsupported versions and malformed intermediate port selections are errors.
Inputs and accessor outputs are copied; `frequency` and final `z_ref` are read-only and
`port_names` is a tuple for the final network. `to_dict` returns a fresh map.
Parsing validates input metadata without a geometry mesh. Existing explicit
RLGC/Touchstone parsing may perform numerical network construction.

`analyze()` extracts the base network once, then applies
`LineNetwork.renormalized` and `terminate_ports` in order. The returned
`NetworkTransformResult` holds `network`, `source_network`, exact canonical
`input_json`, and `extraction` (the original line or assembly result, or None for
an explicit network). Singular feedback, conditioning, mesh and material errors propagate;
there is no partial-success result or silent step removal.

Existing `CircuitDocument` accepts
`network={"kind":"network-transform", "document":plan.to_dict()}`. Its
source/load names address the **final** ports; removed ports are rejected
before extraction. `CircuitResult.extraction` then holds the transformation
result, whose `extraction` holds the original line or assembly result.
Existing circuit schema/version semantics remain unchanged. Older readers
reject the new kind; record the SIPI version with saved inputs.

`tests/sipi/test_network_document.py` checks lossless open/short line reflection,
unequal-reference transformations in both valid orders and independently
derived driven terminal voltages/currents to absolute 1e-12. A nonreciprocal
Touchstone source with complex load and repeated reference changes must agree
with scikit-rf 2.2.0 renormalize/connect to absolute 1e-10. Both geometry source
kinds must mesh/extract once, while parsing must not mesh. Snapshot/replay,
budgets, malformed inputs, removed names and analysis failure are tested.
These are composition checks; they do not add geometry accuracy, 3D via/stub
physics, time-domain support, GUI linkage or new platform validation.

## Version 3: default panel lines

Each nested `sipi.transmission-line/8` below may also be a [`sipi.transmission-line/9`](default_line.md#version-9-the-recovered-method-by-name), including one that names `volume-p1-recovered`; its recovery controls are written into the saved document and the line runs unchanged, bit-identical to the line alone. Older versions refuse /9 as they refuse /8.

Explicit `sipi.network-transforms/3` has the fields and operations of version 2.
Its base network and fixtures also accept a
[`sipi.transmission-line/8`](default_line.md) document, and its base may be a
`sipi.network-assembly/2`. The line runs unchanged, so the source and fixture
networks are bit-identical to the line alone. Versions 1 and 2 are unchanged
and refuse both; `sipi.circuit/2` admits a version-3 transformation and
`sipi.circuit/1` refuses it.

[Port reduction](port_reduction.md) · [Reference changes](network.md)

## Version 4: transmission-line/10

Explicit `sipi.network-transforms/4` is `sipi.network-transforms/3` that also admits a nested [`sipi.transmission-line/10`](default_line.md#version-10-per-face-roughness-between-two-grounds) as an input or fixture, and a nested [`sipi.network-assembly/3`](network_assembly.md) source. A per-face stripline line runs unchanged, bit-identical to the line alone. Versions 1 to 3 keep refusing /10 with `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`, so their saved documents and results do not change. A version-4 document without /10 is the version-3 document with only the schema name changed.

## Version 5: stored results (network-result)

Explicit `sipi.network-transforms/5` is `sipi.network-transforms/4` that also reads a `network-result` network: a stored network as Touchstone text (`touchstone`: `text`, `ports`, `port_names`) with its origin (`provenance`: `node`, `definition_sha256`, `request_id`, recorded and checked for form only). It is read exactly as a `touchstone` input, so results are bit-identical to the same document with that Touchstone network. A network-result can be the source or a cascade/de-embedding fixture; it also nests network-assembly/4 and /5. Versions 1 to 4 refuse it with `network-result requires circuit/4, network-assembly/5, network-transforms/5 or network-band/4`, so their documents and results do not change. The [project graph](project_graph.md#result-references-stage-1) writes these inputs from the current result of another node.

## Version 6: transmission-line/11

Explicit `sipi.network-transforms/6` is `sipi.network-transforms/5` that also admits a nested [`sipi.transmission-line/11`](default_line.md#version-11-per-face-roughness-on-a-microstrip) as an input or fixture, and a nested [`sipi.network-assembly/6`](network_assembly.md) source. A per-face microstrip line runs unchanged, bit-identical to the line alone. Versions 1 to 5 keep refusing /11 with `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`, so their saved documents and results do not change. A version-6 document without /11 is the version-5 document with only the schema name changed.

## Version 7: transmission-line/12

Explicit `sipi.network-transforms/7` is `sipi.network-transforms/6` that also admits a nested [`sipi.transmission-line/12`](default_line.md#version-12-corner-power-face-panels-on-a-microstrip) as an input or fixture, and a nested [`sipi.network-assembly/7`](network_assembly.md) source. A microstrip with per-face metals on corner-power panels runs unchanged, bit-identical to the line alone. Versions 1 to 6 keep refusing /12 with `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`, so their saved documents and results do not change. A version-7 document without /12 is the version-6 document with only the schema name changed.

## Version 8: transmission-line/13

Explicit `sipi.network-transforms/8` is `sipi.network-transforms/7` that also admits a nested [`sipi.transmission-line/13`](default_line.md#version-13-three-extrapolation-levels-on-a-microstrip) as an input or fixture, and a nested [`sipi.network-assembly/8`](network_assembly.md) source. A microstrip with per-face metals on three-level corner-power panels runs unchanged, bit-identical to the line alone. Versions 1 to 7 keep refusing /13 with `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`, so their saved documents and results do not change. A version-8 document without /13 is the version-7 document with only the schema name changed.

## Version 9: transmission-line/14

Explicit `sipi.network-transforms/9` is `sipi.network-transforms/8` that also admits a nested
[`sipi.transmission-line/14`](default_line.md#version-14-metal-bands-of-the-bottom-plane)
(and, where this container nests them, `sipi.network-assembly/9` or `sipi.network-transforms/9`
holding one); it runs unchanged. Versions 1 to 8 keep refusing /14 with `nested transmission-line/14 requires
circuit/8, network-assembly/9, network-transforms/9, network-band/8 or line-length-design/8`,
so their saved documents and results do not change.
