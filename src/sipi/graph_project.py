# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental saved projects of connected nodes and design variants (``sipi.project/2``).

Stage 2 of the project graph. A project holds shared node definitions (saved
documents that may reference each other, see ``sipi.project_graph``) and
designs. A design is a what-if: it overrides some nodes and keeps its own
result history and explicit selections. Nodes a design does not change have
the same definition as in every other design, so their stored results are
reused instead of being run again.

A stored result is never trusted for what it claims to belong to. Each record
is kept with its node ID and the upstream runs it consumed, and is bound again
by ``ProjectGraph.bind`` whenever the project is read; a record that does not
bind to a design's current definitions stays in the history and is not
current.

Everything here is a pure function of its inputs: no file I/O, no processes
and no field solves. ``sipi.project/1`` and ``SavedProject`` are unchanged;
``upgrade_project`` converts a version-1 project explicitly and leaves the
original as it is. This module is not exported from the package top level and
its interface may change.
"""
from dataclasses import dataclass, field, replace
import hashlib
import json

from ._validation import _float, _integer, _json_copy, _keys, _reject_number, _unique_object
from .execution_record import (SavedExecutionRecord, _artifact_declaration, _canonical, _digest, _matches, _RUN,
                               _DIGEST)
from .execution_request import SavedExecutionRequest
from .project import SavedProject, _label
from .project_graph import ProjectGraph, _Unavailable

__all__ = ['SavedGraphProject', 'upgrade_project']

SCHEMA = 'sipi.project/2'
_DEFAULT_LIMIT = 16 * 1024 * 1024  # as sipi.project/1 and project graphs
_MAX_LIMIT = 1024 * 1024 * 1024  # opt in: a record keeps its own text, the snapshot holds the rest once
_MAX_RECORD_BYTES = 64 * 1024 * 1024  # the limit of one execution record
_GRAPH_LIMIT = 64 * 1024 * 1024  # node definitions of one design (ProjectGraph's largest)
_MAX_NODES = 256
_MAX_DESIGNS = 64
_MAX_RECORDS = 512
_CONTROLS = ('max_input_bytes', 'max_evaluations', 'diagnostics')
_DIAGNOSTICS = ('characteristic', 'modes')
_CACHE_BYTES = 256 * 1024 * 1024
_MAX_CHAIN = 64  # consumed runs followed from one record; reference paths are at most 32 nodes


def _sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _weight(value):
    if isinstance(value, str):
        return len(value)
    if isinstance(value, tuple):
        return sum(_weight(item) for item in value)
    if isinstance(value, SavedExecutionRequest):
        return len(value.source_text) + len(value.input_json)
    if isinstance(value, SavedExecutionRecord):
        return len(value.dumps())
    return 64


class _Cache(dict):
    """Reader results shared by the snapshots of one project; oldest entries leave first.

    It keeps only values that depend on their keys alone (normalized
    documents, requests, exported results, validated records, graphs and
    bindings), so sharing it never changes a result.
    """
    def __init__(self, max_bytes=_CACHE_BYTES):
        super().__init__()
        self._max, self._bytes, self._weights = max_bytes, 0, {}

    def put(self, key, value, weight=None):
        if key in self:
            return self[key]
        weight = _weight(key) + (_weight(value) if weight is None else weight)
        super().__setitem__(key, value)
        self._weights[key] = weight
        self._bytes += weight
        while self._bytes > self._max and len(self) > 1:
            oldest = next(iter(self))
            self._bytes -= self._weights.pop(oldest)
            super().__delitem__(oldest)
        return value

    def __setitem__(self, key, value):
        self.put(key, value)


def _checked_controls(value, where):
    _keys(value, _CONTROLS, where=where)
    _integer('max_input_bytes', value['max_input_bytes'], 1)
    _integer('max_evaluations', value['max_evaluations'], 2, 10000)
    chosen = value['diagnostics']
    if (not isinstance(chosen, list) or any(item not in _DIAGNOSTICS for item in chosen)
            or chosen != sorted(set(chosen))):
        raise ValueError(f'{where} must be canonical')


def _new_controls(value, default=None):
    """Canonical controls from optional caller input; defaults are those of requests."""
    if value is None:
        return _json_copy(default) if default is not None else dict(
            max_input_bytes=SavedExecutionRequest.max_input_bytes,
            max_evaluations=SavedExecutionRequest.max_evaluations, diagnostics=[])
    value = _json_copy(value)
    _keys(value, (), _CONTROLS, where='controls')
    out = dict(_new_controls(None), **value)
    if not isinstance(out['diagnostics'], list) or any(not isinstance(item, str) for item in out['diagnostics']):
        raise ValueError('diagnostics must be a list of names')
    out['diagnostics'] = sorted(out['diagnostics'])
    return out


def _definition(value, where):
    """Check one node definition: original text within its own byte limit and canonical controls."""
    _checked_controls(value['controls'], f'{where} controls')
    text = value['source_text']
    if not isinstance(text, str):
        raise ValueError(f'{where}: source_text must be original JSON text')
    if len(text.encode('utf-8')) > value['controls']['max_input_bytes']:
        raise ValueError(f'{where}: source_text exceeds its max_input_bytes')


def _parse(text, where):
    try:
        document = json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_number,
                              parse_float=_float)
    except ValueError as error:
        raise ValueError(f'{where}: {error}') from error
    if not isinstance(document, dict):
        raise ValueError(f'{where}: source_text must be a JSON object')
    return document


def _consumed(rows, where):
    if not isinstance(rows, list) or len(rows) > _MAX_NODES:
        raise ValueError(f'{where}: consumed must list at most {_MAX_NODES} upstream results')
    seen = set()
    for row in rows:
        _keys(row, ('node', 'request_id', 'run_id', 'artifacts'), where=f'{where} consumed result')
        if (not _matches(_RUN, row['node']) or not _matches(_DIGEST, row['request_id'])
                or not _matches(_RUN, row['run_id']) or row['node'] in seen):
            raise ValueError(f'{where}: consumed results need a unique node, a request ID and a run ID')
        seen.add(row['node'])
        if _canonical(_artifact_declaration(_json_copy(row['artifacts']))['items']) != _canonical(row['artifacts']):
            raise ValueError(f'{where}: consumed artifacts must be canonical declared items')


class _State:
    """What one snapshot derives from its content: graphs per design and bindings."""
    def __init__(self, data, cache):
        self.data, self.cache = data, cache
        self.nodes = {node['node_id']: node for node in data['nodes']}
        self.pool, self.records, self.home = {}, {}, {}
        self.graphs, self.tokens, self.supports = [], {}, {}

    # -- graphs -----------------------------------------------------------
    def effective(self, design):
        """The design's nodes: shared definitions with its overrides applied."""
        overrides = design['overrides']
        return [(node_id, overrides.get(node_id, node)['source_text'], overrides.get(node_id, node)['controls'])
                for node_id, node in self.nodes.items()]

    def build_graph(self, design):
        nodes = self.effective(design)
        key = ('graph', _sha256(_canonical(nodes)))
        graph = self.cache.get(key)
        if graph is None:
            where = f'design {design["design_id"]}: ' if design['overrides'] else ''
            try:
                documents = {node_id: _parse(text, f'node {node_id}') for node_id, text, _ in nodes}
                graph = ProjectGraph(documents, controls={node_id: controls for node_id, _, controls in nodes},
                                     max_graph_bytes=_GRAPH_LIMIT, source_texts={n: text for n, text, _ in nodes},
                                     shared=self.cache)
                # Every node that can be read without results must be a valid document now.
                for node_id, _, controls in nodes:
                    if graph.consumes_results(node_id):
                        continue
                    try:
                        graph.definition_sha256(node_id)
                        if controls['diagnostics']:
                            graph.request(node_id)
                    except (ValueError, TypeError) as error:
                        raise ValueError(f'node {node_id}: {error}') from error
            except ValueError as error:
                raise ValueError(f'{where}{error}') from error
            self.cache.put(key, graph, sum(len(text) for _, text, _ in nodes))
        self.graphs.append((key[1], graph))

    # -- bindings ---------------------------------------------------------
    def token(self, run_id, opened=()):
        """Identity of a stored record with everything its binding depends on."""
        if run_id not in self.tokens:
            wrapper = self.pool.get(run_id)
            if wrapper is None or run_id in opened or len(opened) > _MAX_CHAIN:
                return 'missing'
            inner = [self.token(row['run_id'], opened + (run_id,)) for row in wrapper['consumed']]
            self.tokens[run_id] = _sha256(_canonical([wrapper['node_id'], wrapper['record']['content_sha256'],
                                                      wrapper['consumed'], inner]))
        return self.tokens[run_id]

    def bound(self, index, run_id, opened=()):
        """The record bound again in the design's graph by ``ProjectGraph.bind``, or None."""
        key = ('bound', self.graphs[index][0], self.token(run_id))
        hit = self.cache.get(key)
        if hit is None:
            hit = self.cache.put(key, self._bind(index, run_id, opened) or False)
        return hit or None

    def support(self, index, run_id):
        """The bindings a consumer's record is bound with: its consumed runs, upstream first."""
        if (index, run_id) not in self.supports:
            out = []
            for row in self.pool[run_id]['consumed']:
                out.extend(self.support(index, row['run_id']))
                out.append(self.bound(index, row['run_id']))
            self.supports[index, run_id] = tuple({id(item): item for item in out}.values())
        return self.supports[index, run_id]

    def _bind(self, index, run_id, opened):
        wrapper, graph = self.pool.get(run_id), self.graphs[index][1]
        if wrapper is None or run_id in opened or len(opened) > _MAX_CHAIN:
            return None
        node, consumed, record = wrapper['node_id'], wrapper['consumed'], self.records[run_id]
        if not graph.consumes_results(node):
            if consumed or wrapper['record']['receipt']['request']['input_sha256'] != graph.input_sha256(node):
                return None
            try:
                return graph.bind(node, record)
            except ValueError:
                return None
        if not consumed:
            return None
        allowed, items = graph.consumed_nodes(node), consumed[0]['artifacts']
        for row in consumed:
            upstream = self.pool.get(row['run_id'])
            if (row['node'] not in allowed or row['artifacts'] != items or upstream is None
                    or upstream['node_id'] != row['node']):
                return None
            bound = self.bound(index, row['run_id'], opened + (run_id,))
            if bound is None or bound.request_id != row['request_id']:
                return None
        support = self.support(index, run_id)
        try:
            # A cheap refusal first: a record run for another request (another design's
            # consumer) is not opened, so binding the pool stays linear in its size.
            if graph.request(node, support, artifacts=items).request_id != \
                    wrapper['record']['receipt']['request']['request_id']:
                return None
            bound = graph.bind(node, record, support, artifacts=items)
        except (ValueError, _Unavailable):  # an upstream of this support has no usable result
            return None
        # The stored rows are checked against the binding just made, never taken on trust.
        return bound if _canonical(list(bound.consumed)) == _canonical(consumed) else None

    def results(self, index):
        """Bindings a design may use: every record of the project that binds in its graph.

        A node with an explicit selection in the design offers only that record.
        """
        selected = self.data['designs'][index]['selected']
        out = []
        for run_id, wrapper in self.pool.items():
            if selected.get(wrapper['node_id'], run_id) == run_id:
                bound = self.bound(index, run_id)
                if bound is not None:
                    out.append(bound)
        return tuple(out)


class _RecordText:
    """A validated record standing in a project view as its canonical text."""
    __slots__ = ('text',)

    def __init__(self, text):
        self.text = text


def _pieces(value, depth=5):
    """The canonical JSON of ``value`` in pieces: containers near the top are split, so
    the text of a large project is hashed and measured without being built at once."""
    if isinstance(value, _RecordText):
        yield value.text
    elif depth and isinstance(value, dict):
        yield '{'
        for i, key in enumerate(sorted(value)):
            yield (',' if i else '') + json.dumps(key, ensure_ascii=False) + ':'
            yield from _pieces(value[key], depth - 1)
        yield '}'
    elif depth and isinstance(value, list):
        yield '['
        for i, item in enumerate(value):
            if i:
                yield ','
            yield from _pieces(item, depth - 1)
        yield ']'
    else:
        yield _canonical(value)


def _measured(data):
    """(UTF-8 bytes of the canonical text of ``data``, ``_digest(data)``) without building the text."""
    body = {key: value for key, value in data.items() if key != 'content_sha256'}
    digest, size = hashlib.sha256(), 0
    for piece in _pieces(body):
        raw = piece.encode('utf-8')
        digest.update(raw)
        size += len(raw)
    if 'content_sha256' in data:  # it sorts first: '{"content_sha256":"…",' then the body without '{'
        size += len(('{"content_sha256":' + json.dumps(data['content_sha256'], ensure_ascii=False) + ',')
                    .encode('utf-8')) - 1
    return size, digest.hexdigest()


def _light(raw):
    """What the snapshot keeps of a stored record besides the record itself."""
    request = raw['receipt']['request']
    return dict(run_id=raw['run_id'], content_sha256=raw['content_sha256'],
                receipt=dict(request=dict(input_sha256=request['input_sha256'], request_id=request['request_id'])))


def _is_light(raw):
    return isinstance(raw, dict) and 'schema' not in raw


def _view(data, known):
    """``data`` with each light record entry standing as the text of its known record.

    Only the containers on the way to the records are copied; ``known`` maps run
    IDs to (validated record, light entry).
    """
    if not isinstance(data, dict) or not isinstance(data.get('designs'), list):
        return data
    designs = []
    for design in data['designs']:
        if not isinstance(design, dict) or not isinstance(design.get('records'), list):
            designs.append(design)
            continue
        records = []
        for wrapper in design['records']:
            raw = wrapper.get('record') if isinstance(wrapper, dict) else None
            entry = known.get(raw.get('run_id')) if _is_light(raw) else None
            records.append(dict(wrapper, record=_RecordText(entry[0].dumps())) if entry and entry[1] == raw
                           else wrapper)
        designs.append(dict(design, records=records))
    return dict(data, designs=designs)


def _known(state):
    return {run_id: (state.records[run_id], wrapper['record']) for run_id, wrapper in state.pool.items()}


def _validated(data, limit, cache, *, repair=False, copy=True, known=None):
    """Canonical text and derived state; ``repair`` drops selections an edit made invalid.

    ``copy=False`` takes ownership of ``data`` (parsed here, never shared with a
    caller): its record bodies are replaced by light entries as they are
    validated, so the snapshot keeps each record's text once. ``known`` (edits
    only) gives the records of the previous snapshot: a light entry equal to
    the one kept for a known record stands for that record, already validated;
    every other entry is validated in full.
    """
    known = {} if known is None else known
    if copy:
        data = _json_copy(data)
    if isinstance(data, dict) and data.get('schema') == 'sipi.project/1':
        raise ValueError('sipi.project/1 is read by SavedProject; convert it explicitly with upgrade_project')
    _keys(data, ('schema', 'project_id', 'title', 'nodes', 'designs', 'content_sha256'), where='project')
    if data['schema'] != SCHEMA or not _matches(_RUN, data['project_id']):
        raise ValueError('unsupported project schema or invalid project_id')
    size, digest = _measured(_view(data, known))
    if repair:
        data['content_sha256'] = digest
    if size > limit:
        raise ValueError('saved project exceeds max_project_bytes')
    _label(data['title'], 'title', 512)
    if not _matches(_DIGEST, data['content_sha256']) or data['content_sha256'] != digest:
        raise ValueError('project content digest mismatch')
    nodes, designs = data['nodes'], data['designs']
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= _MAX_NODES:
        raise ValueError(f'project must contain 1..{_MAX_NODES} nodes')
    node_ids = set()
    for node in nodes:
        _keys(node, ('node_id', 'label', 'source_text', 'controls'), where='project node')
        if not _matches(_RUN, node['node_id']) or node['node_id'] in node_ids:
            raise ValueError('node IDs must be valid and unique')
        node_ids.add(node['node_id'])
        _label(node['label'], 'label', 256)
        _definition(node, f'node {node["node_id"]}')
    if not isinstance(designs, list) or not 1 <= len(designs) <= _MAX_DESIGNS:
        raise ValueError(f'project must contain 1..{_MAX_DESIGNS} designs')
    state = _State(data, cache)
    design_ids = set()
    for design in designs:
        _keys(design, ('design_id', 'label', 'overrides', 'records', 'selected'), where='project design')
        ident = design['design_id']
        if not _matches(_RUN, ident) or ident in design_ids:
            raise ValueError('design IDs must be valid and unique')
        design_ids.add(ident)
        _label(design['label'], 'label', 256)
        overrides, records, selected = design['overrides'], design['records'], design['selected']
        if not isinstance(overrides, dict) or any(node not in node_ids for node in overrides):
            raise ValueError(f'design {ident}: overrides must map existing node IDs')
        for node, override in overrides.items():
            _keys(override, ('source_text', 'controls'), where=f'design {ident} override')
            _definition(override, f'design {ident}: node {node}')
        if not isinstance(records, list) or len(state.pool) + len(records) > _MAX_RECORDS:
            raise ValueError(f'project must contain at most {_MAX_RECORDS} execution records')
        for wrapper in records:
            _keys(wrapper, ('node_id', 'consumed', 'record'), where='project record')
            if wrapper['node_id'] not in node_ids:
                raise ValueError(f'design {ident}: a record names an unknown node')
            raw = wrapper['record']
            if known and _is_light(raw):
                entry = known.get(raw.get('run_id'))
                if entry is None or entry[1] != raw:
                    raise ValueError(f'design {ident}: a record entry is not a stored record')
                run_id = raw['run_id']
                if run_id in state.pool:
                    raise ValueError('execution run IDs must be unique across the project')
                _consumed(wrapper['consumed'], f'record {run_id}')
                state.pool[run_id], state.records[run_id], state.home[run_id] = wrapper, entry[0], ident
                continue
            record_text = _canonical(raw)
            size = len(record_text.encode('utf-8'))
            key = ('record', hashlib.sha256(record_text.encode('utf-8')).hexdigest())
            record = cache.get(key)
            if record is None or size > limit:
                limit_record = min(limit, _MAX_RECORD_BYTES)
                # data is this function's own (parsed here or copied above), so the record need not copy it.
                record = cache.put(key, SavedExecutionRecord._owned(raw, record_text, limit_record), 0)
            del record_text
            run_id = raw['run_id']
            if run_id in state.pool:
                raise ValueError('execution run IDs must be unique across the project')
            _consumed(wrapper['consumed'], f'record {run_id}')
            wrapper['record'] = _light(raw)  # the record object holds the body
            state.pool[run_id], state.records[run_id], state.home[run_id] = wrapper, record, ident
        if not isinstance(selected, dict) or any(not _matches(_RUN, run) for run in selected.values()):
            raise ValueError(f'design {ident}: selected must map node IDs to run IDs')
    for design in designs:
        state.build_graph(design)
    changed = False
    for index, design in enumerate(designs):
        for node, run_id in list(design['selected'].items()):
            wrapper = state.pool.get(run_id)
            reason = None
            if node not in node_ids or wrapper is None or wrapper['node_id'] != node:
                reason = f'the selection of node {node} does not identify a record of that node'
            elif state.bound(index, run_id) is None:
                reason = f'the selected result of node {node} does not match its current definition'
            if reason is None:
                continue
            if not repair:
                raise ValueError(f'design {design["design_id"]}: {reason}')
            del design['selected'][node]
            changed = True
    view = _view(data, _known(state))
    if changed:
        data['content_sha256'] = _measured(view)[1]
        view['content_sha256'] = data['content_sha256']
    return ''.join(_pieces(view)), state


@dataclass(frozen=True, init=False)
class SavedGraphProject:
    """Shared node definitions, design variants and their stored results in one snapshot.

    ``nodes`` are saved documents as original JSON text; inside a project a
    nested document may be a reference to another node (``sipi.project_graph``).
    A design overrides nodes with its own text and controls; every other node
    keeps the shared definition. Edits return new snapshots.

    Results are bound to node definitions, not to designs: a record stored in
    any design is current in every design whose graph gives that node the same
    definition (and, for a node that consumes results, the same upstream
    results). ``status`` and ``plan`` use them automatically. ``current_record``
    is separate: it returns only the record a design selected explicitly, and
    a node with a selection passes on that record and no other.

    Loading and editing never calculate and never touch files. Digests detect
    content changes, not authenticity; artifact metadata remains host-declared.
    """
    _data_json: str = field(repr=False)
    _max_project_bytes: int = field(repr=False)

    def __init__(self, nodes, *, project_id, design_id, title, label, max_project_bytes=_DEFAULT_LIMIT):
        if isinstance(nodes, (str, bytes)) or not hasattr(nodes, '__iter__'):
            raise ValueError('nodes must be a list of node definitions')
        rows = []
        for node in nodes:
            _keys(node, ('node_id', 'label', 'source_text'), ('controls',), where='project node')
            rows.append(dict(node_id=node['node_id'], label=node['label'], source_text=node['source_text'],
                             controls=_new_controls(node.get('controls'))))
        data = dict(schema=SCHEMA, project_id=project_id, title=title, nodes=rows,
                    designs=[dict(design_id=design_id, label=label, overrides={}, records=[], selected={})])
        data['content_sha256'] = _digest(data)
        self._assign(data, max_project_bytes, _Cache())

    def _assign(self, data, limit, cache, repair=False, copy=True, known=None):
        limit = _integer('max_project_bytes', limit, 1, _MAX_LIMIT)
        text, state = _validated(data, limit, cache, repair=repair, copy=copy, known=known)
        for name, value in (('_data_json', text), ('_max_project_bytes', limit), ('_cache', cache),
                            ('_state', state)):
            object.__setattr__(self, name, value)

    @classmethod
    def from_dict(cls, data, *, max_project_bytes=_DEFAULT_LIMIT):
        result = cls.__new__(cls)
        result._assign(data, max_project_bytes, _Cache())
        return result

    @classmethod
    def _from_owned(cls, data, max_project_bytes):
        """from_dict for data built by the caller and never used again (no defensive copy)."""
        result = cls.__new__(cls)
        result._assign(data, max_project_bytes, _Cache(), copy=False)
        return result

    @classmethod
    def loads(cls, text, *, max_project_bytes=_DEFAULT_LIMIT):
        limit = _integer('max_project_bytes', max_project_bytes, 1, _MAX_LIMIT)
        if not isinstance(text, str):
            raise ValueError('saved project must be JSON text')
        if len(text.encode('utf-8')) > limit:
            raise ValueError('saved project exceeds max_project_bytes')
        data = json.loads(text, object_pairs_hook=_unique_object,
                          parse_constant=_reject_number, parse_float=_float)
        result = cls.__new__(cls)
        result._assign(data, limit, _Cache(), copy=False)  # data was parsed here and is not shared
        return result

    def dumps(self):
        """Canonical compact JSON; the application chooses where to keep it."""
        return self._data_json

    def to_dict(self):
        return json.loads(self._data_json)

    # -- reading ----------------------------------------------------------
    @property
    def node_ids(self):
        return tuple(self._state.nodes)

    @property
    def design_ids(self):
        return tuple(design['design_id'] for design in self._state.data['designs'])

    def _node(self, node_id):
        if not isinstance(node_id, str) or node_id not in self._state.nodes:
            raise ValueError('node_id is not in this project')
        return node_id

    def _index(self, design_id):
        for index, design in enumerate(self._state.data['designs']):
            if design['design_id'] == design_id:
                return index
        raise ValueError('design_id is not in this project')

    def node(self, node_id):
        """A detached copy of the shared node: label, original text and controls."""
        return _json_copy(self._state.nodes[self._node(node_id)])

    def design(self, design_id):
        """A detached copy of the design: overrides, record history and selections."""
        design = _json_copy(self._state.data['designs'][self._index(design_id)])
        for wrapper in design['records']:
            wrapper['record'] = self._state.records[wrapper['record']['run_id']].to_dict()
        return design

    def definition(self, design_id, node_id):
        """The node as the design sees it: its override, or the shared definition."""
        design = self._state.data['designs'][self._index(design_id)]
        node = self._state.nodes[self._node(node_id)]
        chosen = design['overrides'].get(node_id, node)
        return dict(node_id=node_id, label=node['label'], source_text=chosen['source_text'],
                    controls=_json_copy(chosen['controls']), overridden=node_id in design['overrides'])

    def graph(self, design_id):
        """The design's ``ProjectGraph``; designs with the same definitions share one."""
        return self._state.graphs[self._index(design_id)][1]

    def results(self, design_id):
        """The bindings the design may use, from the records of every design.

        Each is made by ``ProjectGraph.bind`` in this design's graph. Records
        that do not bind there are left out; they stay in the history.
        """
        return self._state.results(self._index(design_id))

    def status(self, design_id, *, artifacts):
        """Status of every node of the design for the declared engine ``artifacts``.

        As ``ProjectGraph.status``. A node without a usable result is ``stale``
        rather than ``none`` when the project holds any record of that node.
        """
        index = self._index(design_id)
        status = self._state.graphs[index][1].status(self._state.results(index), artifacts=artifacts)
        have = {wrapper['node_id'] for wrapper in self._state.pool.values()}
        for node, item in status.items():
            if item.state == 'none' and node in have:
                reason = item.reason or ('definition-changed' if item.definition_sha256 else 'upstream-not-current')
                status[node] = replace(item, state='stale', reason=reason)
        return status

    def plan(self, design_id, targets, *, artifacts):
        """Nodes to run for the design, upstream first; results of other designs count."""
        index = self._index(design_id)
        return self._state.graphs[index][1].plan(targets, self._state.results(index), artifacts=artifacts)

    def prepare(self, design_id, node_id, *, artifacts=None):
        """The node's ``SavedExecutionRequest`` in the design, without executing it.

        A node that consumes results needs the declared ``artifacts``: its
        request holds the upstream's current result for that engine.
        """
        index = self._index(design_id)
        graph = self._state.graphs[index][1]
        if not graph.consumes_results(self._node(node_id)):
            return graph.request(node_id)
        return graph.request(node_id, self._state.results(index), artifacts=artifacts)

    def definition_sha256(self, design_id, node_id, *, artifacts=None):
        """The node's definition hash in the design (None while an upstream result is missing)."""
        index = self._index(design_id)
        graph = self._state.graphs[index][1]
        if not graph.consumes_results(self._node(node_id)):
            return graph.definition_sha256(node_id)
        return graph.definition_sha256(node_id, self._state.results(index), artifacts=artifacts)

    def current_record(self, design_id, node_id):
        """The record the design selected for the node, or None; never the latest."""
        design = self._state.data['designs'][self._index(design_id)]
        run_id = design['selected'].get(self._node(node_id))
        return None if run_id is None else self._state.records[run_id]

    def find_record(self, run_id):
        """(design ID, node ID, record) of a stored run, wherever it is kept."""
        if not isinstance(run_id, str) or run_id not in self._state.pool:
            raise ValueError('run_id is not in this project')
        return self._state.home[run_id], self._state.pool[run_id]['node_id'], self._state.records[run_id]

    # -- editing ----------------------------------------------------------
    def _replace(self, data, *, repair=False, added=None):
        """The edited snapshot: stored records are carried over, not parsed and validated again.

        ``data`` is from ``_edit`` (light record entries); ``added`` maps the run
        ID of an attached record to (record, light entry).
        """
        known = _known(self._state)
        known.update(added or {})
        data['content_sha256'] = _measured(_view(data, known))[1]
        result = type(self).__new__(type(self))
        result._assign(data, self._max_project_bytes, self._cache, repair, copy=False, known=known)
        return result

    def _edit(self, design_id=None):
        """A detached copy of the snapshot's data, each record as its light entry."""
        data = _json_copy(self._state.data)
        return data if design_id is None else (data, data['designs'][self._index(design_id)])

    def add_node(self, node_id, label, source_text, *, controls=None):
        data = self._edit()
        data['nodes'].append(dict(node_id=node_id, label=label, source_text=source_text,
                                  controls=_new_controls(controls)))
        return self._replace(data)

    def update_node(self, node_id, source_text, *, controls=None, label=None):
        """Replace a shared definition; selections it invalidates are cleared, history stays."""
        data = self._edit()
        node = next(node for node in data['nodes'] if node['node_id'] == self._node(node_id))
        node.update(source_text=source_text, controls=_new_controls(controls, node['controls']))
        if label is not None:
            node['label'] = label
        return self._replace(data, repair=True)

    def remove_node(self, node_id):
        """Remove a node with its overrides, records and selections; refused while it is referenced."""
        self._node(node_id)
        data = self._edit()
        data['nodes'] = [node for node in data['nodes'] if node['node_id'] != node_id]
        for design in data['designs']:
            design['overrides'].pop(node_id, None)
            design['selected'].pop(node_id, None)
            design['records'] = [wrapper for wrapper in design['records'] if wrapper['node_id'] != node_id]
        return self._replace(data, repair=True)

    def add_design(self, design_id, label, *, overrides=None):
        """Add a design without results; ``overrides`` maps node IDs to text or (text, controls)."""
        data = self._edit()
        design = dict(design_id=design_id, label=label, overrides={}, records=[], selected={})
        for node_id, value in (overrides or {}).items():
            text, controls = value if isinstance(value, (tuple, list)) else (value, None)
            shared = self._state.nodes[self._node(node_id)]
            design['overrides'][node_id] = dict(source_text=text,
                                                controls=_new_controls(controls, shared['controls']))
        data['designs'].append(design)
        return self._replace(data)

    def duplicate_design(self, source_id, design_id, label):
        """Copy a design's overrides into a new design, without history or selections."""
        data, source = self._edit(source_id)
        data['designs'].append(dict(design_id=design_id, label=label, overrides=source['overrides'],
                                    records=[], selected={}))
        return self._replace(data)

    def remove_design(self, design_id):
        """Remove a design and its records; selections that needed them are cleared."""
        data, design = self._edit(design_id)
        data['designs'].remove(design)
        return self._replace(data, repair=True)

    def set_override(self, design_id, node_id, source_text, *, controls=None):
        """Give the design its own definition of a node (controls default to the shared ones)."""
        data, design = self._edit(design_id)
        current = design['overrides'].get(self._node(node_id), self._state.nodes[node_id])
        design['overrides'][node_id] = dict(source_text=source_text,
                                            controls=_new_controls(controls, current['controls']))
        return self._replace(data, repair=True)

    def clear_override(self, design_id, node_id):
        """Return the design's node to the shared definition."""
        data, design = self._edit(design_id)
        if design['overrides'].pop(self._node(node_id), None) is None:
            raise ValueError('the design does not override this node')
        return self._replace(data, repair=True)

    def attach_record(self, design_id, node_id, record, *, artifacts=None, select=False):
        """Append a record of a node's run to the design's history.

        The record is bound to the design's current graph when the project is
        read, not here; one that does not match stays as history. For a node
        that consumes results the upstream runs are recorded now: the record
        is bound with the upstreams current for ``artifacts`` (default: the
        record's own declared artifacts). Selection requires a record that
        binds.
        """
        if not isinstance(record, SavedExecutionRecord) or type(select) is not bool:
            raise ValueError('record must be a SavedExecutionRecord and select must be boolean')
        index = self._index(design_id)
        graph, consumed = self._state.graphs[index][1], []
        if graph.consumes_results(self._node(node_id)):
            items = record.artifacts['items'] if artifacts is None else artifacts
            _artifact_declaration(_json_copy(items))  # a malformed declaration is an error, not history
            try:
                consumed = list(graph.bind(node_id, record, self._state.results(index), artifacts=items).consumed)
            except ValueError:
                consumed = []  # kept as history: not run for the current upstream results
        data, design = self._edit(design_id)
        raw = record.to_dict()
        if raw['run_id'] in self._state.pool:
            raise ValueError('execution run IDs must be unique across the project')
        light = _light(raw)
        del raw
        design['records'].append(dict(node_id=node_id, consumed=consumed, record=light))
        if select:
            design['selected'][node_id] = light['run_id']
        return self._replace(data, added={light['run_id']: (record, light)})

    def select_record(self, design_id, node_id, run_id):
        """Select a record of the node from any design, or clear with None."""
        data, design = self._edit(design_id)
        if run_id is None:
            design['selected'].pop(self._node(node_id), None)
        else:
            design['selected'][self._node(node_id)] = run_id
        return self._replace(data)

    def remove_record(self, design_id, run_id):
        """Remove one history item; selections that used it, also downstream, are cleared."""
        data, design = self._edit(design_id)
        if not any(wrapper['record']['run_id'] == run_id for wrapper in design['records']):
            raise ValueError('run_id is not in this design')
        design['records'] = [wrapper for wrapper in design['records'] if wrapper['record']['run_id'] != run_id]
        return self._replace(data, repair=True)


def upgrade_project(project, *, node_id='main', node_label=None, max_project_bytes=None):
    """Convert a ``sipi.project/1`` snapshot to ``sipi.project/2``; the original is untouched.

    The result has one node. It holds the first design's original text and
    controls; every design whose text or controls differ overrides it. Design
    order, IDs and labels, records (byte for byte) and selections are kept, so
    every field of the version-1 project can be read back and each design's
    request ID is unchanged. Nothing is converted implicitly: version-1 text
    given to ``SavedGraphProject`` is refused. The result keeps the original's
    byte limit unless ``max_project_bytes`` is given (version 2 wraps each
    record, so a project at its limit can need a few more bytes).
    """
    if not isinstance(project, SavedProject):
        raise ValueError('project must be a SavedProject (sipi.project/1)')
    source = project.to_dict()
    first = source['designs'][0]
    shared = dict(source_text=first['source_text'], controls=first['controls'])
    designs = []
    for design in source['designs']:
        own = dict(source_text=design['source_text'], controls=design['controls'])
        selected = design['selected_run_id']
        designs.append(dict(
            design_id=design['design_id'], label=design['label'],
            overrides={} if own == shared else {node_id: own},
            records=[dict(node_id=node_id, consumed=[], record=record) for record in design['records']],
            selected={} if selected is None else {node_id: selected}))
    data = dict(schema=SCHEMA, project_id=source['project_id'], title=source['title'],
                nodes=[dict(node_id=node_id, label=node_id if node_label is None else node_label, **shared)],
                designs=designs)
    data['content_sha256'] = _digest(data)
    limit = project._max_project_bytes if max_project_bytes is None else max_project_bytes
    return SavedGraphProject.from_dict(data, max_project_bytes=limit)
