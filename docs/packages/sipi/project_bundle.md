# Project bundles with attachments (experimental, stage 3)

[한국어](../../locales/ko/pages/packages/sipi/project_bundle.md) · [Projects of nodes and designs](graph_project.md) · [Project commands](project_cli.md) · [Local files](project_io.md) · [Execution records](execution_record.md)

A [project of nodes and designs](graph_project.md) repeats a large measured
network in every record that used it: the original text, the canonical input
of the request and of the execution, and the result. `sipi.project_bundle`
saves such a project as a directory in which each large value is stored once,
as a file named by its SHA-256, and reads it back as exactly the same
`sipi.project/2` snapshot.

It is not exported from the `sipi` package and may change. `sipi.project/2`,
`SavedGraphProject`, `sipi.project/1` and `sipi.project_io` are unchanged;
nothing is converted implicitly.

```python
import hashlib, json
from pathlib import Path
import numpy as np
from sipi import LumpedNetworkDocument
from sipi.execution_record import SavedExecutionRecord
from sipi.graph_project import SavedGraphProject
from sipi.project_bundle import read_bundle, save_bundle

# Synthetic example metadata; the application must check actual build artifacts.
engine = [dict(component='sipi', version='example-only', kind='wheel',
               sha256=hashlib.sha256(b'demonstration artifact').hexdigest())]
channel = LumpedNetworkDocument(list(np.linspace(0, 1e10, 3000)), resistance=10,
                                inductance=2e-9).dumps()
load = json.dumps({
    'schema': 'sipi.circuit/4',
    'network': {'$ref': {'node': 'channel', 'mode': 'result'}},
    'excitation': {'kind': 'sources', 'voltages': {'near': 1}},
    'terminations': {'far': 50}})
project = SavedGraphProject(
    [dict(node_id='channel', label='Channel', source_text=channel),
     dict(node_id='load', label='Load', source_text=load,
          controls=dict(max_input_bytes=2 * 1024 * 1024))],
    project_id='demo:board', design_id='a', title='Bundle', label='Baseline')
for node_id in project.plan('a', ['load'], artifacts=engine):
    request = project.prepare('a', node_id, artifacts=engine)
    record = SavedExecutionRecord(request, request.run(), run_id=f'a:{node_id}',
                                  artifacts=engine)
    project = project.attach_record('a', node_id, record)

receipt = save_bundle('board', project)           # creates board/ (create only)
loaded = read_bundle('board')
assert loaded.project.dumps() == project.dumps()  # the same sipi.project/2 bytes
size = sum(p.stat().st_size for p in Path('board').rglob('*') if p.is_file())
assert size < len(project.dumps().encode('utf-8'))

edited = loaded.project.select_record('a', 'channel', 'a:channel')
save_bundle('board', edited, expected_sha256=loaded.index_sha256)  # replace
```

## Layout

```text
board/
  project.json                 sipi.project-bundle/1 index
  attachments/<sha256>         one canonical JSON string or array each
```

`project.json` has exactly `schema` (`sipi.project-bundle/1`), `project_sha256`
and `project_bytes` (SHA-256 and length of the canonical `sipi.project/2` text),
`attachments` (each `sha256` and `bytes`, sorted by digest) and `project`.
`project` is the `sipi.project/2` content in which every string, and every
array holding no object at any depth, whose canonical JSON has at least
65536 UTF-8 bytes is replaced by

```json
{"$attachment": {"sha256": "<64 hex>", "bytes": 1386866}}
```

Arrays of objects (nodes, designs, records) are searched, not stored whole.
The attachment file holds the replaced value's canonical JSON (sorted keys,
compact separators, unescaped UTF-8), so its name is the SHA-256 of its bytes
and equal values share one file. Paths are never stored: a name is a digest,
so it cannot leave the directory. The threshold is part of version 1, not a
writer option, so the index is a pure function of the project
(`bundle_index(project)` returns it without I/O) and saving the same project
twice gives the same bytes. A project with an object key `$attachment`
anywhere (a port named so, for example) cannot be saved as a bundle and is
refused.

## Reading checks everything

`read_bundle(path, max_index_bytes=64 MiB, max_project_bytes=512 MiB)`:

1. reads `project.json` (a regular file, not a symlink) within
   `max_index_bytes`, refusing unknown or duplicate keys and nonfinite numbers;
2. checks that the `attachments` list is exactly the set of references, and
   that `project_bytes` and the sum of the attachments are within
   `max_project_bytes`;
3. reads each attachment (a regular file of the recorded size) and checks its
   SHA-256 and that it is one canonical JSON string or array;
4. rebuilds the project, validates it fully with `SavedGraphProject` (its own
   `content_sha256` included) and checks `project_sha256` and `project_bytes`;
5. refuses an index that is not exactly the one `save_bundle` writes for that
   project (added whitespace, a value inlined or extracted differently).

The result has `project`, `index_sha256` (of the raw index bytes) and
`attachments`. A missing, damaged, truncated or symlinked attachment raises
`BundleAttachmentError` (a `ValueError`) naming the digest. Nothing is
repaired. Digests detect changes, not authorship, as for every saved record.

**Limits.** `max_index_bytes` bounds `project.json` (default and largest
64 MiB; the index of 40 measured four-port records is 13.6 MB, because every
value below the threshold stays in it). `max_project_bytes` bounds the rebuilt
`sipi.project/2` text and the sum of the attachments (default 512 MiB, at
most 1 GiB, the largest `SavedGraphProject`). An attachment may be referenced
any number of times, so this is what stops a small bundle from expanding
without bound in memory. A bundle makes the files smaller, not the project in
memory; see [size and cost](graph_project.md#size-and-cost) for the memory of
large projects.

## Saving

`save_bundle(path, project, expected_sha256=None)` follows
[`save_project`](project_io.md):

- `None` creates. The directory is made if it is missing (its parent must
  exist); an existing `project.json` is never overwritten (`FileExistsError`).
- Replacement needs the `index_sha256` the caller read
  (`ProjectConflictError` otherwise).
- A cooperative lock `.sipi-project-bundle.lock` in the directory serializes
  writers that use it; an existing lock, or on Windows one still pending
  deletion, raises `ProjectBusyError` and is never removed automatically.
  Creating and removing the lock use the bounded Windows retry of
  [project files](project_io.md#publication-and-conflict-boundaries)
  (at most 8 attempts and 1.38 s of waiting).
- Attachments are written first, each to a temporary file, fsynced and
  published with an exclusive hard link. An attachment that already exists is
  reused after its SHA-256 is checked; a damaged one is refused and left as it
  is. The index is published last (hard link to create, replace to replace)
  and the directories are synced on POSIX. A reader therefore finds the old or
  the new index, each with all of its attachments.
- I/O failures raise `ProjectSaveError` with `published` as for `save_project`.

The receipt has `index_sha256`, `attachments_written`, `attachments_reused`
and `directory_synced`. A save never deletes: attachments of earlier versions
stay. `remove_unreferenced(path, expected_sha256=...)` deletes, under the lock
and only for the index the caller read, the attachment files named by a digest
that the index does not reference, and returns their names; other files are
left alone.

Filesystem behavior was checked on Linux only; Windows and macOS acceptance,
network filesystems and power-loss durability are not verified.

## Size and cost

A four-port, 2000-frequency Touchstone network (1.39 MB) as a
`sipi.network-transforms/5` node, a `sipi.circuit/4` node consuming its
result, and a second design overriding the consumer, three records in all.
Linux (Python 3.13, 4 CPUs), each read in a fresh process; times are the
median of three runs, peak traced memory one separate run with `tracemalloc`.

| Saved as | Files, MB | Index, MB | Attachments | Read, s | Peak traced, MB |
|---|---|---|---|---|---|
| one `sipi.project/2` file | 22.47 | — | — | 2.94 | 173 |
| bundle | 10.04 | 0.73 | 21 | 3.25 | 202 |

The same Touchstone text is stored once instead of six times, and each
S-parameter array once instead of four times. The bundle exceeds no default
limit, whereas the single file needs `max_project_bytes` above 16 MiB. Saving
the bundle took 0.7 s. These rows were measured with the first
implementation; projects above 64 MiB and their memory are measured in
[size and cost](graph_project.md#size-and-cost) (20 and 40 such records: 60.8
and 120.4 MB on disk).

## Tests

`tests/sipi/test_project_bundle.py` (22 tests) checks: the same project bytes,
checksum and request IDs after save and read; a deterministic index; that
repeated values are stored once; reading a project larger than the index limit
with the defaults; refusal of damaged, truncated, missing, symlinked and
noncanonical attachments (a string and an array), of every index edit (digests, sizes, list, keys,
schema, project content, inlined values, whitespace, duplicate keys, malformed
or path-like references) and of the `$attachment` key in a project; the bound on the rebuilt size and on the limits themselves; create,
replace, conflict, busy lock, attachment reuse, a damaged existing attachment
that is not overwritten, and removal of unreferenced attachments only on
request. Only lumped networks are executed.

```sh
python -m pytest -q tests/sipi/test_project_bundle.py tests/sipi/test_graph_project.py tests/sipi/test_project_io.py
```
