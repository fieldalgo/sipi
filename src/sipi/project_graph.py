# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental project graph core: node references, identity, status and plans.

Stage 0 of connecting saved documents inside a project. A node holds one saved
document in which a nested document may be replaced by a reference to another
node, ``{"$ref": {"node": "<id>", "mode": "definition" | "result"}}``.

``definition`` references are resolved by inlining the upstream node's
canonical document exactly where the reference stands, so the result is the
self-contained nested document that SIPI already accepts. The surrounding
slot is written by the downstream author: a network input stays
``{"kind": "transmission-line", "document": {"$ref": ...}}`` and a direct field
stays ``"cross_section": {"$ref": ...}``. Nothing is wrapped implicitly, so a
mismatched slot is refused by the existing document reader.

``result`` references are validated, hashed and planned (their upstream node
must have a current result first) but are not resolved in this stage; the
network form that carries a stored result is a later stage.

Everything here is a pure function of its inputs: no file I/O, no processes,
no field solves and no change to any saved schema. Resolved documents run
through the existing ``SavedExecutionRequest``, so receipts and request IDs
are those of the hand-written nested document. This module is not exported
from the package top level and its interface may change.
"""
from collections.abc import Mapping
from dataclasses import dataclass, field
import hashlib
import json

from ._validation import _integer, _json_copy, _keys
from .execution import _load, saved_schemas
from .execution_record import (SavedExecutionRecord, _artifact_declaration, _canonical, _matches, _RUN)
from .execution_request import SavedExecutionRequest

__all__ = ['ProjectGraph', 'NodeResult', 'NodeStatus', 'references', 'REFERENCE_MODES']

REFERENCE_MODES = ('definition', 'result')
_REF = '$ref'
_MAX_NODES = 256
_MAX_DEPTH = 32  # longest reference path; real SIPI nesting is at most a few levels
_DEFAULT_GRAPH_BYTES = 16 * 1024 * 1024  # as sipi.project/1
_MAX_GRAPH_BYTES = 64 * 1024 * 1024
_CONTROLS = ('max_input_bytes', 'max_evaluations', 'diagnostics')


def _sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _pointer(parts):
    """RFC 6901 JSON pointer of a location."""
    return ''.join('/' + str(p).replace('~', '~0').replace('/', '~1') for p in parts)


def _walk(value, replace, path=()):
    """Copy ``value`` with each reference object replaced by ``replace(ref, path)``."""
    if isinstance(value, dict):
        if _REF in value:
            if set(value) != {_REF}:
                raise ValueError(f'{_pointer(path) or "/"}: "$ref" must be the only key of its object')
            ref = value[_REF]
            if not isinstance(ref, dict):
                raise ValueError(f'{_pointer(path) or "/"}: "$ref" must be an object with node and mode')
            _keys(ref, ('node', 'mode'), where='reference')
            if not _matches(_RUN, ref['node']):
                raise ValueError(f'{_pointer(path) or "/"}: reference node must be a valid node ID')
            if ref['mode'] not in REFERENCE_MODES:
                raise ValueError(f'{_pointer(path) or "/"}: reference mode must be "definition" or "result"')
            return replace(dict(ref), path)
        return {key: _walk(item, replace, path + (key,)) for key, item in value.items()}
    if isinstance(value, list):
        return [_walk(item, replace, path + (i,)) for i, item in enumerate(value)]
    return value


def references(document):
    """Return the references of one node document as (pointer, node, mode) rows.

    The document itself is never a reference: a node holds a saved document
    whose top-level ``schema`` names an existing saved schema.
    """
    rows = []
    _walk(document, lambda ref, path: rows.append((_pointer(path), ref['node'], ref['mode'])))
    return tuple(rows)


def _node_document(node_id, document):
    if not _matches(_RUN, node_id):
        raise ValueError('node IDs must match [A-Za-z0-9._:-]{1,128}')
    document = _json_copy(document)
    if not isinstance(document, dict) or _REF in document:
        raise ValueError(f'node {node_id}: a node must hold a saved document, not a reference')
    if document.get('schema') not in saved_schemas():
        raise ValueError(f'node {node_id}: unsupported saved schema {document.get("schema")!r}')
    references(document)  # syntax
    return document


_DEFAULT_CONTROLS = dict(max_input_bytes=SavedExecutionRequest.max_input_bytes,
                         max_evaluations=SavedExecutionRequest.max_evaluations, diagnostics=[])


def _controls(node_id, value):
    """The node's request controls, defaults of ``SavedExecutionRequest`` filled in."""
    value = {} if value is None else _json_copy(value)
    _keys(value, (), _CONTROLS, where=f'node {node_id} controls')
    out = dict(_DEFAULT_CONTROLS, **value)
    if not isinstance(out['diagnostics'], list):
        raise ValueError(f'node {node_id}: diagnostics must be a list')
    return out


@dataclass(frozen=True)
class NodeStatus:
    """``current``, ``stale`` or ``none``; ``reason`` says why a node is stale.

    ``definition-changed``: no bound result has the node's current definition.
    ``engine-changed``: a result has it, but its declared artifacts differ from
    the ones given to ``status``. Results are never removed by a status check.
    """
    state: str
    reason: str | None = None
    definition_sha256: str = ''
    run_id: str | None = None


@dataclass(frozen=True, init=False)
class NodeResult:
    """A saved execution record bound to the node definition it was run for.

    Binding checks that the record's request is the node's resolved request at
    that definition; the binding then keeps that definition hash, so the record
    is current again if the graph later returns to the same definition.
    """
    node: str
    definition_sha256: str
    record: SavedExecutionRecord = field(repr=False)

    def __init__(self, node, definition_sha256, record):
        if not isinstance(record, SavedExecutionRecord):
            raise ValueError('record must be a SavedExecutionRecord')
        if not _matches(_RUN, node) or not isinstance(definition_sha256, str) or len(definition_sha256) != 64:
            raise ValueError('node and definition_sha256 must be valid')
        object.__setattr__(self, 'node', node)
        object.__setattr__(self, 'definition_sha256', definition_sha256)
        object.__setattr__(self, 'record', record)


class ProjectGraph:
    """Immutable nodes with references, checked for unknown nodes and cycles.

    ``nodes`` maps node IDs to saved documents; ``controls`` optionally maps a
    node ID to its ``SavedExecutionRequest`` controls (``max_input_bytes``,
    ``max_evaluations``, ``diagnostics``). Construction performs no field solve
    and does not normalize documents; ``definition_sha256``, ``resolve`` and
    ``request`` use the existing SIPI document readers.

    Limits, checked at construction: 1..256 nodes, a canonical node set of at
    most ``max_graph_bytes`` (default 16 MiB, at most 64 MiB, as saved
    projects), each node document within its own ``max_input_bytes`` and
    reference paths at most 32 nodes deep. A resolved document is also held to
    its node's ``max_input_bytes`` by the existing reader.

    The graph is immutable, so resolved documents and hashes are computed once
    per graph and shared by every later call.
    """
    __slots__ = ('_documents', '_controls', '_references', '_order', '_holds', '_resolved', '_hash_cache')

    def __init__(self, nodes, *, controls=None, max_graph_bytes=_DEFAULT_GRAPH_BYTES):
        limit = _integer('max_graph_bytes', max_graph_bytes, 1, _MAX_GRAPH_BYTES)
        if not isinstance(nodes, Mapping) or not 1 <= len(nodes) <= _MAX_NODES:
            raise ValueError(f'a project graph needs 1..{_MAX_NODES} nodes')
        # Canonical key order: reference rows, and so hashes, never follow input key order.
        documents = json.loads(_canonical({node: _node_document(node, document) for node, document in nodes.items()}))
        size = len(_canonical(documents).encode('utf-8'))
        if size > limit:
            raise ValueError(f'project graph nodes take {size} canonical bytes, more than max_graph_bytes {limit}')
        controls = {} if controls is None else controls
        if not isinstance(controls, Mapping) or any(node not in documents for node in controls):
            raise ValueError('controls must map existing node IDs')
        merged = {node: _controls(node, controls.get(node)) for node in documents}
        for node, document in documents.items():
            own = len(_canonical(document).encode('utf-8'))
            if own > merged[node]['max_input_bytes']:
                raise ValueError(f'node {node}: document of {own} canonical bytes exceeds its max_input_bytes')
        refs = {node: references(document) for node, document in documents.items()}
        order = self._topological(refs)
        depth, holds = {}, {}
        for node in order:
            depth[node] = 1 + max((depth[t] for _, t, _ in refs[node]), default=0)
            if depth[node] > _MAX_DEPTH:
                raise ValueError(f'node {node}: reference path of {depth[node]} nodes exceeds {_MAX_DEPTH}')
            holds[node] = any(mode == 'result' or holds[t] for _, t, mode in refs[node])
        for name, value in (('_documents', documents), ('_controls', merged), ('_references', refs),
                            ('_order', order), ('_holds', holds), ('_resolved', {}), ('_hash_cache', {})):
            object.__setattr__(self, name, value)

    def __setattr__(self, name, value):
        raise AttributeError('ProjectGraph is immutable')

    @staticmethod
    def _topological(refs):
        upstream = {}
        for node, rows in refs.items():
            for pointer, target, _ in rows:
                if target not in refs:
                    raise ValueError(f'node {node}: {pointer} references unknown node {target!r}')
            upstream[node] = sorted({target for _, target, _ in rows})
        order, state = [], {}
        for root in sorted(refs):  # iterative depth-first search, ties by ID
            if state.get(root) == 'done':
                continue
            stack = [(root, iter(upstream[root]))]
            state[root] = 'open'
            while stack:
                node, pending = stack[-1]
                target = next(pending, None)
                if target is None:
                    stack.pop()
                    state[node] = 'done'
                    order.append(node)
                elif state.get(target) == 'open':
                    trail = [n for n, _ in stack]
                    cycle = trail[trail.index(target):] + [target]
                    raise ValueError('reference cycle: ' + ' -> '.join(cycle))
                elif state.get(target) != 'done':
                    state[target] = 'open'
                    stack.append((target, iter(upstream[target])))
        return tuple(order)

    # -- inspection -------------------------------------------------------
    @property
    def nodes(self):
        """Node IDs in dependency order (upstream first, ties by ID)."""
        return self._order

    def document(self, node):
        """A copy of the node's document as given, references included."""
        return _json_copy(self._documents[self._known(node)])

    def controls(self, node):
        return _json_copy(self._controls[self._known(node)])

    def references(self, node):
        return self._references[self._known(node)]

    def downstream(self, node):
        """Every node that depends on ``node`` through any reference, in order."""
        reached = {self._known(node)}
        for other in self._order:
            if any(target in reached for _, target, _ in self._references[other]):
                reached.add(other)
        return tuple(n for n in self._order if n in reached and n != node)

    def _known(self, node):
        if not isinstance(node, str) or node not in self._documents:
            raise ValueError(f'unknown node {node!r}')
        return node

    # -- resolution and identity ------------------------------------------
    def resolve(self, node):
        """The self-contained document of ``node`` with definitions inlined.

        Each upstream document is inlined in its canonical form (that of the
        existing reader). A ``result`` reference anywhere in the closure is
        refused: inlining a stored result is not part of this stage.
        """
        return json.loads(self._resolved_text(self._known(node)))

    def _resolved_text(self, node):
        if node in self._resolved:
            return self._resolved[node]
        if self._holds[node]:
            pointer = next(p for p, t, m in self._references[node] if m == 'result' or self._holds[t])
            raise ValueError(f'node {node}: {pointer} leads to a result reference; inlining stored '
                             'results is not available in this stage')
        for _, target, _ in self._references[node]:
            self._resolved_text(target)  # upstream first; depth is at most the reference limit
        document = _walk(self._documents[node], lambda ref, path: json.loads(self._resolved[ref['node']]))
        text = _load(json.dumps(document, ensure_ascii=False, allow_nan=False),
                     self._controls[node]['max_input_bytes']).dumps()
        self._resolved[node] = text
        return text

    def request(self, node):
        """The existing ``SavedExecutionRequest`` of the resolved document."""
        controls = self._controls[self._known(node)]
        return SavedExecutionRequest(self._resolved_text(node), **dict(
            controls, diagnostics=tuple(controls['diagnostics'])))

    def definition_sha256(self, node):
        """Merkle identity of a node's definition.

        It covers the node's canonical input and, for every reference, its
        pointer, target, mode and the target's own definition hash. A
        meaningful upstream change therefore changes every downstream hash;
        key order and number formatting that the readers normalize do not.

        A node whose closure holds a result reference cannot yet be read by
        the existing readers, so its hash is provisional: its own fields are
        hashed as written (strict JSON, sorted keys) with each reference
        replaced by its marker. That hash changes when stored results can be
        inlined, and it can never be bound to a record, because ``request``
        and ``bind`` refuse such nodes.
        """
        return self._hashes()[self._known(node)]

    def _hashes(self):
        hashes = self._hash_cache
        if len(hashes) == len(self._order):
            return hashes
        for node in self._order:
            if node in hashes:
                continue
            rows = [dict(pointer=p, node=t, mode=m, definition_sha256=hashes[t])
                    for p, t, m in self._references[node]]
            if self._holds[node]:
                marked = _walk(self._documents[node], lambda ref, path: {_REF: dict(ref)})
                body = dict(basis='lexical-with-result-references', input=marked)
            else:
                body = dict(basis='canonical-input', input=json.loads(self._resolved_text(node)))
            hashes[node] = _sha256(_canonical(dict(body, references=rows)))
        return hashes

    # -- results, status and plans ----------------------------------------
    def bind(self, node, record):
        """Bind a record run for the node's current resolved request."""
        if not isinstance(record, SavedExecutionRecord):
            raise ValueError('record must be a SavedExecutionRecord')
        expected = self.request(node).to_dict()
        if _canonical(record.receipt['request']) != _canonical(expected):
            raise ValueError(f'node {node}: the record was not run for this node\'s current request')
        return NodeResult(node, self.definition_sha256(node), record)

    def status(self, results=(), *, artifacts):
        """Status of every node from bound results and the current engine artifacts.

        ``artifacts`` is the host's declaration of the engine now in use, in
        the item form of execution records. A node is current when a bound
        result has its definition hash and the same declared artifacts.
        """
        current = _canonical(_artifact_declaration(_json_copy(artifacts))['items'])
        hashes = self._hashes()
        by_node = {}
        for result in results:
            if not isinstance(result, NodeResult):
                raise ValueError('results must be NodeResult bindings')
            by_node.setdefault(self._known(result.node), []).append(result)
        out = {}
        for node in self._order:
            h = hashes[node]
            same = [r for r in by_node.get(node, ()) if r.definition_sha256 == h]
            engine = [r for r in same if _canonical(r.record.artifacts['items']) == current]
            if engine:
                out[node] = NodeStatus('current', None, h, engine[-1].record.run_id)
            elif same:
                out[node] = NodeStatus('stale', 'engine-changed', h, None)
            elif node in by_node:
                out[node] = NodeStatus('stale', 'definition-changed', h, None)
            else:
                out[node] = NodeStatus('none', None, h, None)
        return out

    def plan(self, targets, results=(), *, artifacts):
        """Nodes to execute, upstream first, so every target has a current result.

        A target that is current needs nothing. A ``result`` reference needs a
        current upstream result before the downstream node runs. A
        ``definition`` reference is resolved inside the downstream run, so the
        upstream node is not executed for it (its cost is part of that run),
        but every result reference in the inlined definitions is required.
        """
        if isinstance(targets, str) or not targets:
            raise ValueError('targets must be a nonempty list of node IDs')
        targets = [self._known(target) for target in targets]
        status = self.status(results, artifacts=artifacts)
        need, pending = set(), list(targets)
        while pending:
            node = pending.pop()
            if node in need or status[node].state == 'current':
                continue
            need.add(node)
            # Definitions are inlined into this run, so their result references
            # are this run's too: every one of them needs a current upstream.
            inlined, stack = set(), [node]
            while stack:
                for _, target, mode in self._references[stack.pop()]:
                    if mode == 'result':
                        pending.append(target)
                    elif target not in inlined:
                        inlined.add(target)
                        stack.append(target)
        return tuple(node for node in self._order if node in need)
