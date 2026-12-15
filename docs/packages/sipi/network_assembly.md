# Saved network assembly

[한국어](../../locales/ko/pages/packages/sipi/network_assembly.md)

`NetworkAssemblyDocument` stores a starting component and ordered connections to
new components. It reuses [named wiring and ideal junctions](named_connections.md),
existing line extraction, and the strict input contracts of supplied networks.

```python
from sipi import NetworkAssemblyDocument, NetworkTransformDocument

frequency = [0, 1e9, 5e9, 10e9]
node = dict(kind='ideal-junction', frequency_hz=frequency,
            port_names=['input', 'output', 'branch'], reference_ohms=50)
stub = dict(kind='rlgc', frequency_hz=frequency,
            R=[[0]], L=[[250e-9]], G=[[0]], C=[[100e-12]],
            length_m=.01, reference_ohms=50, names=['stub'])
assembly = NetworkAssemblyDocument(node, connections=[
    dict(network=stub, ports=[['branch', 'near:stub']]),
])
loaded = NetworkTransformDocument(
    dict(kind='network-assembly', document=assembly.to_dict()),
    operations=[dict(kind='terminate-ports', loads={'far:stub': 'open'})],
)
result = NetworkTransformDocument.loads(loaded.dumps()).analyze()
# result.network: input/output ports with a 1 cm open shunt stub.
```

The result is a network with the ports `input` and `output` and a 1 cm open shunt stub.

`NetworkAssemblyDocument.analyze()` returns a `NetworkAssemblyResult`: the
assembled `network`, the exact `input_json`, and the component `source_networks`
and `extractions` in input order.

## Contract

The schema is `sipi.network-assembly/1`, with exactly `schema`, `network` and
`connections`. A component is an existing `rlgc`, inline `touchstone`,
`transmission-line`, `volume-line` or [lumped-network](lumped_network.md)
[network input](circuit_document.md), or an
`ideal-junction` with exactly `kind`, `frequency_hz`, `port_names` and
`reference_ohms`. A junction needs an explicit array of at least two unique names;
the positive real reference is a scalar or per-port array, saved as a full array.
Components cannot contain another assembly or transformation. No file paths,
URLs, expressions, inferred geometry or recursive plans are accepted.

`connections` has 1–32 objects. Each requires `network` for the new component and
`ports`, a nonempty array of `[current_port, new_component_port]` pairs. Optional
`port_names` explicitly renames **all** remaining outputs. No port can appear in
two pairs; at least one external port must remain after every join. Current ports
mean the output of all previous joins. Consumed names cannot be used again.
Output order is remaining current ports, then remaining new-component ports.
Canonical JSON always saves that entire output name array, including defaults.
Provide names when the defaults collide. This is ordered network construction,
not implicit name matching or a global netlist with automatic port inference.

All frequency samples must match exactly. Each connected pair must have identical
positive real references. There is no interpolation or automatic renormalization.
Invalid wiring, reference mismatch and final circuit port names fail before
meshing. Explicit RLGC and Touchstone parsing may construct numerical networks.
Duplicate JSON keys, unknown/missing fields, unsupported versions, nonfinite
numbers and boolean numbers are rejected. Inputs are copied. `to_dict()` returns
a fresh map; `frequency` and `z_ref` return read-only copies; `port_names` is the
final tuple. Record the exact commit and wheel hash for unreleased builds.

`analyze()` extracts each geometry component once per invocation, then applies
the existing connection solver. The result holds `network`, canonical `input_json`,
and tuples `source_networks` and `extractions` in input order: starting component,
then each added component. A supplied network or junction has `None` extraction;
a geometry input retains its original diagnostic result. Failures propagate
without returning a partial assembly or changing numerical/model gates.

Both `CircuitDocument` and `NetworkTransformDocument` accept
`{"kind":"network-assembly", "document":assembly.to_dict()}`. An assembly may
therefore be reduced or renormalized, then driven through the existing circuit
schema. Conversely, an assembly component cannot be a transformed network.
The circuit result retains the assembly (or transformation containing it) in
`extraction`. Older readers reject the new kind. Existing schemas keep their
previous field meanings; this is an input format, not persistent results.

## Version 2: default panel lines

Each nested `sipi.transmission-line/8` below may also be a [`sipi.transmission-line/9`](default_line.md#version-9-the-recovered-method-by-name), including one that names `volume-p1-recovered`; its recovery controls are written into the saved document and the line runs unchanged, bit-identical to the line alone. Older versions refuse /9 as they refuse /8.

Explicit `sipi.network-assembly/2` has the fields of version 1. Its
`transmission-line` components also accept a
[`sipi.transmission-line/8`](default_line.md) document; normalization writes
the line's method and panel controls without a field solve, and analysis runs
that line unchanged, so each source network is bit-identical to the line alone.
Version 1 is unchanged and refuses transmission-line/8 components. A version-2
assembly can be nested in `sipi.circuit/2` and `sipi.network-transforms/3`;
older circuits and transformations refuse it.

## Version 3: transmission-line/10

Explicit `sipi.network-assembly/3` is `sipi.network-assembly/2` that also admits a nested [`sipi.transmission-line/10`](default_line.md#version-10-per-face-roughness-between-two-grounds) as a component. A per-face stripline line runs unchanged, bit-identical to the line alone. Versions 1 and 2 keep refusing /10 with `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`, so their saved documents and results do not change. A version-3 document without /10 is the version-2 document with only the schema name changed.

## Version 4: vias

Explicit `sipi.network-assembly/4` is version 3 (including transmission-line/10)
that also admits via components, `{"kind": "via", "document": ...}` with a
[`sipi.via/1`](via.md) or [`sipi.differential-via/1`](via_pair.md) document.
Its ports are `entry`, `exit` (single) or `entry_p`, `entry_n`, `exit_p`,
`exit_n` (pair), at the document's `reference_ohms`. Parsing checks the via
completely, including its frequency samples against `f_max`, and refuses a
higher frequency before any mesh with the via's own rule; normalization
writes the via document canonically. Analysis runs that via document
unchanged, so its source network and `extractions` entry (a `ViaResult` or
`DifferentialViaResult`) equal the via alone, bit for bit.

<!-- example: not run, fragment; examples/sipi/via_channel.py runs the full channel -->
```python
channel = NetworkAssemblyDocument(line_near, schema='sipi.network-assembly/4', connections=[
    dict(network={'kind': 'via', 'document': via_document.to_dict()}, ports=[['far:signal', 'entry']]),
    dict(network=line_far, ports=[['exit', 'near:signal']]),
])
```

Versions 1-3, and every circuit, transformation, band and length-design
version, refuse via components and a nested version-4 assembly
(`nested via/1 requires network-assembly/4`), so documents they accept and
their results are unchanged. `sipi.via/1` and `sipi.differential-via/1` are
also saved inputs on their own: shared execution returns the network and the
via's `record()`. See `examples/sipi/via_channel.py` for a line + via + line
channel (S21, reflection) and a coupled pair with a differential via (Sdd21,
Scd21).

## Version 5: stored results (network-result)

Explicit `sipi.network-assembly/5` is `sipi.network-assembly/4` that also reads a `network-result` network: a stored network as Touchstone text (`touchstone`: `text`, `ports`, `port_names`) with its origin (`provenance`: `node`, `definition_sha256`, `request_id`, recorded and checked for form only). It is read exactly as a `touchstone` input, so results are bit-identical to the same document with that Touchstone network. A network-result can be the starting network or a connection network; vias are admitted as in version 4. Vias enter other containers only inside an assembly: circuit/4, network-transforms/5 and network-band/4 nest network-assembly/4 and /5, while the via documents themselves are admitted only by network-assembly/4 and /5. Versions 1 to 4 refuse it with `network-result requires circuit/4, network-assembly/5, network-transforms/5 or network-band/4`, so their documents and results do not change. The [project graph](project_graph.md#result-references-stage-1) writes these inputs from the current result of another node.

## Checks and limits

Saved open/short shunt stubs reproduce analytic driven voltages and currents at
DC, quarter-wave and half-wave with absolute tolerance `1e-12`. A two-stub circuit
with finite complex loads is compared against scikit-rf 2.2.0 ideal media and
connections at maximum absolute S error `1e-10`. Tests cover crossed Touchstone
wiring, explicit renaming, snapshots, 32/33-join bounds, invalid metadata, singular
analysis and exact JSON replay. For both geometry input kinds, parsing uses zero
meshes and analysis meshes each component once, retaining diagnostic results.

These checks validate composition of established models. Ideal nodes contribute
no physical junction, via, pad or three-dimensional stub-transition parasitics.
The underlying line material/quasi-TEM limits and connection conditioning guards
remain in force. There is no additional measured-board, time-domain, FEM mesh
convergence or new-platform accuracy claim.

[Transforms](network_document.md) · [Driven circuits](circuit_document.md)

## Version 6: transmission-line/11

Explicit `sipi.network-assembly/6` is `sipi.network-assembly/5` (vias and network-result included) that also admits a nested [`sipi.transmission-line/11`](default_line.md#version-11-per-face-roughness-on-a-microstrip) as a component. A per-face microstrip line runs unchanged, bit-identical to the line alone. Versions 1 to 5 keep refusing /11 with `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`, so their saved documents and results do not change. A version-6 document without /11 is the version-5 document with only the schema name changed.

## Version 7: transmission-line/12

Explicit `sipi.network-assembly/7` is `sipi.network-assembly/6` that also admits a nested [`sipi.transmission-line/12`](default_line.md#version-12-corner-power-face-panels-on-a-microstrip) as a component. A microstrip with per-face metals on corner-power panels runs unchanged, bit-identical to the line alone. Versions 1 to 6 keep refusing /12 with `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`, so their saved documents and results do not change. A version-7 document without /12 is the version-6 document with only the schema name changed.

## Version 8: transmission-line/13

Explicit `sipi.network-assembly/8` is `sipi.network-assembly/7` that also admits a nested [`sipi.transmission-line/13`](default_line.md#version-13-three-extrapolation-levels-on-a-microstrip) as a component. A microstrip with per-face metals on three-level corner-power panels runs unchanged, bit-identical to the line alone. Versions 1 to 7 keep refusing /13 with `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`, so their saved documents and results do not change. A version-8 document without /13 is the version-7 document with only the schema name changed.

## Version 9: transmission-line/14

Explicit `sipi.network-assembly/9` is `sipi.network-assembly/8` that also admits a nested
[`sipi.transmission-line/14`](default_line.md#version-14-metal-bands-of-the-bottom-plane)
(and, where this container nests them, `sipi.network-assembly/9` or `sipi.network-transforms/9`
holding one); it runs unchanged. Versions 1 to 8 keep refusing /14 with `nested transmission-line/14 requires
circuit/8, network-assembly/9, network-transforms/9, network-band/8 or line-length-design/8`,
so their saved documents and results do not change.
