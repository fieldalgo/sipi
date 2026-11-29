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

from ._validation import _json_copy, _keys
from .execution import _load, saved_schemas
from .execution_record import (SavedExecutionRecord, _artifact_declaration, _canonical, _matches, _RUN)
from .execution_request import SavedExecutionRequest

__all__ = ['ProjectGraph', 'NodeResult', 'NodeStatus', 'references', 'REFERENCE_MODES']

REFERENCE_MODES = ('definition', 'result')
_REF = '$ref'
_MAX_NODES = 256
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


@dataclass(frozen=True, init=False)
class ProjectGraph:
    """Immutable nodes with references, checked for unknown nodes and cycles.

    ``nodes`` maps node IDs to saved documents; ``controls`` optionally maps a
    node ID to its ``SavedExecutionRequest`` controls (``max_input_bytes``,
    ``max_evaluations``, ``diagnostics``). Construction performs no field solve
    and does not normalize documents; ``definition_sha256``, ``resolve`` and
    ``request`` use the existing SIPI document readers.
    """
    _nodes_json: str = field(repr=False)
    _controls_json: str = field(repr=False)
    _order: tuple = field(repr=False)

    def __init__(self, nodes, *, controls=None):
        if not isinstance(nodes, Mapping) or not 1 <= len(nodes) <= _MAX_NODES:
            raise ValueError(f'a project graph needs 1..{_MAX_NODES} nodes')
        documents = {node: _node_document(node, document) for node, document in nodes.items()}
        controls = {} if controls is None else controls
        if not isinstance(controls, Mapping) or any(node not in documents for node in controls):
            raise ValueError('controls must map existing node IDs')
        merged = {node: _controls(node, controls.get(node)) for node in documents}
        object.__setattr__(self, '_nodes_json', _canonical(documents))
        object.__setattr__(self, '_controls_json', _canonical(merged))
        object.__setattr__(self, '_order', self._topological(documents))

    @staticmethod
    def _topological(documents):
        upstream = {}
        for node, document in documents.items():
            ups = set()
            for pointer, target, _ in references(document):
                if target not in documents:
                    raise ValueError(f'node {node}: {pointer} references unknown node {target!r}')
                ups.add(target)
            upstream[node] = ups
        order, state = [], {}

        def visit(node, trail):
            if state.get(node) == 'done':
                return
            if state.get(node) == 'open':
                cycle = trail[trail.index(node):] + (node,)
                raise ValueError('reference cycle: ' + ' -> '.join(cycle))
            state[node] = 'open'
            for target in sorted(upstream[node]):
                visit(target, trail + (node,))
            state[node] = 'done'
            order.append(node)
        for node in sorted(documents):
            visit(node, ())
        return tuple(order)

    # -- inspection -------------------------------------------------------
    @property
    def nodes(self):
        """Node IDs in dependency order (upstream first, ties by ID)."""
        return self._order

    def document(self, node):
        """The node's document as given, references included."""
        return json.loads(self._nodes_json)[self._known(node)]

    def controls(self, node):
        return json.loads(self._controls_json)[self._known(node)]

    def references(self, node):
        return references(self.document(node))

    def downstream(self, node):
        """Every node that depends on ``node`` through any reference, in order."""
        self._known(node)
        reached = {node}
        for other in self._order:
            if any(target in reached for _, target, _ in self.references(other)):
                reached.add(other)
        return tuple(n for n in self._order if n in reached and n != node)

    def _known(self, node):
        if node not in json.loads(self._nodes_json):
            raise ValueError(f'unknown node {node!r}')
        return node

    # -- resolution and identity ------------------------------------------
    def resolve(self, node):
        """The self-contained document of ``node`` with definitions inlined.

        Each upstream document is inlined in its canonical form (that of the
        existing reader). A ``result`` reference anywhere in the closure is
        refused: inlining a stored result is not part of this stage.
        """
        return json.loads(self._resolved_text(node, {}))

    def _resolved_text(self, node, memo):
        if node in memo:
            return memo[node]

        def inline(ref, path):
            if ref['mode'] == 'result':
                raise ValueError(f'node {node}: {_pointer(path)} is a result reference; inlining stored '
                                 'results is not available in this stage')
            return json.loads(self._resolved_text(ref['node'], memo))
        document = _walk(self.document(node), inline)
        text = _load(json.dumps(document, ensure_ascii=False, allow_nan=False),
                     self.controls(node)['max_input_bytes']).dumps()
        memo[node] = text
        return text

    def request(self, node):
        """The existing ``SavedExecutionRequest`` of the resolved document."""
        controls = self.controls(node)
        return SavedExecutionRequest(self._resolved_text(node, {}), **dict(
            controls, diagnostics=tuple(controls['diagnostics'])))

    def definition_sha256(self, node):
        """Merkle identity of a node's definition.

        It covers the node's canonical input and, for every reference, its
        pointer, target, mode and the target's own definition hash. A
        meaningful upstream change therefore changes every downstream hash;
        key order and number formatting that the readers normalize do not.
        A node whose closure holds a result reference cannot yet be read by
        the existing readers, so its own fields are hashed lexically (strict
        JSON, sorted keys) with each reference replaced by its marker; that
        provisional form changes when stored results can be inlined.
        """
        return self._hashes()[self._known(node)]

    def _holds_result(self, node):
        """Whether the definition closure of ``node`` contains a result reference."""
        return any(mode == 'result' or self._holds_result(target) for _, target, mode in self.references(node))

    def _hashes(self):
        hashes, memo = {}, {}
        for node in self._order:
            rows = [dict(pointer=p, node=t, mode=m, definition_sha256=hashes[t])
                    for p, t, m in self.references(node)]
            if self._holds_result(node):
                marked = _walk(self.document(node), lambda ref, path: {_REF: dict(ref)})
                body = dict(basis='lexical-with-result-references', input=marked)
            else:
                body = dict(basis='canonical-input', input=json.loads(self._resolved_text(node, memo)))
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
        current = _artifact_declaration(_json_copy(artifacts))['items']
        hashes = self._hashes()
        by_node = {}
        for result in results:
            if not isinstance(result, NodeResult):
                raise ValueError('results must be NodeResult bindings')
            self._known(result.node)
            by_node.setdefault(result.node, []).append(result)
        out = {}
        for node in self._order:
            h = hashes[node]
            same = [r for r in by_node.get(node, ()) if r.definition_sha256 == h]
            engine = [r for r in same if _canonical(r.record.artifacts['items']) == _canonical(current)]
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
        upstream node is not executed for it (its cost is part of that run).
        """
        if isinstance(targets, str) or not targets:
            raise ValueError('targets must be a nonempty list of node IDs')
        status = self.status(results, artifacts=artifacts)
        need = set()

        def require(node):
            if node in need or status[node].state == 'current':
                return
            need.add(node)
            for _, target, mode in self.references(node):
                if mode == 'result':
                    require(target)
        for target in targets:
            require(self._known(target))
        return tuple(node for node in self._order if node in need)
