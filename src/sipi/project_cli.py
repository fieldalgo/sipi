# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""``sipi project``: edit, plan and run project bundles from the command line.

Every command reads a bundle (``sipi.project_bundle``), applies one edit of
``SavedGraphProject`` and saves it with the digest of the index it read, so a
concurrent change is refused instead of overwritten. ``run`` saves after every
node. Exit codes: 0 done; 1 a calculation failed, was incomplete or raised;
2 usage, input, reading or a refused edit; 3 a save or output error; 4 the
bundle changed since it was read or its save lock exists; 130 interrupted.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import secrets
import sys

_DISTRIBUTIONS = ('sipi', 'galerkin', 'meshine')
_EXIT_CALCULATION, _EXIT_INPUT, _EXIT_SAVE, _EXIT_CONFLICT = 1, 2, 3, 4


def installed_artifacts(distributions=_DISTRIBUTIONS):
    """Host-declared artifacts of the installed distributions.

    Each item is ``kind: runtime`` with the distribution's version and the
    SHA-256 of its installed ``RECORD`` file, which lists the hash of every
    installed file. This identifies what is installed, not what ran.
    """
    from importlib import metadata
    items = []
    for name in distributions:
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError as error:
            raise ValueError(f'{name} is not installed as a distribution; pass --artifacts FILE') from error
        record = dist.read_text('RECORD')
        if record is None:
            raise ValueError(f'{name} has no installed RECORD file; pass --artifacts FILE')
        items.append(dict(component=name, version=dist.version, kind='runtime',
                          sha256=hashlib.sha256(record.encode('utf-8')).hexdigest()))
    return items


def _artifacts(args):
    if args.artifacts is None:
        return installed_artifacts()
    with open(args.artifacts, 'rb') as stream:
        data = stream.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise ValueError('artifacts file exceeds 1 MiB')
    from ._validation import _unique_object
    value = json.loads(data.decode('utf-8'), object_pairs_hook=_unique_object)
    if isinstance(value, dict) and value.get('schema') == 'sipi.artifact-declaration/1':
        value = value.get('items')
    from .execution_record import _artifact_declaration
    return _artifact_declaration(value)['items']


def run_id(design_id, node_id, now=None, token=None):
    """``<design>:<node>:<UTC time>-<8 hex>``; ``<UTC time>-<16 hex>`` when that exceeds 128 characters."""
    stamp = (now or datetime.now(timezone.utc)).strftime('%Y%m%dT%H%M%SZ')
    out = f'{design_id}:{node_id}:{stamp}-{token or secrets.token_hex(4)}'
    return out if len(out) <= 128 else f'{stamp}-{token or secrets.token_hex(8)}'


def _source(path, limit):
    from .cli import _read_input
    return _read_input(path, limit)


def _controls(args):
    out = {}
    if args.max_input_bytes is not None:
        out['max_input_bytes'] = args.max_input_bytes
    if args.max_evaluations is not None:
        out['max_evaluations'] = args.max_evaluations
    if args.diagnostic:
        out['diagnostics'] = sorted(set(args.diagnostic))
    return out or None


def _limit(args):
    return args.max_input_bytes or 64 * 1024 * 1024


class _Bundle:
    """The bundle as read, and saves that require it to be unchanged."""

    def __init__(self, args):
        from .project_bundle import read_bundle
        self.path = args.bundle
        loaded = read_bundle(self.path, max_index_bytes=args.max_index_bytes)
        self.project, self.sha256 = loaded.project, loaded.index_sha256

    def save(self, project):
        from .project_bundle import save_bundle
        receipt = save_bundle(self.path, project, expected_sha256=self.sha256)
        self.project, self.sha256 = project, receipt.index_sha256
        return receipt


def _design(project, args):
    design = args.design or project.design_ids[0]
    if design not in project.design_ids:
        raise ValueError(f'design {design} is not in this project')
    return design


def _status_rows(project, design, artifacts):
    return [dict(node=node, label=project.node(node)['label'], state=item.state, reason=item.reason,
                 run_id=item.run_id, definition_sha256=item.definition_sha256,
                 overridden=project.definition(design, node)['overridden'])
            for node, item in project.status(design, artifacts=artifacts).items()]


def _summary(project):
    data = project.to_dict()
    return dict(project_id=data['project_id'], title=data['title'],
                nodes=[dict(node=n['node_id'], label=n['label']) for n in data['nodes']],
                designs=[dict(design=d['design_id'], label=d['label'], overrides=sorted(d['overrides']),
                              records=[w['record']['run_id'] for w in d['records']], selected=d['selected'])
                         for d in data['designs']])


def _print(args, value, text):
    if args.json:
        sys.stdout.write(json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    else:
        sys.stdout.write(text if text.endswith('\n') else text + '\n')
    sys.stdout.flush()


def _table(rows, keys):
    cells = [[str('-' if row[k] is None else row[k]) for k in keys] for row in rows]
    widths = [max([len(k)] + [len(c[i]) for c in cells]) for i, k in enumerate(keys)]
    lines = ['  '.join(k.ljust(w) for k, w in zip(keys, widths)).rstrip()]
    lines += ['  '.join(c.ljust(w) for c, w in zip(cell, widths)).rstrip() for cell in cells]
    return '\n'.join(lines)


def _edit(args, change, message):
    bundle = _Bundle(args)
    project = change(bundle.project)
    receipt = bundle.save(project)
    _print(args, dict(ok=True, message=message, index_sha256=receipt.index_sha256), message)


def _init(args):
    from .graph_project import SavedGraphProject
    from .project_bundle import save_bundle
    text = _source(args.source, _limit(args))
    project = SavedGraphProject(
        [dict(node_id=args.node, label=args.node_label or args.node, source_text=text, controls=_controls(args))],
        project_id=args.project_id, design_id=args.design_id, title=args.title,
        label=args.design_label or args.design_id)
    receipt = save_bundle(args.bundle, project)
    _print(args, dict(ok=True, index_sha256=receipt.index_sha256), f'created {args.bundle}')


def _upgrade(args):
    from .graph_project import upgrade_project
    from .project_bundle import save_bundle
    from .project_io import read_project
    old = read_project(args.old, max_project_bytes=args.max_index_bytes).project
    project = upgrade_project(old, node_id=args.node_id, node_label=args.node_label,
                              max_project_bytes=64 * 1024 * 1024)
    receipt = save_bundle(args.new, project)
    _print(args, dict(ok=True, index_sha256=receipt.index_sha256),
           f'converted {args.old} (sipi.project/1) to {args.new}; the original is unchanged')


def _status(args):
    project = _Bundle(args).project
    design = _design(project, args)
    rows = _status_rows(project, design, _artifacts(args))
    _print(args, dict(design=design, nodes=rows),
           f'design {design}\n' + _table(rows, ('node', 'state', 'reason', 'run_id')))


def _plan(args):
    project = _Bundle(args).project
    design = _design(project, args)
    nodes = list(project.plan(design, args.targets, artifacts=_artifacts(args)))
    _print(args, dict(design=design, plan=nodes),
           '\n'.join(nodes) if nodes else 'nothing to run: every target is current')


def _run(args):
    from .execution_record import SavedExecutionRecord
    bundle = _Bundle(args)
    design = _design(bundle.project, args)
    artifacts = _artifacts(args)
    planned = list(bundle.project.plan(design, args.targets, artifacts=artifacts))
    done, status = [], 0
    for node in planned:
        request = bundle.project.prepare(design, node, artifacts=artifacts)
        if not args.json:
            print(f'running {node}', file=sys.stderr, flush=True)
        try:
            receipt = request.run()
        except Exception as error:  # nothing to record: an exception is not a receipt
            done.append(dict(node=node, run_id=None, status='exception', error=str(error)))
            status = _EXIT_CALCULATION
            break
        state = receipt['execution']['status']
        # A failed or incomplete record is kept as history; it is not a current
        # result, so the node is planned again and nothing downstream runs on it.
        record = SavedExecutionRecord(request, receipt, run_id=run_id(design, node), artifacts=artifacts)
        project = bundle.project.attach_record(design, node, record,
                                               select=args.select and state == 'complete')
        row = dict(node=node, run_id=record.run_id, status=state)
        if state != 'complete':
            row['error'] = (receipt['execution'].get('error') or {}).get('message')
        try:
            bundle.save(project)
        except Exception:
            done.append(dict(row, saved=False))
            raise
        done.append(row)
        if state != 'complete':
            status = _EXIT_CALCULATION
            break
    rows = [dict(row, saved=row.get('saved', row['run_id'] is not None)) for row in done]
    text = _table(rows, ('node', 'status', 'run_id')) if rows else 'nothing to run: every target is current'
    for row in rows:
        if row.get('error'):
            print(f'sipi: project: node {row["node"]}: {row["status"]}: {row["error"]}', file=sys.stderr)
    _print(args, dict(design=design, planned=planned, runs=rows), text)
    return status


def _show(args):
    project = _Bundle(args).project
    if args.run:
        design, node, record = project.find_record(args.run)
        value = dict(design=design, node=node, record=json.loads(record.dumps()))
        _print(args, value, json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False))
    elif args.node:
        value = project.definition(_design(project, args), args.node)
        _print(args, value, value['source_text'])
    else:
        value = _summary(project)
        lines = [f'{value["title"]} ({value["project_id"]})', 'nodes:']
        lines += [f'  {n["node"]}  {n["label"]}' for n in value['nodes']]
        lines.append('designs:')
        for d in value['designs']:
            lines.append(f'  {d["design"]}  {d["label"]}  overrides={",".join(d["overrides"]) or "-"}'
                         f'  records={len(d["records"])}  selected={len(d["selected"])}')
        _print(args, value, '\n'.join(lines))


def _node(args):
    if args.node_command == 'rm':
        return _edit(args, lambda p: p.remove_node(args.node), f'removed node {args.node}')
    text = _source(args.source, _limit(args))
    if args.node_command == 'add':
        return _edit(args, lambda p: p.add_node(args.node, args.label or args.node, text, controls=_controls(args)),
                     f'added node {args.node}')
    return _edit(args, lambda p: p.update_node(args.node, text, controls=_controls(args), label=args.label),
                 f'updated node {args.node}')


def _design_command(args):
    action = args.design_command
    if action == 'add':
        if args.copy_from:
            return _edit(args, lambda p: p.duplicate_design(args.copy_from, args.design, args.label or args.design),
                         f'added design {args.design} (overrides of {args.copy_from})')
        return _edit(args, lambda p: p.add_design(args.design, args.label or args.design), f'added design {args.design}')
    if action == 'rm':
        return _edit(args, lambda p: p.remove_design(args.design), f'removed design {args.design}')
    if action == 'clear':
        return _edit(args, lambda p: p.clear_override(args.design, args.node),
                     f'design {args.design}: node {args.node} uses the shared definition')
    text = _source(args.source, _limit(args))
    return _edit(args, lambda p: p.set_override(args.design, args.node, text, controls=_controls(args)),
                 f'design {args.design}: node {args.node} overridden')


def _select(args):
    if args.clear == (args.run is not None):
        raise ValueError('give either a run ID or --clear')
    run = args.run
    message = f'design {args.design}: node {args.node} ' + ('selection cleared' if run is None else f'selects {run}')
    return _edit(args, lambda p: p.select_record(args.design, args.node, run), message)


def _gc(args):
    from .project_bundle import remove_unreferenced
    bundle = _Bundle(args)
    removed = remove_unreferenced(args.bundle, expected_sha256=bundle.sha256)
    _print(args, dict(removed=list(removed)), f'removed {len(removed)} unreferenced attachments')


def _add_controls(command):
    command.add_argument('--max-input-bytes', type=int, default=None,
                         help='Request control saved with the node (default 262144 for a new node).')
    command.add_argument('--max-evaluations', type=int, default=None)
    command.add_argument('--diagnostic', action='append', default=[], choices=['characteristic', 'modes'])


def add_parser(subcommands):
    """Add ``sipi project`` and its commands to the ``sipi`` parser."""
    project = subcommands.add_parser('project', help='Edit, plan and run project bundles (experimental).')
    actions = project.add_subparsers(dest='project_command', required=True)

    def command(parent, name, help_text, bundle=True):
        out = parent.add_parser(name, help=help_text)
        if bundle:
            out.add_argument('bundle', help='Project bundle directory.')
        out.add_argument('--json', action='store_true', help='Write one JSON object to standard output.')
        out.add_argument('--max-index-bytes', type=int, default=64 * 1024 * 1024, help=argparse.SUPPRESS)
        return out

    init = command(actions, 'init', 'Create a bundle with one node and one design.')
    init.add_argument('source', help='Saved document of the first node (JSON path, or -).')
    init.add_argument('--project-id', required=True)
    init.add_argument('--title', required=True)
    init.add_argument('--node', default='main')
    init.add_argument('--node-label')
    init.add_argument('--design-id', default='baseline')
    init.add_argument('--design-label')
    _add_controls(init)
    upgrade = command(actions, 'upgrade', 'Convert a sipi.project/1 file to a new bundle.', bundle=False)
    upgrade.add_argument('old', help='sipi.project/1 file (unchanged).')
    upgrade.add_argument('new', help='New bundle directory.')
    upgrade.add_argument('--node-id', default='main')
    upgrade.add_argument('--node-label')
    for name, help_text in (('status', 'State of every node in a design.'),
                            ('plan', 'Nodes to run for targets, upstream first.'),
                            ('run', 'Run the plan for targets and save each record.')):
        out = command(actions, name, help_text)
        if name != 'status':
            out.add_argument('targets', nargs='+', help='Target node IDs.')
        out.add_argument('--design', help='Design ID (default: the first design).')
        out.add_argument('--artifacts', help='JSON file of artifact items (default: installed sipi, galerkin, meshine).')
        if name == 'run':
            out.add_argument('--select', action='store_true', help='Select each complete record in the design.')
    show = command(actions, 'show', 'Summary, a node definition (--node) or a record (--run).')
    show.add_argument('--design')
    group = show.add_mutually_exclusive_group()
    group.add_argument('--node')
    group.add_argument('--run')
    node = actions.add_parser('node', help='Add, update or remove shared nodes.')
    node_actions = node.add_subparsers(dest='node_command', required=True)
    for name in ('add', 'set', 'rm'):
        out = command(node_actions, name, {'add': 'Add a node.', 'set': 'Replace a node definition.',
                                           'rm': 'Remove a node with its records.'}[name])
        out.add_argument('node')
        if name != 'rm':
            out.add_argument('source', help='Saved document (JSON path, or -).')
            out.add_argument('--label')
            _add_controls(out)
    design = actions.add_parser('design', help='Add, override, clear or remove designs.')
    design_actions = design.add_subparsers(dest='design_command', required=True)
    add = command(design_actions, 'add', 'Add a design.')
    add.add_argument('design')
    add.add_argument('--label')
    add.add_argument('--copy-from', help='Copy the overrides of this design.')
    override = command(design_actions, 'override', 'Give a design its own definition of a node.')
    override.add_argument('design')
    override.add_argument('node')
    override.add_argument('source', help='Saved document (JSON path, or -).')
    _add_controls(override)
    clear = command(design_actions, 'clear', 'Return a design node to the shared definition.')
    clear.add_argument('design')
    clear.add_argument('node')
    remove = command(design_actions, 'rm', 'Remove a design and its records.')
    remove.add_argument('design')
    select = command(actions, 'select', 'Select a record for a node in a design, or clear it.')
    select.add_argument('design')
    select.add_argument('node')
    select.add_argument('run', nargs='?')
    select.add_argument('--clear', action='store_true')
    command(actions, 'gc', 'Remove attachments the bundle no longer refers to.')
    return project


_HANDLERS = dict(init=_init, upgrade=_upgrade, status=_status, plan=_plan, run=_run, show=_show, node=_node,
                 design=_design_command, select=_select, gc=_gc)


def main(args):
    """Run one parsed ``sipi project`` command and return its exit code."""
    from .project_io import ProjectBusyError, ProjectConflictError, ProjectSaveError
    try:
        return _HANDLERS[args.project_command](args) or 0
    except ProjectBusyError as error:
        print(f'sipi: project: {error}: {error.lock_path}', file=sys.stderr)
        return _EXIT_CONFLICT
    except ProjectConflictError as error:
        print(f'sipi: project: {error}; nothing was saved, run the command again', file=sys.stderr)
        return _EXIT_CONFLICT
    except FileExistsError as error:
        print(f'sipi: project: {error}', file=sys.stderr)
        return _EXIT_INPUT
    except ProjectSaveError as error:
        print(f'sipi: project: save failed: {error}', file=sys.stderr)
        return _EXIT_SAVE
    except (ValueError, TypeError) as error:
        print(f'sipi: project: {error}', file=sys.stderr)
        return _EXIT_INPUT
    except OSError as error:
        # Reading a bundle, a document or an artifacts file names the path; a failed write does not.
        reading = isinstance(error, FileNotFoundError) or getattr(error, 'filename', None) is not None
        print(f'sipi: project: {error}', file=sys.stderr)
        return _EXIT_INPUT if reading else _EXIT_SAVE
