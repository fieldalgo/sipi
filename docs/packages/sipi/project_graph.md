# Project graph (experimental, stages 0 and 1)

[한국어](../../locales/ko/pages/packages/sipi/project_graph.md) · [Saved projects](project.md) · [Projects of nodes and designs (stage 2)](graph_project.md) · [Requests](execution_request.md) · [Execution records](execution_record.md)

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
  the node's current request and keeps the definition hash with it. Bindings
  (`NodeResult`) are made only this way. For a node that consumes results,
  `consumed` lists each upstream result the run used: node, request ID, run ID
  and declared artifacts. That record sits beside the request, not in it, so
  a re-run of the upstream that exports the same bytes leaves the consumer's
  request unchanged.
- `graph.status(results, artifacts=...)` gives each node `current`, `stale` or
  `none`. `stale` says `definition-changed` (no bound result has the current
  definition), `engine-changed` (one has, but its host-declared artifacts
  differ from `artifacts`, in the item form of execution records),
  `upstream-result-changed`, `upstream-not-current` or
  `upstream-result-refused` (result references, below), or `run-not-complete`
  (every matching record is of a failed or incomplete execution). Only a
  complete execution is a result: a failed run binds and stays in the history,
  but the node is planned again and nothing downstream consumes it; a later
  complete run is current, and an earlier complete run stays current after a
  failed one. Results are never removed, so undoing an edit makes the old
  result current again.
- `graph.plan(targets, results, artifacts=...)` lists the nodes to run, upstream
  first, so every target is current. A `definition` upstream is inlined into the
  downstream run and is not run for it; a `result` upstream, also one inside an
  inlined definition, must be current first. Run the listed nodes in order and
  bind each record before the next. `inlined_definitions(node)` counts how many
  times each upstream document is inlined into one run (a count above one
  repeats that work; a result reference would run it once).

<!-- example: not run, fragment, cross_section_document, line_document, circuit_document, results and engine are prepared elsewhere -->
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

## Result references (stage 1)

A `result` reference stands for a network object, so it must be the value of a
`network` key (a circuit's network, an assembly's network or connection
network, a transformation's network or fixture, a band's network). Anywhere
else it is refused when the graph is built.

```json
{"schema": "sipi.circuit/4", "network": {"$ref": {"node": "line", "mode": "result"}}, "...": "..."}
```

It is resolved with the upstream node's **current** result (see status below)
for the declared engine. That result's network is written as Touchstone 2.0 by
the existing `LineNetwork.touchstone` (Hz, S, real/imaginary, every port's
reference, `%.17g`, so the samples read back exactly) and placed in a new
network kind:

```json
{"kind": "network-result",
 "touchstone": {"text": "[Version] 2.0 ...", "ports": 2, "port_names": ["near:signal", "far:signal"]},
 "provenance": {"node": "line", "definition_sha256": "...", "request_id": "..."}}
```

The reader records `provenance` (a node ID and two SHA-256 digests, checked for
form only, not verified) and reads the network exactly as a `touchstone`
input: the same document with a `touchstone` network gives bit-identical
results. Only `sipi.circuit/4`, `sipi.network-assembly/5`,
`sipi.network-transforms/5` and `sipi.network-band/4` read it; earlier versions
refuse it with `network-result requires circuit/4, network-assembly/5,
network-transforms/5 or network-band/4`. Each is its predecessor plus that
kind; circuit/4, network-transforms/5 and network-band/4 also nest
network-assembly/4 and /5 and network-transforms/5, so vias reach them only
inside an assembly (via documents themselves are admitted only by
network-assembly/4 and /5). Line-length designs need a
field line to extract RLGC from, so they get no new version.

The stored frequency grid and ports are passed on as they are. If the
downstream reader does not accept them (for example an assembly whose other
components use other frequencies), resolution is refused with the upstream's
grid and the reader's reason, never interpolated or reordered.

`resolve`, `request`, `definition_sha256` and `bind` take `results` and
`artifacts` for a node that consumes results, directly or through an inlined
definition (`consumes_results(node)`). Its definition hash replaces each
`network-result` with the upstream node and its definition hash, so it names
the upstream definition, not the run that supplied the result. It is None
until every consumed upstream is current. Until then `resolve`, `request` and
`input_sha256` raise a `ValueError` that names the node and the upstream
(`node cr: upstream a has no current result for the declared artifacts; run it
first`); `plan` lists the upstream first.

### When an upstream is run again

A consumer's request contains the upstream's exported bytes, so the status
rule follows from the request:

- Same upstream definition and the same exported bytes (for example a re-run
  under a new engine that reproduces the samples exactly): the consumer's
  request ID is unchanged, so its result stays usable; it is stale only if its
  own engine changed.
- Same definition, different bytes: the consumer is `stale` with reason
  `upstream-result-changed` and runs again.
- Upstream not current: the consumer is `stale` (`upstream-not-current`) or
  `none`, with no definition hash until the upstream runs.

Two other rules were considered: marking every consumer stale whenever the
upstream's selected run changes, even with identical bytes (always safe, but an
engine update recomputes every chain), and keeping consumers current on the
upstream definition alone with a warning (fewest runs, but a consumer could
silently differ from its upstream's current result). The rule above recomputes
nothing when nothing changed and never mixes a different result in silently.
No tolerance is applied: one differing bit makes the consumer stale.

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

### Graphs that consume results

Measured the same way, with every node run and bound in plan order: a *chain*
repeats lumped network → network-assembly/5 (consuming its result) →
network-transforms/5 (consuming that result) → circuit/4 (consuming that); a
*fan* is one lumped network consumed by every circuit; a *diamond* is one
lumped network consumed twice by each assembly, each assembly inlined into a
transformation. *First status* is on a fresh graph with all results bound;
*plan* and *hash all* follow it. The first version re-exported and
re-normalized every consumed result on every call.

| Graph | Nodes | Run and bind all, s (first version) | Run and bind all, s | First status, ms (first version) | First status, ms | Plan, ms (first version) | Plan, ms | Hash all, s (first version) | Hash all, ms |
|---|---|---|---|---|---|---|---|---|---|
| chain | 16 / 64 / 256 | 1.5 / 20 / not run | 0.24 / 1.1 / 5.8 | 65 / 270 / not run | 78 / 250 / 1200 | 57 / 260 / not run | 0.4 / 0.3 / 1.2 | 1.1 / 17 / not run | 2.5 / 8.7 / 140 |
| fan | 16 / 64 / 256 | 1.7 / 28 / not run | 0.25 / 1.5 / 14* | 62 / 250 / not run | 46 / 200 / 1030 | 63 / 250 / not run | 0.2 / 0.4 / 0.7 | 1.0 / 18 / not run | 1.6 / 8.1 / 90 |
| diamond | 15 / 63 / 255 | 2.9 / 49 / not run | 0.38 / 2.1 / 11 | 100 / 450 / not run | 91 / 450 / 2070 | 100 / 450 / not run | 0.3 / 0.7 / 0.8 | 1.7 / 31 / not run | 1.4 / 10 / 88 |

\* measured before the last change, which keeps each bound result's network
digest; chain and diamond at 64 and 256 nodes are after it. The first status
is linear (about 4–8 ms per node: each consumer's upstream result is exported
and its document read once); results are then kept per graph, keyed by the
upstream node, definition hash, request ID, run ID and a digest of the stored
network, and the statuses of the last eight (results, engine) combinations are
kept, so plan and hashes take milliseconds. Peak traced memory stays under
1.5 MB. Running and binding grows about five times for four times the nodes;
each bind checks the whole graph once.

A transformation consuming the 1.34 MB Touchstone assembly above: planning,
running and binding both nodes takes 4.6 s, the first status 2.6 s (the
exported Touchstone is 1.73 MB, read once), plan and hashes then under 1 ms,
and building the consumer's request in a fresh graph 3.3 s; peak 24 MB. The
pinned hashes and request IDs are unchanged by the caching.

## Import footprint and Pyodide

`sipi.project_graph` needs the existing document readers to normalize, so it
imports the package with numpy, scipy, shapely, galerkin and meshine: about
1270 modules (scipy 534) in 1.1 s on Linux. Under Pyodide 0.27.7 (Python 3.12.7)
in Node 22, with numpy, scipy and shapely from Pyodide, array-api-compat from
PyPI and the sources of sipi, galerkin and meshine copied in, the import takes
4.8 s (1306 modules) and the three test chains give the same definition hashes
and request IDs as on Linux. A browser build was not tested.

## Graphs of one project (stage 2)

[Saved projects of nodes and designs](graph_project.md) build one graph per
design variant. Three optional additions serve them; none changes a resolved
document, a hash or a request ID.

- `ProjectGraph(..., source_texts={node: text})` gives the original JSON text
  of node documents (it must parse to the document given). The size of such a
  node is the size of that text, and a node without references is read and
  requested from it, so an input admitted as written stays admitted when its
  canonical form is larger, as `SavedExecutionRequest` treats its source text.
- `ProjectGraph(..., shared=mapping)` lets several graphs share normalized
  documents, requests and exported results, which depend only on their inputs.
- `input_sha256(node)` is the SHA-256 of the resolved, normalized document (the
  request's `input_sha256`) and `consumed_nodes(node)` lists the nodes whose
  results one run of the node consumes.

`bind` now examines only the node and its upstreams instead of the whole graph,
so binding many records is no longer quadratic in the number of nodes.

## Remaining limits

- Only saved documents with a registered schema can be nodes. Records nested
  without a schema of their own, such as dielectric materials inside a line,
  cannot be shared as nodes yet.
- A result is passed on only as a single-ended network; results without a
  network (studies, designs) cannot be consumed.
- A browser Pyodide build was not tested.

## Tests

`tests/sipi/test_project_graph.py` (30 tests) builds real chains: cross-section
→ transmission-line/7 → circuit/1, cross-section → transmission-line/8 →
circuit/2, and cross-section → transmission-line/8 → network-assembly/2 (both
components) → network-transforms/3. Each resolved document has the same
normalized bytes and request ID as the hand-written nested document, and no
`$ref` remains. Their definition hashes and request IDs are pinned, also with
every object's keys reversed and with or without cached work.

For result references, a lumped network and a field-solved microstrip line are
run, bound and passed on: the consumer's request ID, input and receipt equal
those of the same document written by hand with that `network-result`; the
`network-result` gives the same execution result as a `touchstone` input in an
older circuit; the passed-on S equals the upstream's. The tests also check
where result references may stand, waiting for a current upstream, status
under another run with different bytes, a new engine with identical bytes,
an upstream edit and undo, a refused frequency grid, which container versions
read the kind, plans through inlined definitions and inlined counts. The
stage-0 checks of syntax, limits and hash invariance remain. Only lumped
networks and one small microstrip are solved.
