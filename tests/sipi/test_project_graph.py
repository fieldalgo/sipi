# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Project graph stage 0: references, resolution, Merkle identity, status and plans.

Resolution is checked against real nested documents: a definition reference
must give the same normalized bytes and the same request ID as the document
written by hand. Everything except the explicit execution of cheap lumped
networks runs without a field solve.
"""
import json

import pytest

from sipi import CrossSectionDocument, LumpedNetworkDocument
from sipi.crosssection import CrossSection
from sipi.execution import normalize_saved
from sipi.execution_record import SavedExecutionRecord
from sipi.execution_request import SavedExecutionRequest
from sipi.project_graph import NodeResult, ProjectGraph, references
from sipi.templates import microstrip

MESH = dict(edge_size=2.5e-6, far_size=.1e-3, grade=.05)
ENGINE = [dict(component='sipi', version='example-only', kind='wheel', sha256='1'*64)]
OTHER_ENGINE = [dict(component='sipi', version='example-only', kind='wheel', sha256='2'*64)]


def ref(node, mode='definition'):
    return {'$ref': {'node': node, 'mode': mode}}


def section(width=.3e-3):
    return CrossSectionDocument(microstrip(width=width, substrate_height=.2e-3, eps_r=4, thickness=35e-6),
                                mesh=MESH).to_dict()


def line7(cross_section):
    return dict(schema='sipi.transmission-line/7', cross_section=cross_section, frequency_hz=[1e9, 2e9],
                materials={}, conductor=dict(kind='perfect'), length_m=.02, reference_ohms=50.)


def line8(cross_section):
    """A sparse transmission-line/8: normalization writes the panel method and controls."""
    metal = dict(conductivity=58e6, relative_permeability=1., roughness=dict(kind='smooth'))
    return dict(schema='sipi.transmission-line/8', cross_section=cross_section, frequency_hz=[1e9, 2e9],
                materials={}, conductor=dict(kind='surface', ground_thickness=35e-6, **metal),
                length_m=.02, reference_ohms=50.)


def circuit(network, schema='sipi.circuit/1'):
    return dict(schema=schema, network=network, excitation=dict(kind='sources', voltages={'near:signal': 1}),
                terminations={'far:signal': 100})


def assembly(first, second):
    return dict(schema='sipi.network-assembly/2', network=first,
                connections=[dict(network=second, ports=[['far:signal', 'near:signal']])])


def transforms(network):
    return dict(schema='sipi.network-transforms/3', network=network,
                operations=[dict(kind='renormalize', reference_ohms=75)])


def tl(document):
    return dict(kind='transmission-line', document=document)


def nested_text(document):
    return normalize_saved(json.dumps(document))


def resolved_text(graph, node):
    return json.dumps(graph.resolve(node), sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)


def contains_ref(value):
    if isinstance(value, dict):
        return '$ref' in value or any(contains_ref(v) for v in value.values())
    if isinstance(value, list):
        return any(contains_ref(v) for v in value)
    return False


@pytest.fixture(autouse=True)
def no_fields(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('graph work solved fields'))


# -- real documents ---------------------------------------------------------

def chains():
    """(graph nodes, target, hand-written nested document) for three real chains."""
    cs = section()
    line = line7(cs)
    yield ('line7-circuit1', {'section': cs, 'line': line7(ref('section')),
                              'circuit': circuit(tl(ref('line')))}, 'circuit', circuit(tl(line)))
    line = line8(cs)
    yield ('line8-circuit2', {'section': cs, 'line': line8(ref('section')),
                              'circuit': circuit(tl(ref('line')), 'sipi.circuit/2')},
           'circuit', circuit(tl(line), 'sipi.circuit/2'))
    yield ('line8-assembly2-transforms3',
           {'section': cs, 'line': line8(ref('section')),
            'assembly': assembly(tl(ref('line')), tl(ref('line'))),
            'transforms': transforms(dict(kind='network-assembly', document=ref('assembly')))},
           'transforms', transforms(dict(kind='network-assembly', document=assembly(tl(line), tl(line)))))


@pytest.mark.parametrize('name,nodes,target,hand', list(chains()), ids=[c[0] for c in chains()])
def test_definition_references_give_the_hand_written_nested_document(name, nodes, target, hand):
    graph = ProjectGraph(nodes)
    text = resolved_text(graph, target)
    assert text == nested_text(hand)
    assert not contains_ref(json.loads(text))
    request = graph.request(target)
    assert request.input_json == text
    assert request.request_id == SavedExecutionRequest(json.dumps(hand)).request_id
    # Every intermediate node resolves to its own hand-written document as well.
    for node in graph.nodes:
        assert not contains_ref(graph.resolve(node))
        assert normalize_saved(resolved_text(graph, node)) == resolved_text(graph, node)


def test_existing_readers_keep_refusing_references():
    cs = section()
    for document in (line7(ref('section')), circuit(tl(ref('line'))), circuit(ref('line')),
                     assembly(tl(line7(cs)), tl(ref('line'))),
                     transforms(dict(kind='network-assembly', document=ref('assembly')))):
        with pytest.raises(ValueError):
            normalize_saved(json.dumps(document))
        with pytest.raises(ValueError):
            SavedExecutionRequest(json.dumps(document))


def test_a_slot_takes_the_upstream_document_as_written_by_the_downstream():
    """The downstream writes the slot; a mismatched kind is refused by the reader."""
    cs = section()
    graph = ProjectGraph({'section': cs, 'line': line7(ref('section')),
                          'circuit': circuit(dict(kind='volume-line', document=ref('line')))})
    with pytest.raises(ValueError):
        graph.resolve('circuit')
    graph = ProjectGraph({'section': cs, 'circuit': circuit(tl(ref('section')))})
    with pytest.raises(ValueError):
        graph.resolve('circuit')


# -- syntax and structure ---------------------------------------------------

@pytest.mark.parametrize('value,match', [
    ({'$ref': {'node': 'a', 'mode': 'definition'}, 'kind': 'x'}, 'only key'),
    ({'$ref': 'a'}, 'object with node and mode'),
    ({'$ref': {'node': 'a'}}, 'reference has missing or unknown fields'),
    ({'$ref': {'node': 'a', 'mode': 'definition', 'def': '0'}}, 'reference has missing or unknown fields'),
    ({'$ref': {'node': 'a', 'mode': 'copy'}}, 'mode must be "definition" or "result"'),
    ({'$ref': {'node': 'a b', 'mode': 'result'}}, 'valid node ID'),
    ({'$ref': {'node': 7, 'mode': 'result'}}, 'valid node ID'),
], ids=['extra-key', 'string', 'missing-mode', 'extra-field', 'bad-mode', 'bad-id', 'number-id'])
def test_reference_syntax_is_strict(value, match):
    with pytest.raises(ValueError, match=match):
        references(dict(schema='sipi.circuit/1', network=dict(kind='transmission-line', document=value)))


def test_references_report_json_pointers_in_document_order():
    document = assembly(tl(ref('first')), tl(ref('second', 'result')))
    assert references(document) == (('/network/document', 'first', 'definition'),
                                    ('/connections/0/network/document', 'second', 'result'))
    document = {'schema': 'sipi.circuit/1', 'a/b': [ref('n'), {'c~d': ref('m', 'result')}]}
    assert references(document) == (('/a~1b/0', 'n', 'definition'), ('/a~1b/1/c~0d', 'm', 'result'))


def test_nodes_unknown_references_cycles_and_schemas_are_refused():
    cs = section()
    with pytest.raises(ValueError, match="references unknown node 'missing'"):
        ProjectGraph({'line': line7(ref('missing'))})
    with pytest.raises(ValueError, match='reference cycle: a -> a'):
        ProjectGraph({'a': circuit(tl(ref('a')))})
    with pytest.raises(ValueError, match='reference cycle: a -> b -> a'):
        ProjectGraph({'a': circuit(tl(ref('b'))), 'b': line7(ref('a'))})
    with pytest.raises(ValueError, match='a node must hold a saved document'):
        ProjectGraph({'a': ref('b'), 'b': cs})
    with pytest.raises(ValueError, match='unsupported saved schema'):
        ProjectGraph({'a': dict(cs, schema='sipi.cross-section/99')})
    with pytest.raises(ValueError, match='node IDs'):
        ProjectGraph({'bad id': cs})
    with pytest.raises(ValueError, match='1..256 nodes'):
        ProjectGraph({})
    with pytest.raises(ValueError, match='controls must map existing node IDs'):
        ProjectGraph({'a': cs}, controls={'b': {}})
    with pytest.raises(ValueError, match='controls has missing or unknown fields'):
        ProjectGraph({'a': cs}, controls={'a': {'timeout': 1}})
    graph = ProjectGraph({'z': circuit(tl(ref('m'))), 'm': line7(ref('a')), 'a': cs, 'b': cs})
    assert graph.nodes == ('a', 'b', 'm', 'z')  # upstream first, ties by ID
    assert graph.downstream('a') == ('m', 'z')
    assert graph.downstream('b') == ()


# -- identity -----------------------------------------------------------------

def test_definition_hash_ignores_key_order_formatting_and_written_defaults():
    cs = section()
    base = ProjectGraph({'section': cs, 'line': line8(ref('section')), 'circuit': circuit(tl(ref('line')), 'sipi.circuit/2')})
    text = json.dumps(line8(ref('section')), indent=7)
    respelled = json.loads(text.replace('1000000000.0', '1e9').replace('2000000000.0', '2E+9'))
    reordered = dict(reversed(list(respelled.items())))
    explicit = dict(json.loads(normalize_saved(json.dumps(line8(cs)))), cross_section=ref('section'))
    assert explicit['current_method'] == 'panel' and 'panel' in explicit
    for line in (respelled, reordered, explicit):
        other = ProjectGraph({'circuit': circuit(tl(ref('line')), 'sipi.circuit/2'), 'line': line, 'section': cs})
        for node in ('section', 'line', 'circuit'):
            assert other.definition_sha256(node) == base.definition_sha256(node)


def test_upstream_edits_change_every_downstream_hash_and_nothing_else():
    def graph(width):
        return ProjectGraph({'section': section(width), 'line': line7(ref('section')),
                             'circuit': circuit(tl(ref('line'))), 'other': section(.5e-3)})
    old, new = graph(.3e-3), graph(.31e-3)
    for node in ('section', 'line', 'circuit'):
        assert old.definition_sha256(node) != new.definition_sha256(node)
    assert old.definition_sha256('other') == new.definition_sha256('other')
    assert graph(.3e-3).definition_sha256('circuit') == old.definition_sha256('circuit')
    # Same inlined content reached through a different node is a different definition.
    direct = ProjectGraph({'circuit': circuit(tl(line7(section())))})
    assert direct.definition_sha256('circuit') != old.definition_sha256('circuit')
    assert direct.request('circuit').request_id == old.request('circuit').request_id


# -- status and plans with executed records ------------------------------------

def lumped(resistance):
    return LumpedNetworkDocument([0, 1e9], resistance=resistance, inductance=2e-9).to_dict()


def lumped_circuit(node):
    return dict(schema='sipi.circuit/1', network=dict(kind='lumped-network', document=ref(node)),
                excitation=dict(kind='sources', voltages={'near': 1}), terminations={'far': 50})


def graph_with(resistance):
    """Two branches: a -> ca, and b -> cb, with cheap lumped networks."""
    return ProjectGraph({'a': lumped(resistance), 'ca': lumped_circuit('a'),
                         'b': lumped(5.), 'cb': lumped_circuit('b')})


def run(graph, node, run_id, artifacts=ENGINE):
    request = graph.request(node)
    return graph.bind(node, SavedExecutionRecord(request, request.run(), run_id=run_id, artifacts=artifacts))


def states(graph, results, artifacts=ENGINE):
    return {node: (s.state, s.reason) for node, s in graph.status(results, artifacts=artifacts).items()}


def test_status_follows_edits_undo_and_engine_changes(monkeypatch):
    monkeypatch.undo()  # lumped networks need no mesh; keep the guard off for real runs
    g10 = graph_with(10.)
    results = [run(g10, node, 'r-' + node) for node in g10.nodes]
    assert states(g10, results) == {n: ('current', None) for n in g10.nodes}
    assert g10.plan(['ca', 'cb'], results, artifacts=ENGINE) == ()
    # An upstream edit makes it and everything downstream stale; the other branch is untouched.
    g20 = graph_with(20.)
    assert states(g20, results) == {'a': ('stale', 'definition-changed'), 'ca': ('stale', 'definition-changed'),
                                    'b': ('current', None), 'cb': ('current', None)}
    assert g20.plan(['ca'], results, artifacts=ENGINE) == ('ca',)  # 'a' is inlined, not run
    assert g20.plan(['ca', 'cb'], results, artifacts=ENGINE) == ('ca',)
    more = results + [run(g20, 'ca', 'r-ca-20')]
    assert states(g20, more)['ca'] == ('current', None)
    # Returning to the old definition reuses the old records: nothing to recompute.
    assert states(graph_with(10.), more) == {n: ('current', None) for n in g10.nodes}
    assert graph_with(10.).plan(['ca', 'cb'], more, artifacts=ENGINE) == ()
    # A different declared engine makes matching records stale for that reason only.
    assert states(g10, results, OTHER_ENGINE) == {n: ('stale', 'engine-changed') for n in g10.nodes}
    assert g10.plan(['cb'], results, artifacts=OTHER_ENGINE) == ('cb',)
    current = g10.status(results, artifacts=ENGINE)
    assert current['ca'].run_id == 'r-ca' and current['ca'].definition_sha256 == g10.definition_sha256('ca')
    assert states(g10, ()) == {n: ('none', None) for n in g10.nodes}


def test_binding_requires_the_current_request(monkeypatch):
    monkeypatch.undo()
    g10, g20 = graph_with(10.), graph_with(20.)
    request = g10.request('ca')
    record = SavedExecutionRecord(request, request.run(), run_id='r1', artifacts=ENGINE)
    with pytest.raises(ValueError, match="not run for this node's current request"):
        g20.bind('ca', record)
    with pytest.raises(ValueError, match="not run for this node's current request"):
        g10.bind('cb', record)
    bound = g10.bind('ca', record)
    assert isinstance(bound, NodeResult) and bound.definition_sha256 == g10.definition_sha256('ca')
    with pytest.raises(ValueError, match='NodeResult'):
        g10.status([record], artifacts=ENGINE)
    with pytest.raises(ValueError, match='sipi component'):
        g10.status([bound], artifacts=[dict(ENGINE[0], component='other')])


# -- identity is pinned; caches and limits ------------------------------------

# Definition hashes and request IDs of the three chains as first committed. A
# change here changes every saved identity derived from them.
PINNED = {
    'line7-circuit1': ('0d0878c353a289754c0467d5791b6e675d830df1e2869dc61632912e81aa979d', {
        'section': 'c7a9888f8a7f50ec0002a5849e49e84b4cb3e27d38da12251dd3c85d54207da0',
        'line': '4e426ab38dffd0f34f1c56d796a3f31073166cf8586b0ca132bbde432d95f8f0',
        'circuit': 'a6a771e333e69e9a523e37422cc0b6962b5f05bc47d65e6375878bc4702086c6'}),
    'line8-circuit2': ('e8b4ccd79a7ab3ab35baa153aa94dd42b3ea406929ae92f446c5b7cef92970ce', {
        'section': 'c7a9888f8a7f50ec0002a5849e49e84b4cb3e27d38da12251dd3c85d54207da0',
        'line': '2295c4f18da9eb512d97e34dda31ae82ff564f09ada38461a9f017114c38f2ca',
        'circuit': '270c791d648cfd639f1c9c5c550df14472908579bad7fc00b1b6e4b44a59edc3'}),
    'line8-assembly2-transforms3': ('5c7fc63ee9f597611a7c44baab5b76f1f1b36323cd1e9c42df593b3181e1a9de', {
        'section': 'c7a9888f8a7f50ec0002a5849e49e84b4cb3e27d38da12251dd3c85d54207da0',
        'line': '2295c4f18da9eb512d97e34dda31ae82ff564f09ada38461a9f017114c38f2ca',
        'assembly': 'e6d8cb0afcfb045ef389b0e72c173cc351b58ce7bb4c2e0724d33b4a2468c168',
        'transforms': '75902300daa8c105b5cf582e8a6f3c6856d83ce769b97c3e8004360643fed5bf'}),
}


@pytest.mark.parametrize('name,nodes,target,hand', list(chains()), ids=[c[0] for c in chains()])
def test_identities_are_pinned_and_independent_of_caching_and_key_order(name, nodes, target, hand):
    request_id, definitions = PINNED[name]
    graph = ProjectGraph(nodes)
    assert {n: graph.definition_sha256(n) for n in graph.nodes} == definitions
    assert graph.request(target).request_id == request_id
    # Repeated calls reuse the graph's caches and return the same values.
    assert {n: graph.definition_sha256(n) for n in graph.nodes} == definitions
    assert graph.request(target).request_id == request_id
    # Status before any hash was asked for, on a fresh graph, agrees.
    fresh = ProjectGraph(nodes).status((), artifacts=ENGINE)
    assert {n: s.definition_sha256 for n, s in fresh.items()} == definitions

    def reverse(value):
        if isinstance(value, dict):
            return {k: reverse(value[k]) for k in reversed(list(value))}
        if isinstance(value, list):
            return [reverse(v) for v in value]
        return value
    flipped = ProjectGraph({n: reverse(nodes[n]) for n in reversed(list(nodes))})
    assert {n: flipped.definition_sha256(n) for n in flipped.nodes} == definitions
    assert flipped.request(target).request_id == request_id


def test_limits_on_nodes_bytes_and_reference_depth(monkeypatch):
    import sipi.project_graph as module
    cs = section()
    with pytest.raises(ValueError, match='1..256 nodes'):
        ProjectGraph({f'n{i}': cs for i in range(257)})
    assert len(ProjectGraph({f'n{i}': cs for i in range(256)}).nodes) == 256
    size = len(json.dumps({'a': cs}, sort_keys=True, separators=(',', ':')).encode('utf-8'))
    ProjectGraph({'a': cs}, max_graph_bytes=size)
    with pytest.raises(ValueError, match='more than max_graph_bytes'):
        ProjectGraph({'a': cs}, max_graph_bytes=size - 1)
    for bad in (0, 64 * 1024 * 1024 + 1, True, 1.5):
        with pytest.raises(ValueError, match='max_graph_bytes'):
            ProjectGraph({'a': cs}, max_graph_bytes=bad)
    with pytest.raises(ValueError, match='node a: document of .* exceeds its max_input_bytes'):
        ProjectGraph({'a': cs}, controls={'a': {'max_input_bytes': 100}})
    # A resolved document is held to its node's limit by the existing reader.
    graph = ProjectGraph({'section': cs, 'line': line7(ref('section'))},
                         controls={'line': {'max_input_bytes': 600}})
    with pytest.raises(ValueError, match='exceeds max_input_bytes'):
        graph.resolve('line')
    monkeypatch.setattr(module, '_MAX_DEPTH', 2)
    with pytest.raises(ValueError, match='node circuit: reference path of 3 nodes exceeds 2'):
        ProjectGraph({'section': cs, 'line': line7(ref('section')), 'circuit': circuit(tl(ref('line')))})
    ProjectGraph({'section': cs, 'line': line7(ref('section'))})




# -- stage 1: result references ------------------------------------------------

def result_circuit(node, schema='sipi.circuit/4', ports=('near', 'far')):
    return dict(schema=schema, network=ref(node, 'result'),
                excitation=dict(kind='sources', voltages={ports[0]: 1}), terminations={ports[1]: 50})


def results_graph(resistance=10.):
    """Upstream lumped 'a'; 'cr' consumes its result; 'tr' inlines 'cr''s upstream through a definition."""
    return ProjectGraph({'a': lumped(resistance), 'cr': result_circuit('a'),
                         'asm': dict(schema='sipi.network-assembly/5', network=ref('a', 'result'),
                                     connections=[dict(network=dict(kind='lumped-network', document=lumped(5.)),
                                                       ports=[['far', 'near']])]),
                         'tr': dict(schema='sipi.network-transforms/5',
                                    network=dict(kind='network-assembly', document=ref('asm')),
                                    operations=[dict(kind='renormalize', reference_ohms=75)])})


def record(graph, node, run_id, results=(), artifacts=ENGINE, execution=None):
    request = graph.request(node, results, artifacts=ENGINE)
    receipt = request.run() if execution is None else execution(request)
    return graph.bind(node, SavedExecutionRecord(request, receipt, run_id=run_id, artifacts=artifacts),
                      results, artifacts=ENGINE)


def test_result_references_stand_only_where_a_network_goes():
    cs = section()
    with pytest.raises(ValueError, match='/network/document: a result reference stands for a network'):
        ProjectGraph({'line': line7(cs), 'circuit': circuit(tl(ref('line', 'result')))})
    with pytest.raises(ValueError, match='/cross_section: a result reference stands for a network'):
        ProjectGraph({'section': cs, 'line': line7(ref('section', 'result'))})
    graph = ProjectGraph({'a': lumped(10.), 'cr': result_circuit('a')})
    assert graph.references('cr') == (('/network', 'a', 'result'),)
    assert graph.consumes_results('cr') and not graph.consumes_results('a')


def test_consumers_wait_for_a_current_upstream_result(monkeypatch):
    monkeypatch.undo()
    graph = results_graph()
    with pytest.raises(ValueError, match='pass the bound results and the current artifacts'):
        graph.resolve('cr')
    status = graph.status((), artifacts=ENGINE)
    assert (status['cr'].state, status['cr'].definition_sha256) == ('none', None)
    assert graph.definition_sha256('cr', (), artifacts=ENGINE) is None
    assert graph.plan(['cr'], artifacts=ENGINE) == ('a', 'cr')
    assert graph.plan(['tr'], artifacts=ENGINE) == ('a', 'tr')  # 'asm' is inlined into 'tr', 'a' is consumed
    a = [record(graph, 'a', 'ra')]
    assert graph.plan(['cr', 'tr'], a, artifacts=ENGINE) == ('cr', 'tr')
    resolved = graph.resolve('cr', a, artifacts=ENGINE)
    stored = lumped_document = LumpedNetworkDocument.from_dict(lumped(10.)).analyze()
    assert resolved['network'] == dict(kind='network-result',
        touchstone=dict(text=stored.touchstone(), ports=2, port_names=['near', 'far']),
        provenance=dict(node='a', definition_sha256=graph.definition_sha256('a'), request_id=a[0].request_id))
    assert not contains_ref(resolved) and not contains_ref(graph.resolve('tr', a, artifacts=ENGINE))
    del lumped_document


def test_a_consumer_runs_as_the_same_document_written_by_hand(monkeypatch):
    """End to end: the receipt equals that of the hand-written network-result document."""
    monkeypatch.undo()
    graph = results_graph()
    a = [record(graph, 'a', 'ra')]
    request = graph.request('cr', a, artifacts=ENGINE)
    hand = result_circuit('a')
    hand['network'] = json.loads(request.input_json)['network']
    by_hand = SavedExecutionRequest(json.dumps(hand))
    assert by_hand.request_id == request.request_id and by_hand.input_json == request.input_json
    assert request.run() == by_hand.run()
    # The network-result reads exactly as the same Touchstone input in an older circuit.
    touchstone = dict(hand['network']['touchstone'], kind='touchstone')
    old = SavedExecutionRequest(json.dumps(dict(hand, schema='sipi.circuit/1', network=touchstone))).run()
    assert old['execution']['result'] == request.run()['execution']['result']
    upstream = a[0].record.receipt['execution']['result']['network']
    assert request.run()['execution']['result']['network']['s'] == upstream['s']


def test_a_field_solved_upstream_passes_its_network_on(monkeypatch):
    monkeypatch.undo()
    graph = ProjectGraph({'section': section(), 'line': line7(ref('section')),
                          'circuit': dict(circuit(ref('line', 'result')), schema='sipi.circuit/4')})
    assert graph.plan(['circuit'], artifacts=ENGINE) == ('line', 'circuit')
    line = [record(graph, 'line', 'rl')]
    request = graph.request('circuit', line, artifacts=ENGINE)
    network = json.loads(request.input_json)['network']
    hand = SavedExecutionRequest(json.dumps(dict(circuit(network), schema='sipi.circuit/4')))
    assert hand.request_id == request.request_id
    out = request.run()['execution']['result']
    assert out['network'] == line[0].record.receipt['execution']['result']['network']
    done = line + [record(graph, 'circuit', 'rc', line)]
    assert {n: s.state for n, s in graph.status(done, artifacts=ENGINE).items()} == \
        {'section': 'none', 'line': 'current', 'circuit': 'current'}


def tamper(scale):
    """A receipt whose network differs from a real run's by a scale factor on S."""
    def run(request):
        receipt = request.run()
        s = receipt['execution']['result']['network']['s']
        s['real'] = [[[x * scale for x in row] for row in m] for m in s['real']]
        return receipt
    return run


def test_status_of_consumers_follows_upstream_results(monkeypatch):
    monkeypatch.undo()
    graph = results_graph()
    a = record(graph, 'a', 'ra')
    cr = record(graph, 'cr', 'rcr', [a])
    tr = record(graph, 'tr', 'rtr', [a])
    done = [a, cr, tr]
    states = lambda results, artifacts=ENGINE: {n: (s.state, s.reason) for n, s in
                                                graph.status(results, artifacts=artifacts).items()}
    ran = {n: ('current', None) for n in ('a', 'cr', 'tr')}
    assert states(done) == dict(ran, asm=('none', None))  # 'asm' is inlined into 'tr', never run alone
    hashes = {n: graph.definition_sha256(n, done, artifacts=ENGINE) for n in graph.nodes}
    # Another run of the same upstream definition with different bytes: consumers are stale for that reason.
    other = record(graph, 'a', 'ra2', execution=tamper(.999))
    assert states(done + [other]) == {'a': ('current', None), 'asm': ('none', None),
        'cr': ('stale', 'upstream-result-changed'), 'tr': ('stale', 'upstream-result-changed')}
    # The definition hash names the upstream definition, not the run that supplied the result.
    assert {n: graph.definition_sha256(n, done + [other], artifacts=ENGINE) for n in graph.nodes} == hashes
    assert graph.plan(['cr', 'tr'], done + [other], artifacts=ENGINE) == ('cr', 'tr')
    # Re-running the upstream under a new engine with identical bytes keeps consumers' requests:
    # they are stale for their own engine only, and a rerun reproduces the same request IDs.
    again = record(graph, 'a', 'ra3', artifacts=OTHER_ENGINE)
    new = graph.status(done + [again], artifacts=OTHER_ENGINE)
    assert (new['a'].state, new['cr'].reason) == ('current', 'engine-changed')
    assert graph.request('cr', done + [again], artifacts=OTHER_ENGINE).request_id == cr.request_id
    # An upstream edit: consumers lose their definition hash until the upstream runs again.
    edited = results_graph(20.)
    status = edited.status(done, artifacts=ENGINE)
    assert (status['a'].reason, status['cr'].reason, status['cr'].definition_sha256) == \
        ('definition-changed', 'upstream-not-current', None)
    with pytest.raises(ValueError, match='has no current result'):
        edited.bind('cr', cr.record, done, artifacts=ENGINE)
    # Undo: everything is current again with the old records.
    assert {n: s.state for n, s in results_graph().status(done, artifacts=ENGINE).items()} == \
        {'a': 'current', 'asm': 'none', 'cr': 'current', 'tr': 'current'}


def test_grids_that_do_not_match_are_refused_with_the_reason(monkeypatch):
    monkeypatch.undo()
    graph = ProjectGraph({'a': LumpedNetworkDocument([0, 2e9], resistance=10., inductance=2e-9).to_dict(),
                          'asm': dict(schema='sipi.network-assembly/5', network=ref('a', 'result'),
                                      connections=[dict(network=dict(kind='lumped-network', document=lumped(5.)),
                                                        ports=[['far', 'near']])])})
    a = [record(graph, 'a', 'ra')]
    with pytest.raises(ValueError, match=r'upstream result of a \(2 frequencies 0 to 2e\+09 Hz, ports near, far\) '
                                         r'was refused: .*identical frequency samples.*never interpolated'):
        graph.resolve('asm', a, artifacts=ENGINE)
    status = graph.status(a, artifacts=ENGINE)
    assert status['a'].state == 'current'
    assert (status['asm'].state, status['asm'].reason) == ('none', 'upstream-result-refused')
    with pytest.raises(ValueError, match='never interpolated'):
        graph.plan(['asm'], a, artifacts=ENGINE)


def test_only_the_new_container_versions_read_network_result(monkeypatch):
    monkeypatch.undo()
    graph = results_graph()
    a = [record(graph, 'a', 'ra')]
    network = graph.resolve('cr', a, artifacts=ENGINE)['network']
    for schema in ('sipi.circuit/1', 'sipi.circuit/2', 'sipi.circuit/3'):
        with pytest.raises(ValueError, match='network-result requires circuit/4, network-assembly/5'):
            normalize_saved(json.dumps(dict(result_circuit('a', schema), network=network)))
    for bad in (dict(network, provenance=dict(network['provenance'], request_id='x')),
                dict(network, provenance=dict(network['provenance'], extra=1)),
                dict(network, touchstone=dict(network['touchstone'], ports=3))):
        with pytest.raises(ValueError):
            normalize_saved(json.dumps(dict(result_circuit('a'), network=bad)))
    with pytest.raises(ValueError, match='nested network-transforms/5 requires circuit/4'):
        normalize_saved(json.dumps(dict(circuit(dict(kind='network-transform', document=graph.resolve(
            'tr', a, artifacts=ENGINE)), 'sipi.circuit/3'))))


def test_inlined_definition_counts():
    cs = section()
    graph = ProjectGraph(dict(next(chains())[1], **{
        'twice': assembly(tl(ref('line')), tl(ref('line'))), 'after': transforms(dict(kind='network-assembly',
                                                                                      document=ref('twice')))}))
    assert graph.inlined_definitions('after') == {'line': 2, 'section': 2, 'twice': 1}
    assert graph.inlined_definitions('section') == {}
    del cs


def test_bindings_come_only_from_bind_and_record_what_they_consumed(monkeypatch):
    monkeypatch.undo()
    graph = results_graph()
    a = record(graph, 'a', 'ra')
    with pytest.raises(TypeError, match='made by ProjectGraph.bind'):
        NodeResult('a', '0' * 64, a.record)
    assert a.consumed == ()
    cr = record(graph, 'cr', 'rcr', [a])
    assert cr.consumed == (dict(node='a', request_id=a.request_id, run_id='ra', artifacts=ENGINE),)
    tr = record(graph, 'tr', 'rtr', [a])  # consumed through the inlined assembly
    assert [row['node'] for row in tr.consumed] == ['a']
    # The consumed run is kept beside the request: a re-run with identical bytes keeps the request.
    again = record(graph, 'a', 'ra-again')
    assert graph.request('cr', [a, again], artifacts=ENGINE).request_id == cr.request_id
    assert graph.bind('cr', cr.record, [a, again], artifacts=ENGINE).consumed[0]['run_id'] == 'ra-again'
