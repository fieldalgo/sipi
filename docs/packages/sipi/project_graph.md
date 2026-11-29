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

## Limits of stage 0

- `result` references are validated, hashed and planned but not resolved:
  `resolve` and `request` refuse them. A network form that carries a stored
  result is the next stage. Until then the hash of a node that depends on a
  result reference uses its fields as written (strict JSON, sorted keys, not
  the reader's normalization), so number spelling still matters there and that
  hash will change when results can be inlined.
- Only saved documents with a registered schema can be nodes. Records nested
  without a schema of their own, such as dielectric materials inside a line,
  cannot be shared as nodes yet.
- A `definition` reference repeats the upstream work inside each downstream
  run, exactly as nested documents do today.

## Tests

`tests/sipi/test_project_graph.py` (20 tests) builds real chains: cross-section
→ transmission-line/7 → circuit/1, cross-section → transmission-line/8 →
circuit/2, and cross-section → transmission-line/8 → network-assembly/2 (both
components) → network-transforms/3. Each resolved document has the same
normalized bytes and request ID as the hand-written nested document, and no
`$ref` remains. The tests also check the strict reference syntax, refusals,
pointer escaping, hash invariance to key order, number spelling and written
defaults, edit and undo propagation, engine changes and plans. Only the
status tests execute anything (lumped networks); no test solves fields.
