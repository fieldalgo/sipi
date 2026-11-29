# Project graph (experimental, stage 0)

[한국어](../../locales/ko/pages/packages/sipi/project_graph.md) · [Saved projects](project.md) · [Requests](execution_request.md) · [Execution records](execution_record.md)

`sipi.project_graph` is the pure core for connecting saved documents inside a
project. It is not exported from the `sipi` package, has no saved schema of its
own, and may change. `sipi.project/1` and every existing document schema are
unchanged. It performs no file I/O, starts no process and solves no fields;
executing a node is the host's call to the existing `SavedExecutionRequest`.

## References

A node holds one saved document. Anywhere a nested saved document goes, the
document may instead hold a reference to another node:

```json
{"$ref": {"node": "line", "mode": "definition"}}
```

`"$ref"` must be the only key of its object, `node` a node ID
(`[A-Za-z0-9._:-]{1,128}`) and `mode` either `definition` or `result`. A node
itself is never a reference. Unknown nodes, cycles (`reference cycle: a -> b -> a`),
other modes and malformed references are refused when the graph is built.
Existing document readers keep refusing `$ref`; it never reaches an engine schema.

## Where a reference stands

SIPI nests documents in two shapes, and a reference replaces the document in
either one:

| Slot | Written by the downstream node |
|---|---|
| Network input (circuits, network assemblies and their connections, transformations, bands, length designs) | `{"kind": "transmission-line", "document": {"$ref": ...}}` |
| Direct field (`cross_section` of a line, `line` of a panel or method line, `study`, `startup`, ...) | `"cross_section": {"$ref": ...}` |

The slot wrapper, for example the network `kind`, stays in the downstream
document; nothing is wrapped implicitly. Network kinds are those of the
existing readers: `transmission-line`, `volume-line`, `lumped-network`,
`network-assembly` and `network-transform` (singular, for
`sipi.network-transforms/N`). A reference in the wrong slot (a cross-section as
a `transmission-line` network, a line as a `volume-line`) is refused by the
existing reader when the node is resolved.

## Resolution, identity and status

- `graph.resolve(node)` inlines each `definition` reference with the upstream
  node's canonical document, recursively, and normalizes the result with the
  existing reader. The result is the self-contained nested document SIPI
  already accepts, with no `$ref` left.
- `graph.request(node)` is the `SavedExecutionRequest` of that document with the
  node's controls (`max_input_bytes`, `max_evaluations`, `diagnostics`;
  defaults of `SavedExecutionRequest`). Its request ID is the request ID of the
  same document written by hand.
- `graph.definition_sha256(node)` is a Merkle hash of the canonical input and,
  for each reference, its JSON pointer, target, mode and the target's own hash.
  Key order, number spelling and defaults that the readers write do not change
  it; any meaningful upstream change changes every downstream hash.
- `graph.bind(node, record)` checks that a `SavedExecutionRecord` was run for
  the node's current request and keeps the definition hash with it.
- `graph.status(results, artifacts=...)` gives each node `current`, `stale` or
  `none`. `stale` says `definition-changed` (no bound result has the current
  definition) or `engine-changed` (one has, but its host-declared artifacts
  differ from `artifacts`, in the item form of execution records). Results are
  never removed, so undoing an edit makes the old result current again.
- `graph.plan(targets, results, artifacts=...)` lists the nodes to run, upstream
  first, so every target is current. A `definition` upstream is inlined into the
  downstream run and is not run for it; a `result` upstream must be current
  first.

```python
from sipi.project_graph import ProjectGraph

graph = ProjectGraph({
    'section': cross_section_document,
    'line': dict(line_document, cross_section={'$ref': {'node': 'section', 'mode': 'definition'}}),
    'circuit': dict(circuit_document, network={'kind': 'transmission-line',
        'document': {'$ref': {'node': 'line', 'mode': 'definition'}}}),
})
request = graph.request('circuit')          # same request ID as the nested circuit
graph.plan(['circuit'], results, artifacts=engine)
```

## Limits

Checked when a graph is built, each with a message naming the limit:

| Limit | Value | Message |
|---|---|---|
| Nodes | 1 to 256 | `a project graph needs 1..256 nodes` |
| Canonical size of all node documents | `max_graph_bytes`, default 16 MiB, at most 64 MiB (as saved projects) | `... more than max_graph_bytes ...` |
| One node document | its own `max_input_bytes` (default 262144, as requests) | `node X: document of N canonical bytes exceeds its max_input_bytes` |
| Longest reference path | 32 nodes (real nesting is a few levels) | `node X: reference path of N nodes exceeds 32` |

A resolved document is also held to its node's `max_input_bytes` by the
existing reader (`saved input exceeds max_input_bytes`), so a node that inlines
large upstream documents needs a larger limit in its controls.

## Cost

The graph is immutable, so each resolved document and hash is computed once
per graph and reused by later calls. Measured on Linux (Python 3.13) with cheap
lumped-network documents: a *chain* repeats groups lumped network
→ network-assembly (two references) → network-transforms → circuit, the
deepest nesting the readers accept; a *fan* is one node referenced by all
others; a *diamond* is one node referenced twice by each assembly, each
assembly by one transformation. Hashing all nodes includes normalizing every
resolved document; status and plan then take milliseconds.

| Graph | Nodes | Hash all, s (first version) | Hash all, s | Status, ms | Plan, ms | Peak, MB |
|---|---|---|---|---|---|---|
| chain | 16 / 64 / 256 | 1.7 / 75 / not run | 0.05 / 0.25 / 1.0 | 0.3 / 0.6 / 1.0 | 0.3 / 0.6 / 2.1 | 0.6 |
| fan | 16 / 64 / 256 | 1.2 / 56 / not run | 0.03 / 0.13 / 0.6 | 0.2 / 0.4 / 1.2 | 0.2 / 0.7 / 2.1 | 0.6 |
| diamond | 15 / 63 / 255 | 1.7 / 75 / not run | 0.05 / 0.24 / 1.2 | 0.3 / 0.8 / 1.2 | 0.3 / 0.9 / 2.3 | 0.6 |

The first version re-read every node and every upstream for each call
(quadratic, 0.8–1.6 s per status or plan at 64 nodes). With a 1.34 MB,
four-port, 2600-frequency Touchstone network inside an assembly that a
transformation references, hashing the three nodes takes 1.9 s (the readers
parse the Touchstone text once per resolved document), building the request
1.1 s, and peak memory is 17 MB. Hashes and request IDs are unchanged by the
caching; the tests pin them.

## Import footprint and Pyodide

`sipi.project_graph` needs the existing document readers to normalize, so it
imports the package with numpy, scipy, shapely, galerkin and meshine: about
1270 modules (scipy 534) in 1.1 s on Linux. Under Pyodide 0.27.7 (Python 3.12.7)
in Node 22, with numpy, scipy and shapely from Pyodide, array-api-compat from
PyPI and the sources of sipi, galerkin and meshine copied in, the import takes
4.8 s (1306 modules) and the three test chains give the same definition hashes
and request IDs as on Linux. A browser build was not tested.

## Limits of stage 0

- `result` references are validated, hashed and planned but not resolved:
  `resolve`, `request` and `bind` refuse every node whose definition closure
  holds one. The hash of such a node is **provisional**: it uses the node's
  fields as written (strict JSON, sorted keys, not the reader's
  normalization), so number spelling matters there, and it **will change**
  when stored results can be inlined (stage 1). It cannot be bound to a record
  and no return value says which basis a hash used; do not store it.
- `plan` treats result references inside inlined definitions as the
  downstream run's own: their upstream nodes run first.
- Only saved documents with a registered schema can be nodes. Records nested
  without a schema of their own, such as dielectric materials inside a line,
  cannot be shared as nodes yet.
- A `definition` reference repeats the upstream work inside each downstream
  run, exactly as nested documents do today.

## Tests

`tests/sipi/test_project_graph.py` (25 tests) builds real chains: cross-section
→ transmission-line/7 → circuit/1, cross-section → transmission-line/8 →
circuit/2, and cross-section → transmission-line/8 → network-assembly/2 (both
components) → network-transforms/3. Each resolved document has the same
normalized bytes and request ID as the hand-written nested document, and no
`$ref` remains. Their definition hashes and request IDs are pinned, also with
every object's keys reversed and with or without cached work. The tests also
check the strict reference syntax, refusals, pointer escaping, the limits,
hash invariance to key order, number spelling and written defaults, edit and
undo propagation, engine changes, plans through inlined result references and
that a provisional hash cannot be bound. Only the status tests execute
anything (lumped networks); no test solves fields.
