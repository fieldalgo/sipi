# Projects of nodes and designs (experimental, stage 2)

[한국어](../../locales/ko/pages/packages/sipi/graph_project.md) · [Project graph](project_graph.md) · [Saved A/B projects](project.md) · [Requests](execution_request.md) · [Execution records](execution_record.md)

`SavedGraphProject` (`sipi.graph_project`) saves a [project graph](project_graph.md)
with its results as one immutable JSON snapshot, `sipi.project/2`. It holds
shared **nodes** (saved documents that may reference each other) and
**designs**. A design is a what-if: it overrides some nodes and keeps its own
result history. Nodes a design does not change have the same definition in
every design, so a result computed once is reused instead of being run again.

It is not exported from the `sipi` package and may change. It performs no file
I/O, starts no process and solves no fields. `sipi.project/1`, `SavedProject`
and every document schema are unchanged; version 1 is converted only by an
explicit call.

```python
import hashlib, json
from sipi import LumpedNetworkDocument
from sipi.execution_record import SavedExecutionRecord
from sipi.graph_project import SavedGraphProject

# Synthetic example metadata; the application must check actual build artifacts.
engine = [dict(component='sipi', version='example-only', kind='wheel',
               sha256=hashlib.sha256(b'demonstration artifact').hexdigest())]
channel = LumpedNetworkDocument([0, 1e9], resistance=10, inductance=2e-9).dumps()
load = json.dumps({
    'schema': 'sipi.circuit/4',
    'network': {'$ref': {'node': 'channel', 'mode': 'result'}},
    'excitation': {'kind': 'sources', 'voltages': {'near': 1}},
    'terminations': {'far': 50}})
project = SavedGraphProject(
    [dict(node_id='channel', label='Series channel', source_text=channel),
     dict(node_id='load', label='50 ohm load', source_text=load)],
    project_id='demo:board', design_id='a', title='Load comparison', label='Baseline')

def run(project, design_id, run_tag):
    for node_id in project.plan(design_id, ['load'], artifacts=engine):
        request = project.prepare(design_id, node_id, artifacts=engine)
        record = SavedExecutionRecord(request, request.run(),
                                      run_id=f'{run_tag}:{node_id}', artifacts=engine)
        project = project.attach_record(design_id, node_id, record)
    return project

project = run(project, 'a', 'demo:a')                  # runs channel, then load
project = project.add_design('b', '75 ohm load',
                             overrides={'load': load.replace('50', '75')})
assert project.plan('b', ['load'], artifacts=engine) == ('load',)   # channel is reused
project = run(project, 'b', 'demo:b')
assert project.status('b', artifacts=engine)['channel'].run_id == 'demo:a:channel'

saved_text = project.dumps()        # the application chooses where to keep this
restored = SavedGraphProject.loads(saved_text)
assert restored.dumps() == saved_text
assert all(s.state == 'current' for s in restored.status('b', artifacts=engine).values())
```

## Saved content

`sipi.project/2` has exactly `schema`, `project_id`, `title`, `nodes`, `designs`
and `content_sha256`.

```json
{"schema": "sipi.project/2", "project_id": "board-x", "title": "...",
 "nodes": [
   {"node_id": "channel", "label": "...", "source_text": "{...}",
    "controls": {"max_input_bytes": 262144, "max_evaluations": 128, "diagnostics": []}}],
 "designs": [
   {"design_id": "b", "label": "...",
    "overrides": {"load": {"source_text": "{...}", "controls": {"...": "..."}}},
    "records": [
      {"node_id": "load",
       "consumed": [{"node": "channel", "request_id": "...", "run_id": "...", "artifacts": ["..."]}],
       "record": {"schema": "sipi.execution-record/1", "...": "..."}}],
    "selected": {"load": "<run_id>"}}],
 "content_sha256": "..."}
```

- A **node** has exactly `node_id`, `label`, `source_text` and `controls`.
  `source_text` is the document as written, kept byte for byte. It may hold
  `{"$ref": {"node", "mode"}}` [references](project_graph.md#references); they
  exist only inside a project and never remain in a resolved document.
  `controls` are the canonical request controls, required because a request
  ID covers them. Nodes keep their order.
- A **design** has exactly `design_id`, `label`, `overrides`, `records` and
  `selected`. `overrides` maps existing node IDs to their own `source_text` and
  `controls`. The design's graph is the shared nodes with those replaced.
- A **record** entry has exactly `node_id`, `consumed` and `record`. `record` is
  an unchanged [execution record](execution_record.md) (version 1 or 2).
  `consumed` lists, for a node that consumes results, each upstream run the
  record was run with: `node`, `request_id`, `run_id` and its declared
  `artifacts` (the `consumed` rows of a stage-1 binding). It is empty otherwise.
- `selected` maps node IDs to the run ID each one has explicitly selected.

Checksum, canonical form and strictness are those of `sipi.project/1`: the
checksum hashes every field except `content_sha256` with sorted keys, compact
separators and unescaped UTF-8, and is never repaired on load. Unknown or
duplicate keys, nonfinite numbers, unsupported versions and damaged nested
records are refused. Every node that can be read without results must be a
valid document when a project is read, in every design; unknown nodes and
reference cycles are refused with the design named
(`design b: reference cycle: a -> ca -> a`).

## Stored records are bound again

A binding of a record to a node definition (`NodeResult`) is still made only by
`ProjectGraph.bind`. The file therefore stores no definition hash. When a
project is read, each record is bound again in each design's graph:

- A record of a node that consumes no results is bound when its request is the
  node's current request in that design.
- A record of a node that consumes results is bound after the upstream runs
  named in `consumed` have been bound, with them as the only upstream results
  and their `artifacts` as the engine declaration. The binding counts only if
  the `consumed` rows it reports are exactly the stored ones.

A record that does not bind (another definition, a changed or missing upstream
run, a forged node ID or `consumed` row) stays in the history and is not
current. Nothing is removed, so returning to an earlier definition makes its
records current again. The chain of one consumer must have been run under one
engine declaration to bind again.

## Results are shared between designs

The records of every design form one pool. `results(design_id)` gives the
bindings usable in a design: every record of the project that binds in that
design's graph. `status(design_id, artifacts=...)` and
`plan(design_id, targets, artifacts=...)` are those of the
[project graph](project_graph.md#resolution-identity-and-status) with these
results, so:

- a node the design did not change, with unchanged upstreams, is `current`
  with the run of whichever design computed it, and is not planned again;
- a node the design overrides, and everything downstream of it, is `stale`
  until it is run in that design.

A node without a usable result is `stale` rather than `none` whenever the
project holds any record of that node: `definition-changed` when no record is
bound to its current definition (the definition changed, or a record's upstream
runs are gone or different), `upstream-not-current` when an upstream result it
consumes is missing. The other reasons are those of the graph.

Removing a design removes its records, also for designs that shared them.

## Selection is explicit

`current_record(design_id, node_id)` returns the record the design selected
for that node, or `None`. It never returns the latest record. `status` is a
separate question (is there a result this design can use), answered from the
pool without any selection.

A node with a selection in a design offers only that record there, so the
result shown is the result passed on to downstream nodes. A selection is valid
only while its record binds in the design; `select_record` and
`attach_record(..., select=True)` refuse one that does not, and an edit that
breaks one clears it and keeps the history. A design may select a record kept
in another design. Hosts still own active run admission, as for version 1.

## Editing

Every edit returns a new snapshot and keeps the configured `max_project_bytes`.
An edit carries the stored records over as they are, already validated, and
checks the rest of the snapshot again; only a record given to
`attach_record` is new. The size, checksum and text are computed from the
records' own texts, so the snapshot is the one that reading its text would
give: tests apply random sequences of every edit, refused ones included, and
compare each result byte for byte with the same edit made on the whole parsed
project and with `from_dict(to_dict())`.

| Edit (four-port, 2000-frequency records) | 9 records, 65 MB | 40 records, 286 MB | 40 records before 2026-12-09 |
|---|---|---|---|
| `select_record` | 0.6 s | 1.4 s | 17.1 s |
| `add_design` | 0.3 s | 1.1 s | 16.6 s |
| `set_override` | 0.3 s | 1.0 s | 15.4 s |
| `attach_record` (a small record) | 0.2 s | 1.0 s | 16.0 s |
| `add_node` | 0.6 s | 2.7 s | 17.1 s |

Linux, Python 3.13, 4 CPUs, each edit of a freshly read project in a fresh
process, median of three; the earlier column is main `43f6d4f`.

| Call | Effect |
|---|---|
| `add_node(id, label, text, controls=None)` | Add a shared node (default controls of requests). |
| `update_node(id, text, controls=None, label=None)` | Replace a shared definition; controls stay unless given. |
| `remove_node(id)` | Remove a node with its overrides, records and selections; refused while it is referenced. |
| `add_design(id, label, overrides=None)` | Add a design; `overrides` maps node IDs to text or `(text, controls)`. |
| `duplicate_design(source, id, label)` | Copy the overrides, without history or selections. Shared results still count. |
| `remove_design(id)` | Remove a design and its records; at least one design remains. |
| `set_override(design, node, text, controls=None)`, `clear_override(design, node)` | Change one node for one design, or return to the shared definition. |
| `attach_record(design, node, record, artifacts=None, select=False)` | Append history. For a consumer, the upstream runs are recorded now (see below). |
| `select_record(design, node, run_id)` | Select a record of the node from any design; `None` clears. |
| `remove_record(design, run_id)` | Remove one history item. |

`attach_record` for a node that consumes results binds the record with the
upstreams that are current for `artifacts` (default: the record's own declared
artifacts) and stores the runs it consumed. If it does not bind (a late
response after an upstream changed), it is kept as history with an empty
`consumed` and cannot become current later.

`node(id)`, `design(id)` and `to_dict()` return detached data;
`definition(design, node)` is the node as the design sees it;
`graph(design)` is the design's `ProjectGraph` (designs with the same
definitions share one); `prepare(design, node, artifacts=None)` is the node's
`SavedExecutionRequest` (a `ValueError` naming the upstream while a consumed
upstream has no current result); `find_record(run_id)` gives the design, node and
record of a run. A node without references is prepared from its text as
written, so the original text and byte limit of a request are kept even when
its canonical form is larger.

## Limits

| Limit | Value | Message |
|---|---|---|
| Nodes | 1 to 256 | `project must contain 1..256 nodes` |
| Designs | 1 to 64 | `project must contain 1..64 designs` |
| Records, all designs | at most 512 | `project must contain at most 512 execution records` |
| Raw text and canonical JSON | `max_project_bytes`, default 16 MiB (as version 1), 1 byte to 1 GiB | `saved project exceeds max_project_bytes` |
| One stored record | 64 MiB, or `max_project_bytes` when smaller | `saved result exceeds max_record_bytes` |
| One node or override text | its own `max_input_bytes` | `... source_text exceeds its max_input_bytes` |
| Title, label | 512 and 256 UTF-8 bytes, no control characters | as version 1 |

Reference paths are at most 32 nodes, as in the graph. Node, design and run
IDs use `[A-Za-z0-9._:-]{1,128}`; run IDs are unique across the project.

## Converting version 1

`upgrade_project(project, node_id='main', node_label=None, max_project_bytes=None)` takes a
`SavedProject` and returns a `SavedGraphProject` with one node. The node holds
the first design's original text and controls; each design whose text or
controls differ overrides it. Design order, IDs and labels, records (byte for
byte, with empty `consumed`) and selections are kept. The original snapshot is
not modified. The result keeps the original's byte limit unless
`max_project_bytes` is given; version 2 wraps each record, so a project at its
limit can need a few more bytes.

Lossless means that every field of the version-1 project can be read back: the
tests rebuild the version-1 JSON from the converted project alone and get the
original bytes and checksum, and each design's request ID is unchanged.
Designs with identical requests now share results.

Nothing is converted implicitly. `SavedGraphProject.loads` refuses version-1
text with `sipi.project/1 is read by SavedProject; convert it explicitly with
upgrade_project`, and `SavedProject` refuses version-2 text as before. The
version-1 writer and reader are unchanged; a test pins the bytes of a
version-1 project.

## Size and cost

Measured on Linux (Python 3.13), each row in a fresh process, with cheap
lumped-network documents in groups of four nodes. *Definitions*: lumped network
→ network-assembly/2 (inlined twice) → network-transforms/3 → circuit/2, only
circuits run. *Results*: lumped network → network-assembly/5 → network-transforms/5
→ circuit/4, each consuming the previous result, every node run. Design 1 runs
everything; each of the other seven overrides one lumped network and runs what
that makes stale (one or four nodes).

| Project | Nodes × designs | Records | File, MB | Read, s | First status: first design / all, s | Status, all designs, ms | Plan, all designs, ms | Edit (override), s | Attach, s | Peak, MB |
|---|---|---|---|---|---|---|---|---|---|---|
| definitions | 64 × 8 | 23 | 0.19 | 0.16 | 0.02 / 0.05 | 0.3 | 0.2 | 0.02 | 0.01 | 5 |
| definitions | 256 × 8 | 71 | 0.60 | 0.50 | 0.09 / 0.25 | 0.9 | 0.6 | 0.09 | 0.05 | 19 |
| results | 64 × 8 | 92 | 0.47 | 0.15 | 0.06 / 0.18 | 0.5 | 0.5 | 0.04 | 0.04 | 11 |
| results | 256 × 8 | 284 | 1.46 | 0.51 | 0.33 / 0.80 | 2.1 | 1.5 | 0.14 | 0.11 | 42 |
| results | 256 × 1 | 256 | 1.32 | 0.31 | 0.33 / 0.33 | 0.3 | 0.3 | 0.18 | 0.12 | 13 |

Reading validates every record and normalizes every node of every design; the
first status of a design binds the pool in its graph. Designs share normalized
documents, requests and exported results, so seven more designs add one to
two times the first one's status time, not seven times. Every edit validates
the whole snapshot again with the work of earlier snapshots kept, so running
and attaching all 256 nodes of the results project one by one takes 16 s
(0.06 s per node on average, 0.11 s at the end).

A record repeats its input: the original text, the canonical input in the
request and in the execution output, and the result. With a four-port,
2000-frequency Touchstone network of 1.41 MB as a node, one record of that node
or of a node consuming its result is 7.1 MB (text 1.42, the two inputs 1.41
each, result 2.8–2.9). A project with that node, one consumer and a second
design overriding the consumer has three such records and takes 22.8 MB: more
than the default 16 MiB, so it needs a larger `max_project_bytes`. Reading it
took 3.0 s with the first implementation, the first status of both designs
1.7 s, later statuses 0.1 ms, an edit 1.7 s, hashing the text 21 ms; peak
traced memory 156 MB. The second design reuses the upstream run and runs only
its consumer (3.3 s against 6.0 s for both nodes).

Projects above 64 MiB are read since the memory change of 2026-12-09:
each record body is held once, in its record, and the project text is joined
from the record texts. Measured on Linux (Python 3.13, 4 CPUs) with a
four-port, 2000-frequency Touchstone network as a node, consumed by a
circuit that each of R − 1 designs overrides, so R records. Each run is a
fresh process that reads the project and asks the status of every design;
the medians of three runs; peak RSS includes 116 MB for importing SIPI. The
earlier code is main `70b4e85`.

| Records | project/2, MB | Saved as | Earlier: read + status, s | Earlier: peak RSS, MB | Now: read + status, s | Now: peak RSS, MB |
|---|---|---|---|---|---|---|
| 3 | 22.5 | one file | 4.4 + 2.6 | 299 | 2.8 + 1.6 | 215 |
| 3 | 22.5 | bundle | 4.7 + 2.0 | 324 | 2.5 + 1.7 | 213 |
| 9 | 65.2 | one file | 12.8 + 11.1 | 665 | 7.8 + 6.4 | 362 |
| 9 | 65.2 | bundle | 13.7 + 10.6 | 717 | 8.2 + 6.7 | 407 |
| 20 | 143.7 | one file | refused (above 64 MiB) | — | 17.7 + 16.2 | 616 |
| 20 | 143.7 | bundle | refused | — | 17.8 + 15.2 | 716 |
| 40 | 286.2 | one file | refused | — | 35.8 + 31.4 | 1075 |
| 40 | 286.2 | bundle | refused | — | 41.9 + 31.8 | 1306 |

The memory above the import is about 3.4 (one file) to 4.2 (bundle) times
the project text, against 8.2 to 10.4 before. The first status of all designs
now grows with the number of records (each design opens only the records run
for its own requests). Bundles of these projects take 10.0, 27.9, 60.8 and
120.4 MB on disk (indexes 0.7, 2.8, 6.6 and 13.6 MB); saving the 40-record
bundle takes 11 s.

## Remaining limits

- No workbench yet. The [project bundle](project_bundle.md) (stage 3) saves
  and reads a project as a directory with atomic, cooperative writes, and
  [`sipi project`](project_cli.md) edits, plans and runs it from the command
  line; backups and recovery remain the application's.
- Large measured networks are stored inside records several times over (see
  above). A [project bundle](project_bundle.md) stores each such value once on
  disk; in memory the project keeps its full text once and each record once.
  An edit carries stored records over without reading them again (about 1 s
  with 40 such records, see [editing](#editing)).
- Overrides replace existing nodes; a design cannot add or remove nodes.
- A consumer's record that arrives after its upstream changed is history only.
- No concurrent editing or merging. Checksums detect changes, not authorship;
  artifact identities remain host-declared.

## Tests

`tests/sipi/test_graph_project.py` (31 tests) checks: the same bytes after save
and reopen; refusal of changed content, bad checksums, unknown and duplicate
keys, nonfinite numbers and every limit; that a design with overrides has the
definition hashes and request IDs of the same graph written directly, and the
pinned stage-0 identities of the three real chains through a saved project;
that an upstream result computed in one design is `current` in a design that
did not change it and `stale` in one that did, also after reopening; that
forged node IDs and `consumed` rows never make a result current while the
history is kept; explicit selection and what it passes on; edits, undo and
history; that failed and incomplete runs stay in the history as `stale`
(`run-not-complete`) and are planned again, also after reopening and when
selected, while a complete run before or after them is current; that random
sequences of edits give the bytes and refusals of edits made on the whole
project; a public `ValueError` for a consumer whose upstream has no current
result; lossless conversion of version 1 with unchanged request IDs; that
versions are never converted implicitly; and pinned version-1 bytes. Only
lumped networks are executed.

```sh
python -m pytest -q tests/sipi/test_graph_project.py tests/sipi/test_project_graph.py tests/sipi/test_project.py
```
