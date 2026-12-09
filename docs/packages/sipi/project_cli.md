# Project commands (experimental, stage 3)

[한국어](../../locales/ko/pages/packages/sipi/project_cli.md) · [Saved-input commands](cli.md) · [Project bundles](project_bundle.md) · [Projects of nodes and designs](graph_project.md)

`sipi project` edits, plans and runs a [project of nodes and designs](graph_project.md)
kept as a [project bundle](project_bundle.md). Every command reads the bundle,
makes one edit and saves it with the digest of the index it read, so a change
made meanwhile by another command is refused, never overwritten. The commands
and their output may change.

```sh
sipi project init board channel.json --project-id demo:board --title "Board" --node channel
sipi project node add board load load.json
sipi project plan board load                  # channel, then load
sipi project run board load --select          # runs both, saves after each
sipi project design add board b --label "75 ohm"
sipi project design override board b load load75.json
sipi project status board --design b          # channel current (reused), load stale
sipi project run board load --design b        # runs only load
sipi project show board --json
```

## Commands

| Command | Effect |
|---|---|
| `init BUNDLE SOURCE --project-id ID --title T [--node main] [--node-label L] [--design-id baseline] [--design-label L]` | Create a bundle with one node and one design (a new bundle only). |
| `upgrade OLD NEW [--node-id main] [--node-label L]` | Convert a `sipi.project/1` file to a new bundle; the file is not changed. |
| `node add BUNDLE NODE SOURCE [--label L]`, `node set BUNDLE NODE SOURCE [--label L]`, `node rm BUNDLE NODE` | Add, replace or remove a shared node. |
| `design add BUNDLE DESIGN [--label L] [--copy-from DESIGN]` | Add a design, optionally with the overrides of another. |
| `design override BUNDLE DESIGN NODE SOURCE`, `design clear BUNDLE DESIGN NODE`, `design rm BUNDLE DESIGN` | Give a design its own node definition, return to the shared one, remove a design. |
| `select BUNDLE DESIGN NODE RUN_ID`, `select BUNDLE DESIGN NODE --clear` | Select a record for a node in a design, or clear the selection. |
| `status BUNDLE [--design D]` | State, reason and run ID of every node. |
| `plan BUNDLE TARGET... [--design D]` | The nodes to run, upstream first. |
| `run BUNDLE TARGET... [--design D] [--select]` | Run the plan, attaching and saving each record. |
| `show BUNDLE [--design D] [--node NODE \| --run RUN_ID]` | A summary, a node's text as the design sees it, or a stored record. |
| `gc BUNDLE` | Remove attachments the bundle no longer refers to. |

`SOURCE` is a saved document (a path, or `-` for standard input); it is kept as
written. `--max-input-bytes`, `--max-evaluations` and `--diagnostic
characteristic|modes` set the node's request controls (defaults as in
[`sipi run`](cli.md)); `node set` and `design override` keep the current
controls unless given. `--design` defaults to the first design. Every command
takes `--json`.

## Engine artifacts

`status`, `plan` and `run` need the engine artifacts the results are bound to.
By default they are the installed `sipi`, `galerkin` and `meshine`
distributions: one item each with `kind: runtime`, the distribution version
and the SHA-256 of its installed `RECORD` file, which lists the hash of every
installed file. A source checkout without installed distributions is refused
with `pass --artifacts FILE`. `--artifacts FILE` reads a JSON list of items, or
a whole `sipi.artifact-declaration/1` object, instead. Like every artifact
declaration these are host declarations: they identify what is installed, not
what ran. A result run with other artifacts is `stale` with reason
`engine-changed`.

## Running

`run` takes the plan for the targets and, node by node, prepares the request,
runs it, attaches the record (and selects it with `--select`) and saves the
bundle. Completed nodes therefore stay saved when a later node fails or the
command is interrupted. Run IDs are `<design>:<node>:<UTC time>-<8 hex>`, for
example `b:load:20261208T134111Z-a520cfa4`, or `<UTC time>-<16 hex>` when that
would exceed 128 characters.

A failed or incomplete execution stops the run with exit code 1 and is
reported with its error. Its record is saved as history (never selected); it
is not a current result, so `status` shows the node `stale` with reason
`run-not-complete` and the next `run` runs it again. An exception produces no
receipt, so nothing is stored for it. Progress lines go to standard error.

## Output and exit codes

Text output is for people. `--json` writes one JSON object to standard output:

| Command | JSON |
|---|---|
| `status` | `{"design", "nodes": [{"node", "label", "state", "reason", "run_id", "definition_sha256", "overridden"}]}` |
| `plan` | `{"design", "plan": [node IDs]}` |
| `run` | `{"design", "planned": [...], "runs": [{"node", "run_id", "status", "saved", "error"?}]}` |
| `show` | the summary (`project_id`, `title`, `nodes`, `designs`), the definition, or `{"design", "node", "record"}` |
| edits, `init`, `upgrade` | `{"ok": true, "index_sha256", "message"?}` |
| `gc` | `{"removed": [digests]}` |

| Exit | Meaning |
|---|---|
| 0 | Done. |
| 1 | A calculation failed, was incomplete or raised; earlier nodes of the run are saved. |
| 2 | Usage, reading (bundle, document, artifacts) or a refused edit; nothing was saved. |
| 3 | Saving failed; the error says whether the new index may already be published. |
| 4 | The bundle changed since this command read it, or its save lock exists; nothing was saved. |
| 130 | Interrupted. |

Errors go to standard error as `sipi: project: ...`. A lock is never removed
automatically; remove `.sipi-project-bundle.lock` only when no writer is
running.

## Tests

`tests/sipi/test_project_cli.py` (11 tests) runs every command through
`sipi.cli.main`: plan, run, reuse of another design's upstream result, status
reasons (also after an engine change), JSON and text output, edits, selection,
`gc`, conversion of a version-1 file, refusals (exit 2, nothing saved), a lock
and a concurrent change (exit 4), a failed save (exit 3), failed and raising
calculations (exit 1, the failed record kept as stale history, then a successful retry), the installed-artifact
declaration, the run ID rule, and that building the `sipi` parser does not
import the project modules. Only lumped networks are executed.
