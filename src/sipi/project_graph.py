# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental project graph core: node references, identity, status and plans.

Stages 0 and 1 of connecting saved documents inside a project. A node holds one saved
document in which a nested document may be replaced by a reference to another
node, ``{"$ref": {"node": "<id>", "mode": "definition" | "result"}}``.

``definition`` references are resolved by inlining the upstream node's
canonical document exactly where the reference stands, so the result is the
self-contained nested document that SIPI already accepts. The surrounding
slot is written by the downstream author: a network input stays
``{"kind": "transmission-line", "document": {"$ref": ...}}`` and a direct field
stays ``"cross_section": {"$ref": ...}``. Nothing is wrapped implicitly, so a
mismatched slot is refused by the existing document reader.

``result`` references stand where a network object goes (a key ``network``)
and are resolved with the upstream node's current result: its network,
exported as Touchstone 2.0 text exactly as ``LineNetwork.touchstone`` writes
it, inside a ``network-result`` input that also records the upstream node,
definition hash and request ID. Only the container versions that admit that
kind (circuit/4, network-assembly/5, network-transforms/5, network-band/4
and their successors circuit/5-8, network-assembly/6-9, network-transforms/6-9,
network-band/5-8) read it; a frequency grid or port set that the downstream reader does not
accept is refused with the reason, never interpolated or reordered.

Everything here is a pure function of its inputs: no file I/O, no processes,
no field solves and no change to any saved schema. Resolved documents run
through the existing ``SavedExecutionRequest``, so receipts and request IDs
are those of the hand-written nested document. This module is not exported
from the package top level and its interface may change.
"""
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass, field
import hashlib
import json

import numpy as np

from ._validation import _float, _integer, _json_copy, _keys, _reject_number, _unique_object
from .execution import _load, saved_schemas
from .execution_record import (SavedExecutionRecord, _artifact_declaration, _canonical, _matches, _RUN)
from .execution_request import SavedExecutionRequest
from .network import LineNetwork

__all__ = ['ProjectGraph', 'NodeResult', 'NodeStatus', 'references', 'REFERENCE_MODES']

REFERENCE_MODES = ('definition', 'result')
_REF = '$ref'
_MAX_NODES = 256
_MAX_DEPTH = 32  # longest reference path; real SIPI nesting is at most a few levels
_DEFAULT_GRAPH_BYTES = 16 * 1024 * 1024  # as sipi.project/1
_MAX_GRAPH_BYTES = 64 * 1024 * 1024
_CONTEXTS = 8  # recent (results, engine) combinations whose statuses are kept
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
    the ones given to ``status``. ``upstream-result-changed``: a result has the
    definition and engine, but it consumed a different upstream result than
    the upstream's current one (different exported bytes).
    ``upstream-not-current``: an upstream whose result this node consumes has
    no current result, so the node's definition hash is not known
    (``definition_sha256`` is None). ``upstream-result-refused``: the reader
    refused the document with the upstream's current result (for example a
    different frequency grid); ``resolve``, ``request`` and ``plan`` give the
    reason. ``run-not-complete``: every record with the current definition,
    engine and upstream results is of a failed or incomplete execution, so
    the node is run again; the records stay. Results are never removed by a
    check.
    """
    state: str
    reason: str | None = None
    definition_sha256: str | None = None
    run_id: str | None = None


_BIND = object()  # only ProjectGraph.bind makes bindings


@dataclass(frozen=True, init=False)
class NodeResult:
    """A saved execution record bound to the node definition it was run for.

    Made only by ``ProjectGraph.bind``, which checks that the record's request
    is the node's resolved request at that definition; the binding keeps that
    definition hash, so the record is current again if the graph returns to
    the same definition (and, with result references, the same upstream
    results).

    ``consumed`` records, for each upstream result the run consumed, the
    upstream node, its request ID, run ID and declared artifacts. It is kept
    beside the request, not in it: a re-run of the upstream with the same
    exported bytes leaves the consumer's request, and so its status, unchanged.
    """
    node: str
    definition_sha256: str
    record: SavedExecutionRecord = field(repr=False)
    consumed: tuple = ()

    def __init__(self, *args, **kwargs):
        raise TypeError('NodeResult bindings are made by ProjectGraph.bind')

    @classmethod
    def _bound(cls, node, definition_sha256, record, consumed, data=None):
        out = object.__new__(cls)
        data = record.to_dict() if data is None else data  # read once; only small fields are kept
        execution = data['receipt']['execution']
        for name, value in (('node', node), ('definition_sha256', definition_sha256), ('record', record),
                            ('consumed', tuple(json.loads(_canonical(row)) for row in consumed)),
                            ('_request_id', data['receipt']['request']['request_id']),
                            ('_run_id', data['run_id']), ('_artifacts', _canonical(data['artifacts']['items'])),
                            ('_status', execution.get('status')),
                            ('_network_sha256', _sha256(_canonical(_network_of(execution))))):
            object.__setattr__(out, name, value)
        return out

    @property
    def request_id(self):
        return self._request_id

    @property
    def _execution(self):
        """The stored execution, read from the record when a result is passed on (not kept)."""
        return self.record.to_dict()['receipt']['execution']


def _network_of(execution):
    result = execution.get('result')
    return result.get('network') if isinstance(result, dict) else None


class _Unavailable(Exception):
    """An upstream whose result is consumed has no current result."""


def _at(value, parts):
    for part in parts:
        value = value[part]
    return value


def _result_network(node, status, bound):
    """The network-result input carrying the upstream's current result."""
    execution = bound._execution
    result = execution.get('result') if execution.get('status') == 'complete' else None
    network = result.get('network') if isinstance(result, dict) else None
    if not isinstance(network, dict):
        raise ValueError(f'node {node}: its current result has no network to pass on')
    s = network['s']
    s = np.asarray(s['real']) + 1j * np.asarray(s['imag']) if isinstance(s, dict) else s
    net = LineNetwork(network['frequency_hz'], s, network['reference_ohms'], tuple(network['port_names']),
                      network['basis'])
    if net.basis != 'single-ended':
        raise ValueError(f'node {node}: only single-ended results can be passed on as Touchstone')
    return dict(kind='network-result',
                touchstone=dict(text=net.touchstone(), ports=len(net.port_names), port_names=list(net.port_names)),
                provenance=dict(node=node, definition_sha256=status.definition_sha256, request_id=bound.request_id))


class _Context:
    """Bound results and the declared engine for one call; statuses in order."""
    def __init__(self, graph, results, artifacts):
        self.graph = graph
        self.artifacts = None if artifacts is None else _canonical(
            _artifact_declaration(_json_copy(artifacts))['items'])
        self.by_node = {}
        for result in results:
            if not isinstance(result, NodeResult):
                raise ValueError('results must be NodeResult bindings')
            self.by_node.setdefault(graph._known(result.node), []).append(result)
        self.status, self.selected, self.texts, self.hashes, self.used, self.errors = {}, {}, {}, {}, {}, {}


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

    Work that depends on the graph alone (nodes without result references) is
    computed once per graph. A node that consumes results (directly or through
    an inlined definition) is resolved per call from the ``results`` and
    ``artifacts`` given: the upstream's current result is the one passed on.

    ``source_texts`` optionally maps node IDs to the original JSON text of
    their documents. The size of such a node is the size of that text, and a
    node without references is read and requested from it, so an input that
    was admitted as written stays admitted when its canonical form is larger
    (as ``SavedExecutionRequest`` treats its source text). ``shared`` is an
    optional mutable mapping that several graphs may share (for example the
    design variants of one project): it keeps normalized documents, requests
    and exported results, which depend only on their inputs. Neither changes
    a resolved document, a hash or a request ID.
    """
    __slots__ = ('_documents', '_controls', '_references', '_order', '_holds', '_resolved', '_hash_cache',
                 '_closure', '_exports', '_held', '_contexts', '_sources', '_shared', '_above')

    def __init__(self, nodes, *, controls=None, max_graph_bytes=_DEFAULT_GRAPH_BYTES, source_texts=None,
                 shared=None):
        limit = _integer('max_graph_bytes', max_graph_bytes, 1, _MAX_GRAPH_BYTES)
        if not isinstance(nodes, Mapping) or not 1 <= len(nodes) <= _MAX_NODES:
            raise ValueError(f'a project graph needs 1..{_MAX_NODES} nodes')
        # Canonical key order: reference rows, and so hashes, never follow input key order.
        documents = json.loads(_canonical({node: _node_document(node, document) for node, document in nodes.items()}))
        sources = {} if source_texts is None else source_texts
        if not isinstance(sources, Mapping) or any(node not in documents for node in sources):
            raise ValueError('source_texts must map existing node IDs')
        sources = dict(sources)
        for node, text in sources.items():
            if not isinstance(text, str):
                raise ValueError(f'node {node}: source text must be JSON text')
            parsed = json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_number,
                                parse_float=_float)
            if _canonical(parsed) != _canonical(documents[node]):
                raise ValueError(f'node {node}: source text is not the text of its document')
        if shared is not None and not isinstance(shared, MutableMapping):
            raise ValueError('shared must be a mutable mapping')
        size = len(_canonical(documents).encode('utf-8')) + sum(
            len(text.encode('utf-8')) - len(_canonical(documents[node]).encode('utf-8'))
            for node, text in sources.items())
        if size > limit:
            raise ValueError(f'project graph nodes take {size} canonical bytes, more than max_graph_bytes {limit}')
        controls = {} if controls is None else controls
        if not isinstance(controls, Mapping) or any(node not in documents for node in controls):
            raise ValueError('controls must map existing node IDs')
        merged = {node: _controls(node, controls.get(node)) for node in documents}
        for node, document in documents.items():
            if node in sources:
                own = len(sources[node].encode('utf-8'))
                if own > merged[node]['max_input_bytes']:
                    raise ValueError(f'node {node}: source text of {own} bytes exceeds its max_input_bytes')
                continue
            own = len(_canonical(document).encode('utf-8'))
            if own > merged[node]['max_input_bytes']:
                raise ValueError(f'node {node}: document of {own} canonical bytes exceeds its max_input_bytes')
        refs = {node: references(document) for node, document in documents.items()}
        for node, rows in refs.items():
            for pointer, _, mode in rows:
                if mode == 'result' and not pointer.endswith('/network'):
                    raise ValueError(f'node {node}: {pointer}: a result reference stands for a network and '
                                     'must be the value of a "network" key')
        order = self._topological(refs)
        depth, holds = {}, {}
        for node in order:
            depth[node] = 1 + max((depth[t] for _, t, _ in refs[node]), default=0)
            if depth[node] > _MAX_DEPTH:
                raise ValueError(f'node {node}: reference path of {depth[node]} nodes exceeds {_MAX_DEPTH}')
            holds[node] = any(mode == 'result' or holds[t] for _, t, mode in refs[node])
        closure = {}  # the result upstreams each node consumes, through inlined definitions too
        for node in order:
            closure[node] = tuple(sorted({t for _, t, mode in refs[node] if mode == 'result'}.union(
                *(closure[t] for _, t, mode in refs[node] if mode == 'definition'))))
        for name, value in (('_documents', documents), ('_controls', merged), ('_references', refs),
                            ('_order', order), ('_holds', holds), ('_resolved', {}), ('_hash_cache', {}),
                            ('_closure', closure), ('_exports', {}), ('_held', {}), ('_contexts', []),
                            ('_sources', {node: text for node, text in sources.items() if not refs[node]}),
                            ('_shared', shared), ('_above', {})):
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

    def consumes_results(self, node):
        """Whether the node, or a definition it inlines, holds a result reference."""
        return self._holds[self._known(node)]

    def consumed_nodes(self, node):
        """The nodes whose results one run of ``node`` consumes, through inlined definitions too."""
        return self._closure[self._known(node)]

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

    def _upstream(self, node):
        """The node and every node it references, directly or not."""
        if node not in self._above:
            reached, stack = {node}, [node]
            while stack:
                for _, target, _ in self._references[stack.pop()]:
                    if target not in reached:
                        reached.add(target)
                        stack.append(target)
            self._above[node] = frozenset(reached)
        return self._above[node]

    def _context(self, node, results, artifacts, *, own=False):
        if node is not None and self._holds[node] and artifacts is None:
            raise ValueError(f'node {node} consumes results: pass the bound results and the current artifacts')
        results = tuple(results)
        context = _Context(self, results, artifacts)
        if context.artifacts is None:
            return context
        # The same bound results (by identity) and engine give the same statuses.
        for kept_results, kept_artifacts, kept in self._contexts:
            if (kept_artifacts == context.artifacts and len(kept_results) == len(results)
                    and all(a is b for a, b in zip(kept_results, results))):
                return kept
        if own:  # one node's question: only the node and its upstreams are examined, and nothing is kept
            self._statuses(context, self._upstream(node))
            return context
        self._statuses(context)
        self._contexts.append((results, context.artifacts, context))
        del self._contexts[:-_CONTEXTS]
        return context

    def _export(self, target, context):
        """The cache key and network-result input of an upstream's current result."""
        bound, status = context.selected[target], context.status[target]
        key = (target, status.definition_sha256, bound.request_id, bound._run_id, bound._network_sha256)
        if key not in self._exports:
            shared = None if self._shared is None else self._shared.get(('export',) + key)
            if shared is None:
                shared = json.dumps(_result_network(target, status, bound), ensure_ascii=False)
                if self._shared is not None:
                    self._shared[('export',) + key] = shared
            self._exports[key] = shared
        return key, self._exports[key]

    def _normalize(self, text, limit):
        """The reader's normalized text of ``text``; kept in ``shared`` when given."""
        if self._shared is None:
            return _load(text, limit).dumps()
        key = ('normalized', _sha256(text), limit)  # the digest, not the text: keys count against the budget
        out = self._shared.get(key)
        if out is None:
            out = self._shared[key] = _load(text, limit).dumps()
        return out

    # -- resolution and identity ------------------------------------------
    def resolve(self, node, results=(), *, artifacts=None):
        """The self-contained document of ``node``.

        ``definition`` references are inlined with the upstream's canonical
        document. ``result`` references become a ``network-result`` input with
        the upstream's current result among ``results`` for the declared
        ``artifacts``; an upstream without one is refused.
        """
        context = self._context(self._known(node), results, artifacts)
        return json.loads(self._public_text(node, context))

    def _public_text(self, node, context):
        """``_text`` for public calls: a missing upstream result is a ``ValueError``."""
        try:
            return self._text(node, context)[0]
        except _Unavailable as missing:
            raise ValueError(f'node {node}: upstream {missing} has no current result for the declared '
                             f'artifacts; run it first') from None

    def _text(self, node, context):
        """Normalized text and the JSON paths of its network-result inputs."""
        if not self._holds[node]:
            if node not in self._resolved:
                for _, target, _ in self._references[node]:
                    self._text(target, context)
                if node in self._sources:
                    text = self._sources[node]
                else:
                    document = _walk(self._documents[node], lambda ref, path: json.loads(self._resolved[ref['node']]))
                    text = json.dumps(document, ensure_ascii=False, allow_nan=False)
                self._resolved[node] = self._normalize(text, self._controls[node]['max_input_bytes'])
            return self._resolved[node], ()
        if node in context.texts:
            return context.texts[node]
        exports = {}
        for target in self._closure[node]:
            status = context.status.get(target)
            if status is None or status.state != 'current':
                raise _Unavailable(target)
            exports[target] = self._export(target, context)
        key = (node,) + tuple(exports[t][0] for t in self._closure[node])
        held = self._held.get(key)
        if held is not None:  # the same consumed results were read before
            if isinstance(held, Exception):
                raise held
            context.texts[node], context.used[node] = held[:2], held[2]
            return context.texts[node]
        paths, used = [], []

        def inline(ref, path):
            target = ref['node']
            if ref['mode'] == 'definition':
                text, inner = self._text(target, context)
                paths.extend(tuple(path) + tuple(p) for p in inner)
                used.extend(context.used.get(target, ()))
                return json.loads(text)
            status = context.status.get(target)
            if status is None or status.state != 'current':
                raise _Unavailable(target)
            paths.append(tuple(path))
            used.append(target)
            return json.loads(exports[target][1])
        document = _walk(self._documents[node], inline)
        context.used[node] = tuple(dict.fromkeys(used))
        try:
            text = self._normalize(json.dumps(document, ensure_ascii=False, allow_nan=False),
                                   self._controls[node]['max_input_bytes'])
        except ValueError as error:
            grids = '; '.join(self._describe(target, context) for target in context.used[node])
            refused = ValueError(f'node {node}: the document with the upstream result of {grids} was refused: '
                                 f'{error}. Results are passed on as stored, never interpolated or reordered')
            refused.__cause__ = error
            self._held[key] = refused
            raise refused
        normalized = json.loads(text)
        for path in paths:
            if not isinstance(_at(normalized, path), dict) or _at(normalized, path).get('kind') != 'network-result':
                raise RuntimeError(f'node {node}: a result input moved during normalization')
        context.texts[node] = (text, tuple(paths))
        self._held[key] = (text, tuple(paths), context.used[node])
        return context.texts[node]

    @staticmethod
    def _describe(target, context):
        network = context.selected[target]._execution['result']['network']
        f = network['frequency_hz']
        return (f'{target} ({len(f)} frequencies {f[0]:g} to {f[-1]:g} Hz, ports '
                f'{", ".join(network["port_names"])})')

    def request(self, node, results=(), *, artifacts=None):
        """The existing ``SavedExecutionRequest`` of the resolved document."""
        context = self._context(self._known(node), results, artifacts)
        self._public_text(node, context)
        return self._request(node, context)

    def _request(self, node, context):
        text = self._text(node, context)[0]
        key = ('request', node, text)  # requests are kept with their texts
        if key not in self._held:
            self._held[key] = self._new_request(node, text)
        return self._held[key]

    def _new_request(self, node, text):
        controls = self._controls[node]
        text = self._sources.get(node, text)  # a node without references runs from its text as written
        if self._shared is None:
            return SavedExecutionRequest(text, **dict(controls, diagnostics=tuple(controls['diagnostics'])))
        key = ('request', text, _canonical(controls))
        out = self._shared.get(key)
        if out is None:
            out = self._shared[key] = SavedExecutionRequest(
                text, **dict(controls, diagnostics=tuple(controls['diagnostics'])))
        return out

    def input_sha256(self, node, results=(), *, artifacts=None):
        """SHA-256 of the node's resolved, normalized document: its request's ``input_sha256``."""
        context = self._context(self._known(node), results, artifacts)
        return _sha256(self._public_text(node, context))

    def definition_sha256(self, node, results=(), *, artifacts=None):
        """Merkle identity of a node's definition, or None when it is not yet known.

        It covers the node's canonical input and, for every reference, its
        pointer, target, mode and the target's own definition hash. A
        meaningful upstream change therefore changes every downstream hash;
        key order and number formatting that the readers normalize do not.
        Each ``network-result`` input is replaced by its upstream node and
        definition hash, so the hash does not depend on which run of that
        definition supplied the result. A node that consumes results is read
        with them, so its hash is None until every such upstream is current.
        """
        context = self._context(self._known(node), results, artifacts)
        if not self._holds[node]:
            return self._hashes()[node]
        return context.status[node].definition_sha256

    def _hashes(self):
        """Definition hashes of every node without result references (cached)."""
        hashes = self._hash_cache
        for node in self._order:
            if node not in hashes and not self._holds[node]:
                hashes[node] = self._hash(node, json.loads(self._text(node, None)[0]), hashes)
        return hashes

    def _hash(self, node, normalized, hashes):
        rows = [dict(pointer=p, node=t, mode=m, definition_sha256=hashes[t])
                for p, t, m in self._references[node]]
        return _sha256(_canonical(dict(basis='canonical-input', input=normalized, references=rows)))

    def _held_hash(self, node, context):
        text, paths = self._text(node, context)
        key = ('hash', node, text, tuple(context.hashes[t] for _, t, _ in self._references[node]))
        if key not in self._held:
            self._held[key] = self._marked_hash(node, text, paths, context)
        return self._held[key]

    def _marked_hash(self, node, text, paths, context):
        normalized = json.loads(text)
        for path in paths:
            origin = _at(normalized, path)['provenance']
            marker = {_REF: dict(node=origin['node'], mode='result', definition_sha256=origin['definition_sha256'])}
            parent = _at(normalized, path[:-1])
            parent[path[-1]] = marker
        return self._hash(node, normalized, context.hashes)

    # -- results, status and plans ----------------------------------------
    def bind(self, node, record, results=(), *, artifacts=None):
        """Bind a record run for the node's current resolved request."""
        if not isinstance(record, SavedExecutionRecord):
            raise ValueError('record must be a SavedExecutionRecord')
        context = self._context(self._known(node), results, artifacts, own=True)
        if self._holds[node] and context.status[node].definition_sha256 is None:
            raise ValueError(f'node {node}: an upstream whose result it consumes has no current result')
        expected = self._request(node, context).to_dict()
        data = record.to_dict()
        if _canonical(data['receipt']['request']) != _canonical(expected):
            raise ValueError(f'node {node}: the record was not run for this node\'s current request')
        h = context.hashes[node] if self._holds[node] else self._hashes()[node]
        consumed = []
        for target in context.used.get(node, ()) if self._holds[node] else ():
            upstream = context.selected[target]
            consumed.append(dict(node=target, request_id=upstream.request_id, run_id=upstream._run_id,
                                 artifacts=json.loads(upstream._artifacts)))
        return NodeResult._bound(node, h, record, consumed, data)

    def status(self, results=(), *, artifacts):
        """Status of every node from bound results and the current engine artifacts.

        ``artifacts`` is the host's declaration of the engine now in use, in
        the item form of execution records. A node is current when a bound
        result has its definition hash and the same declared artifacts and,
        for a node that consumes results, was run on the upstreams' current
        results (the same request).
        """
        if artifacts is None:
            raise ValueError('status needs the declared artifacts of the engine in use')
        return dict(self._context(None, results, artifacts).status)

    def _statuses(self, context, only=None):
        hashes = self._hashes()
        for node in self._order:
            if only is not None and node not in only:
                continue
            bound = context.by_node.get(node, [])
            if self._holds[node]:
                try:
                    h = self._held_hash(node, context)
                except _Unavailable:
                    context.status[node] = NodeStatus('stale' if bound else 'none',
                                                      'upstream-not-current' if bound else None, None, None)
                    continue
                except ValueError as error:  # the reader refused the upstream result as passed on
                    context.errors[node] = error
                    context.status[node] = NodeStatus('stale' if bound else 'none', 'upstream-result-refused',
                                                      None, None)
                    continue
                context.hashes[node] = h
            else:
                h = hashes[node]
                context.hashes[node] = h
            same = [r for r in bound if r.definition_sha256 == h]
            engine = [r for r in same if r._artifacts == context.artifacts]
            if engine and self._holds[node]:
                request_id = self._request(node, context).request_id
                consumed = [r for r in engine if r.request_id == request_id]
            else:
                consumed = engine
            # Only a complete execution is a result: a failed or incomplete run
            # matches the definition but leaves the node to be run again.
            complete = [r for r in consumed if r._status == 'complete']
            if complete:
                context.status[node] = NodeStatus('current', None, h, complete[-1]._run_id)
                context.selected[node] = complete[-1]
            elif consumed:
                context.status[node] = NodeStatus('stale', 'run-not-complete', h, None)
            elif engine:
                context.status[node] = NodeStatus('stale', 'upstream-result-changed', h, None)
            elif same:
                context.status[node] = NodeStatus('stale', 'engine-changed', h, None)
            elif bound:
                context.status[node] = NodeStatus('stale', 'definition-changed', h, None)
            else:
                context.status[node] = NodeStatus('none', None, h, None)

    def plan(self, targets, results=(), *, artifacts):
        """Nodes to execute, upstream first, so every target has a current result.

        A target that is current needs nothing. A ``result`` reference needs a
        current upstream result before the downstream node runs. A
        ``definition`` reference is resolved inside the downstream run, so the
        upstream node is not executed for it (its cost is part of that run),
        but every result reference in the inlined definitions is required.
        Run the nodes in the order given, binding each record before the next.
        """
        if isinstance(targets, str) or not targets:
            raise ValueError('targets must be a nonempty list of node IDs')
        targets = [self._known(target) for target in targets]
        if artifacts is None:
            raise ValueError('plan needs the declared artifacts of the engine in use')
        context = self._context(None, results, artifacts)
        status = context.status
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
        for node in self._order:
            if node in need and node in context.errors:
                raise context.errors[node]
        return tuple(node for node in self._order if node in need)

    def inlined_definitions(self, node):
        """How many times each upstream document is inlined into one run of ``node``.

        A count above one means that run repeats the upstream work (as nested
        documents do); a ``result`` reference would run it once instead.
        """
        counts = {}
        stack = [self._known(node)]
        while stack:
            for _, target, mode in self._references[stack.pop()]:
                if mode == 'definition':
                    counts[target] = counts.get(target, 0) + 1
                    stack.append(target)
        return dict(sorted(counts.items()))
