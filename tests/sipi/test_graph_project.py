# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Project graph stage 2: saved projects of nodes and design variants (sipi.project/2).

Everything except the explicit execution of cheap lumped networks runs without
a field solve. Stored results are bound again by ``ProjectGraph.bind`` whenever
a project is read; nothing a file claims about a record is taken on trust.
"""
import copy
import hashlib
import json

import pytest

from sipi import LumpedNetworkDocument
from sipi.crosssection import CrossSection
from sipi.execution_record import SavedExecutionRecord
from sipi.execution_request import SavedExecutionRequest
from sipi.graph_project import SavedGraphProject, upgrade_project
from sipi.project import SavedProject
from sipi.project_graph import NodeResult, ProjectGraph

from test_project_graph import PINNED, chains, tamper

ENGINE = [dict(component='sipi', version='example-only', kind='wheel', sha256='1'*64)]
OTHER_ENGINE = [dict(component='sipi', version='example-only', kind='wheel', sha256='2'*64)]


@pytest.fixture(autouse=True)
def no_fields(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('project work solved fields'))


def ref(node, mode='definition'):
    return {'$ref': {'node': node, 'mode': mode}}


def lumped(resistance):
    return LumpedNetworkDocument([0, 1e9], resistance=resistance, inductance=2e-9).to_dict()


def consumer(node='a', load=50):
    return dict(schema='sipi.circuit/4', network=ref(node, 'result'),
                excitation=dict(kind='sources', voltages={'near': 1}), terminations={'far': load})


def nested(node='a'):
    return dict(schema='sipi.circuit/1', network=dict(kind='lumped-network', document=ref(node)),
                excitation=dict(kind='sources', voltages={'near': 1}), terminations={'far': 50})


def text(document):
    return json.dumps(document, ensure_ascii=False)


def node(node_id, document, **more):
    return dict(node_id=node_id, label=f'{node_id} 노드', source_text=text(document), **more)


def project(nodes=None, **options):
    """Upstream 'a'; 'cr' consumes its result; 'ca' inlines its definition."""
    nodes = [node('a', lumped(10.)), node('cr', consumer()), node('ca', nested())] if nodes is None else nodes
    return SavedGraphProject(nodes, project_id='board:x', design_id='a', title='채널 비교', label='기준', **options)


def run(saved, design_id, node_id, run_id, *, artifacts=ENGINE, execution=None, select=False):
    request = saved.prepare(design_id, node_id, artifacts=artifacts)
    receipt = request.run() if execution is None else execution(request)
    record = SavedExecutionRecord(request, receipt, run_id=run_id, artifacts=artifacts)
    return saved.attach_record(design_id, node_id, record, select=select)


def states(saved, design_id, artifacts=ENGINE):
    return {n: (s.state, s.reason, s.run_id) for n, s in saved.status(design_id, artifacts=artifacts).items()}


def rehash(data):
    body = {k: v for k, v in data.items() if k != 'content_sha256'}
    data['content_sha256'] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()).hexdigest()
    return data


def changed(saved, edit):
    data = saved.to_dict()
    edit(data)
    return rehash(data)


def ran():
    """The default project with every runnable node of design 'a' run once."""
    saved = run(project(), 'a', 'a', 'run:a')
    saved = run(saved, 'a', 'cr', 'run:cr')
    return run(saved, 'a', 'ca', 'run:ca')


# -- the saved form ------------------------------------------------------------

def test_save_and_reopen_give_the_same_bytes_and_the_same_answers():
    saved = ran().add_design('b', '부하 75 Ω', overrides={'cr': text(consumer(load=75))})
    saved = saved.select_record('a', 'cr', 'run:cr')
    stored = saved.dumps()
    reopened = SavedGraphProject.loads(stored)
    assert reopened.dumps() == stored and reopened == saved
    assert SavedGraphProject.from_dict(json.loads(stored)).dumps() == stored
    assert json.dumps(json.loads(stored), sort_keys=True, separators=(',', ':'), ensure_ascii=False) == stored
    data = reopened.to_dict()
    assert set(data) == {'schema', 'project_id', 'title', 'nodes', 'designs', 'content_sha256'}
    assert data['schema'] == 'sipi.project/2' and data['title'] == '채널 비교'
    assert [set(n) for n in data['nodes']] == [{'node_id', 'label', 'source_text', 'controls'}] * 3
    assert [set(d) for d in data['designs']] == [{'design_id', 'label', 'overrides', 'records', 'selected'}] * 2
    assert [set(w) for w in data['designs'][0]['records']] == [{'node_id', 'consumed', 'record'}] * 3
    assert data['designs'][0]['selected'] == {'cr': 'run:cr'}
    assert data['designs'][1]['overrides'] == {'cr': dict(source_text=text(consumer(load=75)),
                                                         controls=saved.node('cr')['controls'])}
    assert reopened.node_ids == ('a', 'cr', 'ca') and reopened.design_ids == ('a', 'b')
    for design_id in ('a', 'b'):
        assert states(reopened, design_id) == states(saved, design_id)
    assert states(reopened, 'a') == {'a': ('current', None, 'run:a'), 'cr': ('current', None, 'run:cr'),
                                     'ca': ('current', None, 'run:ca')}
    # The original text of every node is kept as written, references included.
    assert reopened.node('cr')['source_text'] == text(consumer())
    assert '$ref' in reopened.node('cr')['source_text'] and '$ref' not in reopened.prepare(
        'a', 'cr', artifacts=ENGINE).input_json


def test_snapshots_are_immutable_and_edits_return_new_ones():
    first = project()
    second = run(first, 'a', 'a', 'run:a')
    assert first.design('a')['records'] == [] and len(second.design('a')['records']) == 1
    with pytest.raises(AttributeError):
        first._data_json = '{}'
    detached = second.design('a')
    detached['records'].clear()
    assert len(second.design('a')['records']) == 1


def test_changed_content_checksums_and_strict_structure_are_refused():
    saved = ran()
    stored = saved.dumps()
    with pytest.raises(ValueError, match='content digest mismatch'):
        SavedGraphProject.loads(stored.replace('채널 비교', '채널 비고'))
    for edit, match in (
            (lambda d: d.update(extra=1), 'missing or unknown fields'),
            (lambda d: d.pop('title'), 'missing or unknown fields'),
            (lambda d: d.update(schema='sipi.project/3'), 'unsupported project schema'),
            (lambda d: d['nodes'][0].update(note='x'), 'missing or unknown fields'),
            (lambda d: d['nodes'].append(copy.deepcopy(d['nodes'][0])), 'node IDs must be valid and unique'),
            (lambda d: d['nodes'][0].update(label=' '), 'label must be nonempty text'),
            (lambda d: d['nodes'][0]['controls'].pop('diagnostics'), 'missing or unknown fields'),
            (lambda d: d['nodes'][0]['controls'].update(diagnostics=['modes', 'characteristic']),
             'controls must be canonical'),
            (lambda d: d['nodes'][0]['controls'].update(max_input_bytes=10), 'source_text exceeds its max_input_bytes'),
            (lambda d: d['nodes'][0].update(source_text='{"schema": "sipi.lumped-network/1", "schema": 1}'),
             'node a: duplicate JSON field'),
            (lambda d: d['nodes'][0].update(source_text='{"schema": "sipi.unknown/1"}'), 'unsupported saved schema'),
            (lambda d: d['nodes'][0].update(source_text=text(dict(lumped(10.), resistance_ohm='x'))), 'node a: '),
            (lambda d: d['nodes'][1].update(source_text=text(consumer('zz'))), 'references unknown node'),
            (lambda d: d['nodes'][0].update(source_text=text(nested('ca'))), 'reference cycle'),
            (lambda d: d['designs'][0].update(overrides={'zz': d['nodes'][0]}), 'overrides must map existing node IDs'),
            (lambda d: d['designs'][0].update(overrides={'a': dict(source_text=text(lumped(1.)))}),
             'missing or unknown fields'),
            (lambda d: d['designs'].append(copy.deepcopy(d['designs'][0])), 'design IDs must be valid and unique'),
            (lambda d: d['designs'][0]['records'].append(copy.deepcopy(d['designs'][0]['records'][0])),
             'run IDs must be unique'),
            (lambda d: d['designs'][0]['records'][0].update(node_id='zz'), 'a record names an unknown node'),
            (lambda d: d['designs'][0]['records'][0].update(definition_sha256='0' * 64), 'missing or unknown fields'),
            (lambda d: d['designs'][0]['records'][0]['record'].update(run_id='run:other'),
             'execution record content digest mismatch'),
            (lambda d: d['designs'][0]['records'][1]['consumed'][0].update(request_id='x'), 'consumed results need'),
            (lambda d: d['designs'][0]['records'][1]['consumed'][0].update(artifacts=[]), 'artifacts must contain'),
            (lambda d: d['designs'][0].update(selected={'a': 'run:none'}), 'does not identify a record of that node'),
            (lambda d: d['designs'][0].update(selected={'a': 'run:cr'}), 'does not identify a record of that node'),
            (lambda d: d['designs'][0].update(selected=[]), 'selected must map'),
            (lambda d: d.update(designs=[]), '1..64 designs'),
            (lambda d: d.update(nodes=[]), '1..256 nodes')):
        with pytest.raises(ValueError, match=match):
            SavedGraphProject.from_dict(changed(saved, edit))
    for bad in ('{"schema": "sipi.project/2", "schema": "sipi.project/2"}', stored.replace('1000000000.0', 'NaN', 1)):
        with pytest.raises(ValueError, match='duplicate JSON field|nonfinite JSON number'):
            SavedGraphProject.loads(bad)
    with pytest.raises(ValueError, match='must be JSON text'):
        SavedGraphProject.loads(stored.encode())


def test_limits_on_nodes_designs_records_and_bytes(monkeypatch):
    import sipi.graph_project as module
    document = lumped(10.)
    assert len(project([node(f'n{i}', document) for i in range(256)]).node_ids) == 256
    with pytest.raises(ValueError, match='1..256 nodes'):
        project([node(f'n{i}', document) for i in range(257)])
    saved = project([node('a', document)])
    for i in range(63):
        saved = saved.add_design(f'd{i}', f'variant {i}')
    assert len(saved.design_ids) == 64
    with pytest.raises(ValueError, match='1..64 designs'):
        saved.add_design('one-more', 'variant')
    with pytest.raises(ValueError, match='1..64 designs'):
        project([node('a', document)]).remove_design('a')
    monkeypatch.setattr(module, '_MAX_RECORDS', 3)
    saved = project([node('a', document)]).add_design('b', 'other')
    for i, design_id in enumerate('aba'):
        saved = run(saved, design_id, 'a', f'run:{i}')
    with pytest.raises(ValueError, match='at most 3 execution records'):
        run(saved, 'b', 'a', 'run:3')
    monkeypatch.undo()
    size = len(saved.dumps().encode('utf-8'))
    assert SavedGraphProject.loads(saved.dumps(), max_project_bytes=size).dumps() == saved.dumps()
    with pytest.raises(ValueError, match='exceeds max_project_bytes'):
        SavedGraphProject.loads(saved.dumps(), max_project_bytes=size - 1)
    with pytest.raises(ValueError, match='exceeds max_project_bytes'):
        SavedGraphProject.from_dict(saved.to_dict(), max_project_bytes=size - 1)
    for bad in (0, 1024 * 1024 * 1024 + 1, True, 1.5):
        with pytest.raises(ValueError, match='max_project_bytes'):
            SavedGraphProject.loads(saved.dumps(), max_project_bytes=bad)
    # Edits keep the snapshot's own limit.
    tight = SavedGraphProject.loads(saved.dumps(), max_project_bytes=size)
    with pytest.raises(ValueError, match='exceeds max_project_bytes'):
        tight.add_design('c', 'one more')


def test_original_text_and_its_byte_limit_are_kept():
    """A node without references runs from its text as written, as a version-1 design does."""
    compact = json.dumps(lumped(10.), separators=(',', ':'))
    limit = len(compact.encode('utf-8'))
    request = SavedExecutionRequest(compact, max_input_bytes=limit)
    assert len(request.input_json) > limit  # the canonical form alone would not be admitted
    saved = project([node('a', {}, controls=dict(max_input_bytes=limit)) | dict(source_text=compact)])
    assert saved.node('a')['source_text'] == compact
    prepared = saved.prepare('a', 'a')
    assert prepared.source_text == compact and prepared.to_dict() == request.to_dict()
    with pytest.raises(ValueError, match='source_text exceeds its max_input_bytes'):
        project([node('a', {}, controls=dict(max_input_bytes=limit - 1)) | dict(source_text=compact)])
    spaced = json.dumps(lumped(10.), indent=3)
    assert project([node('a', {}) | dict(source_text=spaced)]).prepare('a', 'a').request_id == \
        SavedExecutionRequest(compact).request_id


# -- designs are overrides -----------------------------------------------------

def test_a_design_with_overrides_is_the_graph_written_directly():
    saved = project().add_design('b', 'R 20, 부하 75', overrides={
        'a': text(lumped(20.)), 'cr': (text(consumer(load=75)), dict(max_evaluations=64))})
    direct = ProjectGraph({'a': lumped(20.), 'cr': consumer(load=75), 'ca': nested()},
                          controls={'cr': dict(max_evaluations=64)})
    same = project([node('a', lumped(20.)), node('cr', consumer(load=75), controls=dict(max_evaluations=64)),
                    node('ca', nested())])
    assert saved.definition('b', 'a') == dict(node_id='a', label='a 노드', source_text=text(lumped(20.)),
                                              controls=saved.node('a')['controls'], overridden=True)
    assert saved.definition('b', 'ca')['overridden'] is False
    assert saved.definition('b', 'cr')['controls']['max_evaluations'] == 64
    for node_id in ('a', 'ca'):
        assert saved.definition_sha256('b', node_id) == direct.definition_sha256(node_id) \
            == same.definition_sha256('a', node_id)
        assert saved.prepare('b', node_id).to_dict() == direct.request(node_id).to_dict()
    assert saved.definition_sha256('b', 'a') != saved.definition_sha256('a', 'a')
    assert saved.definition_sha256('b', 'ca') != saved.definition_sha256('a', 'ca')  # downstream of the override
    # With the upstream run, the consumer is the same request as in the direct graph.
    saved = run(saved, 'b', 'a', 'run:b:a')
    upstream = direct.bind('a', saved.find_record('run:b:a')[2])
    assert saved.prepare('b', 'cr', artifacts=ENGINE).to_dict() == \
        direct.request('cr', [upstream], artifacts=ENGINE).to_dict()
    assert saved.definition_sha256('b', 'cr', artifacts=ENGINE) == \
        direct.definition_sha256('cr', [upstream], artifacts=ENGINE)
    # Designs with the same definitions share one graph; clearing the overrides returns to it.
    assert saved.graph('a') is not saved.graph('b')
    cleared = saved.clear_override('b', 'a').clear_override('b', 'cr')
    assert cleared.graph('b') is cleared.graph('a')
    with pytest.raises(ValueError, match='does not override this node'):
        cleared.clear_override('b', 'a')


@pytest.mark.parametrize('name,nodes,target,hand', list(chains()), ids=[c[0] for c in chains()])
def test_pinned_identities_of_the_real_chains_hold_in_a_project(name, nodes, target, hand):
    """The stage-0 hashes and request IDs, read through a saved project and through an override."""
    request_id, definitions = PINNED[name]
    saved = project([node(n, document) for n, document in nodes.items()])
    reopened = SavedGraphProject.loads(saved.dumps())
    assert {n: reopened.definition_sha256('a', n) for n in nodes} == definitions
    assert reopened.prepare('a', target).request_id == request_id
    assert reopened.prepare('a', target).request_id == SavedExecutionRequest(json.dumps(hand)).request_id
    # A design that overrides a node with reordered, respaced text of the same document is the same design.
    spaced = json.dumps({k: nodes[target][k] for k in reversed(list(nodes[target]))}, indent=1)
    other = saved.add_design('b', 'respaced', overrides={target: spaced})
    assert {n: other.definition_sha256('b', n) for n in nodes} == definitions
    assert other.prepare('b', target).request_id == request_id


def test_invalid_overrides_are_refused_with_the_design_named():
    saved = project()
    with pytest.raises(ValueError, match='design b: reference cycle: a -> ca -> a'):
        saved.add_design('b', 'cycle', overrides={'a': text(nested('ca'))})
    with pytest.raises(ValueError, match='design b: node cr: /network references unknown node'):
        saved.add_design('b', 'unknown', overrides={'cr': text(consumer('zz'))})
    with pytest.raises(ValueError, match='node_id is not in this project'):
        saved.add_design('b', 'unknown', overrides={'zz': text(lumped(1.))})
    with pytest.raises(ValueError, match='design b: node a: '):
        saved.add_design('b', 'broken', overrides={'a': text(dict(lumped(10.), resistance_ohm=-1))})


# -- results are shared between designs ----------------------------------------

def test_an_upstream_result_is_reused_by_a_design_that_did_not_change_it():
    saved = ran()
    saved = saved.add_design('b', '부하 75 Ω', overrides={'cr': text(consumer(load=75))})
    saved = saved.add_design('c', 'R 20 Ω', overrides={'a': text(lumped(20.))})
    # Design b changed only the consumer: the upstream run of design a is current there.
    assert states(saved, 'b') == {'a': ('current', None, 'run:a'), 'cr': ('stale', 'definition-changed', None),
                                  'ca': ('current', None, 'run:ca')}
    assert saved.plan('b', ['cr', 'ca'], artifacts=ENGINE) == ('cr',)
    assert saved.design('b')['records'] == [] and saved.find_record('run:a')[0] == 'a'
    # Design c changed the upstream: it and everything downstream of it are stale.
    assert states(saved, 'c') == {'a': ('stale', 'definition-changed', None),
                                  'cr': ('stale', 'upstream-not-current', None),
                                  'ca': ('stale', 'definition-changed', None)}
    assert saved.plan('c', ['cr', 'ca'], artifacts=ENGINE) == ('a', 'ca', 'cr')
    assert saved.definition_sha256('c', 'cr', artifacts=ENGINE) is None
    # Running the consumer in design b uses design a's upstream run and records it.
    saved = run(saved, 'b', 'cr', 'run:b:cr')
    wrapper = saved.design('b')['records'][0]
    assert wrapper['node_id'] == 'cr' and [(row['node'], row['run_id']) for row in wrapper['consumed']] == \
        [('a', 'run:a')]
    assert states(saved, 'b')['cr'] == ('current', None, 'run:b:cr')
    assert states(saved, 'a')['cr'] == ('current', None, 'run:cr')  # each design keeps its own consumer result
    # The same holds after reopening, and the other way round: design a reuses what design c ran.
    saved = run(saved, 'c', 'a', 'run:c:a')
    reopened = SavedGraphProject.loads(saved.dumps())
    assert states(reopened, 'b') == states(saved, 'b') and states(reopened, 'c')['a'] == ('current', None, 'run:c:a')
    back = reopened.update_node('a', text(lumped(20.)))
    assert states(back, 'a')['a'] == ('current', None, 'run:c:a')
    assert states(back, 'a')['cr'] == ('stale', 'definition-changed', None)
    # A new engine declaration makes every stored result stale for that reason.
    assert states(saved, 'b', OTHER_ENGINE)['a'] == ('stale', 'engine-changed', None)
    # A design without any record of a node that was never run anywhere is 'none'.
    assert states(project().add_design('b', 'empty'), 'b')['a'][0] == 'none'


def test_removing_a_design_removes_the_results_other_designs_shared():
    saved = ran().add_design('b', '부하 75 Ω', overrides={'cr': text(consumer(load=75))})
    saved = run(saved, 'b', 'cr', 'run:b:cr', select=True)
    assert saved.current_record('b', 'cr').run_id == 'run:b:cr'
    alone = saved.remove_design('a')
    assert alone.design_ids == ('b',)
    # The upstream run lived in design a: the consumer's record stays as history and is no longer current.
    assert alone.current_record('b', 'cr') is None and len(alone.design('b')['records']) == 1
    assert states(alone, 'b') == {'a': ('none', None, None), 'cr': ('stale', 'upstream-not-current', None),
                                  'ca': ('none', None, None)}
    assert saved.current_record('b', 'cr').run_id == 'run:b:cr'  # the earlier snapshot is unchanged


# -- stored records are bound again, never trusted ------------------------------

def test_reading_binds_every_record_again_through_the_graph():
    saved = ran()
    graph = saved.graph('a')
    results = saved.results('a')
    assert all(isinstance(r, NodeResult) for r in results) and [r.node for r in results] == ['a', 'cr', 'ca']
    # The bindings equal those a host makes directly with ProjectGraph.bind on the same records.
    a = graph.bind('a', saved.find_record('run:a')[2])
    cr = graph.bind('cr', saved.find_record('run:cr')[2], [a], artifacts=ENGINE)
    for made, read in ((a, results[0]), (cr, results[1])):
        assert (made.node, made.definition_sha256, made.consumed, made.record.dumps()) == \
            (read.node, read.definition_sha256, read.consumed, read.record.dumps())
    assert list(cr.consumed) == saved.design('a')['records'][1]['consumed'] == [
        dict(node='a', request_id=a.request_id, run_id='run:a', artifacts=ENGINE)]
    reopened = SavedGraphProject.loads(saved.dumps())
    assert [(r.node, r.definition_sha256, r.consumed) for r in reopened.results('a')] == \
        [(r.node, r.definition_sha256, r.consumed) for r in results]


def test_forged_node_ids_and_consumed_rows_do_not_make_a_result_current():
    saved = ran().select_record('a', 'a', 'run:a').select_record('a', 'cr', 'run:cr')
    other = run(saved, 'a', 'a', 'run:a2', execution=tamper(.999))  # same definition, other bytes
    cases = dict(
        # The consumer's record is said to have consumed another run of the upstream.
        other_run=lambda d: d['designs'][0]['records'][1]['consumed'][0].update(run_id='run:a2'),
        missing_run=lambda d: d['designs'][0]['records'][1]['consumed'][0].update(run_id='run:gone'),
        other_request=lambda d: d['designs'][0]['records'][1]['consumed'][0].update(request_id='0' * 64),
        other_engine=lambda d: d['designs'][0]['records'][1]['consumed'][0].update(artifacts=OTHER_ENGINE),
        nothing_consumed=lambda d: d['designs'][0]['records'][1].update(consumed=[]),
        # A record of one node is filed under another node.
        other_node=lambda d: d['designs'][0]['records'][1].update(node_id='ca'),
        # A node that consumes nothing is said to have consumed a result.
        extra=lambda d: d['designs'][0]['records'][2].update(
            consumed=copy.deepcopy(d['designs'][0]['records'][1]['consumed'])),
        # Records that name each other.
        loop=lambda d: d['designs'][0]['records'][0].update(consumed=[dict(
            d['designs'][0]['records'][1]['consumed'][0], node='cr', run_id='run:cr')]))
    for name, edit in cases.items():
        forged = changed(other, edit)
        if name in ('other_run', 'missing_run', 'other_request', 'other_engine', 'nothing_consumed', 'other_node',
                    'loop'):
            with pytest.raises(ValueError, match='design a: the select'):
                SavedGraphProject.from_dict(forged)  # the selection no longer has a record that binds
            forged['designs'][0]['selected'] = {}
        read = SavedGraphProject.from_dict(rehash(forged))
        target = 'ca' if name == 'extra' else 'cr'
        state = states(read, 'a')[target]
        assert state[0] != 'current', name
        assert len(read.design('a')['records']) == 4  # history is kept
    assert states(other, 'a')['cr'] == ('current', None, 'run:cr')


def test_a_record_for_another_definition_is_history_until_the_definition_returns():
    saved = ran().select_record('a', 'a', 'run:a').select_record('a', 'cr', 'run:cr')
    edited = saved.update_node('a', text(lumped(20.)))
    # Selections are cleared, records stay.
    assert edited.current_record('a', 'a') is None and edited.current_record('a', 'cr') is None
    assert [w['record']['run_id'] for w in edited.design('a')['records']] == ['run:a', 'run:cr', 'run:ca']
    assert edited.results('a') == ()
    assert states(edited, 'a') == {'a': ('stale', 'definition-changed', None),
                                   'cr': ('stale', 'upstream-not-current', None),
                                   'ca': ('stale', 'definition-changed', None)}
    with pytest.raises(ValueError, match='does not match its current definition'):
        edited.select_record('a', 'a', 'run:a')
    # A late response for the old definition can still be kept, and cannot be selected.
    old = saved.prepare('a', 'a')
    late = SavedExecutionRecord(old, old.run(), run_id='run:late', artifacts=ENGINE)
    assert len(edited.attach_record('a', 'a', late).design('a')['records']) == 4
    with pytest.raises(ValueError, match='does not match its current definition'):
        edited.attach_record('a', 'a', late, select=True)
    # Undo: the old records are current again; nothing is selected automatically.
    undone = edited.update_node('a', text(lumped(10.)))
    assert states(undone, 'a') == states(saved, 'a')
    assert undone.current_record('a', 'a') is None
    assert undone.select_record('a', 'a', 'run:a').current_record('a', 'a').run_id == 'run:a'
    # A formatting-only edit keeps selections.
    respaced = saved.update_node('a', json.dumps(lumped(10.), indent=2), label='같은 문서')
    assert respaced.current_record('a', 'a').run_id == 'run:a' and respaced.node('a')['label'] == '같은 문서'
    assert respaced.current_record('a', 'cr').run_id == 'run:cr'
    # Controls are part of the request: changing them is a semantic edit.
    assert saved.update_node('a', text(lumped(10.)), controls=dict(max_evaluations=64)).current_record('a', 'a') is None


def test_selection_is_explicit_and_the_selected_result_is_the_one_passed_on():
    saved = ran()
    assert all(saved.current_record('a', n) is None for n in saved.node_ids)  # never the latest
    saved = run(saved, 'a', 'a', 'run:a2', execution=tamper(.999))
    # Without a selection the latest matching upstream run is the current one, so the consumer is stale.
    assert states(saved, 'a')['a'] == ('current', None, 'run:a2')
    assert states(saved, 'a')['cr'] == ('stale', 'upstream-result-changed', None)
    # Selecting the first upstream run passes that one on: the consumer run with it is current again.
    chosen = saved.select_record('a', 'a', 'run:a')
    assert chosen.current_record('a', 'a').run_id == 'run:a'
    assert states(chosen, 'a') == {'a': ('current', None, 'run:a'), 'cr': ('current', None, 'run:cr'),
                                   'ca': ('current', None, 'run:ca')}
    # The plan follows: nothing to run with the selection, the consumer to run without it.
    assert chosen.plan('a', ['cr', 'ca'], artifacts=ENGINE) == ()
    assert saved.plan('a', ['cr', 'ca'], artifacts=ENGINE) == ('cr',)
    assert states(chosen.select_record('a', 'a', None), 'a') == states(saved, 'a')
    # A design may select a record kept in another design; selections are per design and per node.
    both = chosen.add_design('b', 'same')
    assert both.current_record('b', 'a') is None and states(both, 'b')['a'] == ('current', None, 'run:a2')
    both = both.select_record('b', 'cr', 'run:cr')
    assert both.current_record('b', 'cr').dumps() == both.find_record('run:cr')[2].dumps()
    assert SavedGraphProject.loads(both.dumps()).design('b')['selected'] == {'cr': 'run:cr'}
    with pytest.raises(ValueError, match='does not identify a record of that node'):
        both.select_record('b', 'ca', 'run:cr')
    with pytest.raises(ValueError, match='selected must map'):
        both.select_record('b', 'ca', 'not a run id')
    # Removing the selected upstream run clears the selections that needed it, here and downstream.
    removed = both.remove_record('a', 'run:a')
    assert removed.current_record('a', 'a') is None and removed.current_record('b', 'cr') is None
    # The consumer's record names a run that is gone, so it no longer binds: no bound result has the definition.
    assert states(removed, 'a')['cr'] == ('stale', 'definition-changed', None)
    with pytest.raises(ValueError, match='run_id is not in this design'):
        both.remove_record('b', 'run:a')


def test_a_consumer_record_that_does_not_bind_is_kept_as_history():
    saved = run(project(), 'a', 'a', 'run:a')
    request = saved.prepare('a', 'cr', artifacts=ENGINE)
    record = SavedExecutionRecord(request, request.run(), run_id='run:cr', artifacts=ENGINE)
    # Under another engine declaration no upstream is current, so the consumed runs are unknown.
    late = saved.attach_record('a', 'cr', record, artifacts=OTHER_ENGINE)
    assert late.design('a')['records'][1]['consumed'] == []
    assert states(late, 'a')['cr'] == ('stale', 'definition-changed', None)
    with pytest.raises(ValueError, match='does not match its current definition'):
        saved.attach_record('a', 'cr', record, artifacts=OTHER_ENGINE, select=True)
    assert states(saved.attach_record('a', 'cr', record), 'a')['cr'] == ('current', None, 'run:cr')
    with pytest.raises(ValueError, match='pass the bound results and the current artifacts'):
        saved.prepare('a', 'cr')
    with pytest.raises(ValueError, match='artifacts must contain'):
        saved.attach_record('a', 'cr', record, artifacts=[])


def test_node_and_design_edits():
    saved = ran().add_design('b', '부하 75 Ω', overrides={'cr': text(consumer(load=75))})
    with pytest.raises(ValueError, match='references unknown node'):
        saved.remove_node('a')
    without = saved.remove_node('cr')
    assert without.node_ids == ('a', 'ca') and without.design('b')['overrides'] == {}
    assert [w['node_id'] for w in without.design('a')['records']] == ['a', 'ca']
    added = without.add_node('cr2', '새 소비자', text(consumer()), controls=dict(max_evaluations=32))
    assert added.node('cr2')['controls'] == dict(max_input_bytes=262144, max_evaluations=32, diagnostics=[])
    assert states(added, 'a')['cr2'][0] == 'none'
    with pytest.raises(ValueError, match='node IDs must be valid and unique'):
        added.add_node('a', 'again', text(lumped(1.)))
    copied = saved.duplicate_design('b', 'c', '복사')
    assert copied.design('c') == dict(design_id='c', label='복사', overrides=saved.design('b')['overrides'],
                                      records=[], selected={})
    assert copied.graph('c') is copied.graph('b')
    moved = copied.set_override('c', 'cr', text(consumer(load=100)), controls=dict(max_evaluations=16))
    assert moved.definition('c', 'cr')['controls']['max_evaluations'] == 16
    assert moved.definition('b', 'cr')['source_text'] == text(consumer(load=75))
    for call in (lambda: saved.node('zz'), lambda: saved.design('zz'), lambda: saved.prepare('zz', 'a'),
                 lambda: saved.status('zz', artifacts=ENGINE), lambda: saved.find_record('run:zz'),
                 lambda: saved.set_override('b', 'zz', text(lumped(1.)))):
        with pytest.raises(ValueError, match='is not in this project'):
            call()
    with pytest.raises(ValueError, match='record must be a SavedExecutionRecord'):
        saved.attach_record('a', 'a', saved.find_record('run:a')[2].to_dict())


def test_graph_additions_change_no_identity():
    """Original texts and a cache shared between graphs give the stage-0 documents, hashes and requests."""
    documents = {'a': lumped(10.), 'cr': consumer(), 'ca': nested()}
    plain = ProjectGraph(documents)
    texts = {n: json.dumps(d, indent=3) for n, d in documents.items()}
    shared = {}
    first = ProjectGraph(documents, source_texts=texts, shared=shared)
    second = ProjectGraph(dict(documents, cr=consumer(load=75)), source_texts=dict(texts, cr=text(consumer(load=75))),
                          shared=shared)
    for graph in (first, second):
        for n in ('a', 'ca'):
            assert graph.definition_sha256(n) == plain.definition_sha256(n)
            assert graph.resolve(n) == plain.resolve(n)
            assert graph.request(n).to_dict() == plain.request(n).to_dict()
            assert graph.input_sha256(n) == plain.request(n).input_sha256
    assert first.request('a').source_text == texts['a'] and plain.request('a').source_text != texts['a']
    assert second.request('a') is first.request('a')  # read once for both graphs
    assert first.consumed_nodes('cr') == ('a',) and first.consumed_nodes('ca') == ()
    request = plain.request('a')
    bound = [g.bind('a', SavedExecutionRecord(request, request.run(), run_id='run:a', artifacts=ENGINE))
             for g in (plain, first)]
    assert first.request('cr', bound[1:], artifacts=ENGINE).to_dict() == \
        plain.request('cr', bound[:1], artifacts=ENGINE).to_dict()
    assert first.definition_sha256('cr', bound[1:], artifacts=ENGINE) == \
        plain.definition_sha256('cr', bound[:1], artifacts=ENGINE)
    with pytest.raises(ValueError, match='source_texts must map existing node IDs'):
        ProjectGraph(documents, source_texts={'zz': texts['a']})
    with pytest.raises(ValueError, match='node a: source text is not the text of its document'):
        ProjectGraph(documents, source_texts={'a': text(lumped(11.))})
    with pytest.raises(ValueError, match='node a: source text must be JSON text'):
        ProjectGraph(documents, source_texts={'a': documents['a']})
    with pytest.raises(ValueError, match='node a: source text of .* bytes exceeds its max_input_bytes'):
        ProjectGraph(documents, source_texts=texts, controls={'a': dict(max_input_bytes=100)})
    with pytest.raises(ValueError, match='shared must be a mutable mapping'):
        ProjectGraph(documents, shared=())


# -- sipi.project/1 -------------------------------------------------------------

def request1(resistance=10, **controls):
    return SavedExecutionRequest(LumpedNetworkDocument([0, 1e9], resistance=resistance,
                                                       port_names=('입력', '출력')).dumps(), **controls)


def project1():
    """Four designs: a baseline, a copy, other controls and another input; history and selections."""
    a, c, d = request1(10), request1(10, max_evaluations=64), request1(20)
    record = lambda req, run_id: SavedExecutionRecord(req, req.run(), run_id=run_id, artifacts=ENGINE)
    saved = SavedProject(a, project_id='project:1', design_id='a', title='선로 비교', label='기준')
    saved = saved.attach_record('a', record(a, 'run:a1')).attach_record('a', record(a, 'run:a2'), select=True)
    saved = saved.duplicate_design('a', 'b', '복사').add_design('c', '예산 64', c).add_design('d', '20 Ω', d)
    saved = saved.attach_record('c', record(c, 'run:c'), select=True)
    saved = saved.attach_record('d', record(a, 'run:late'))  # a late response for another request: history only
    return saved.attach_record('d', record(d, 'run:d'), select=True)


def back_to_version_1(upgraded, node_id='main'):
    """Every field of the version-1 project, read back from the upgraded one."""
    data = upgraded.to_dict()
    designs = []
    for design in data['designs']:
        own = upgraded.definition(design['design_id'], node_id)
        designs.append(dict(design_id=design['design_id'], label=design['label'], source_text=own['source_text'],
                            controls=own['controls'], records=[w['record'] for w in design['records']],
                            selected_run_id=design['selected'].get(node_id)))
    return rehash(dict(schema='sipi.project/1', project_id=data['project_id'], title=data['title'],
                       designs=designs))


PROJECT_1_SHA256 = '035b63c002cc32c09b2f2b6d009e1e2497e80bc38c68fe94bbdffdbaa1cf36aa'


def test_upgrading_version_1_loses_nothing_and_keeps_every_request_id():
    original = project1()
    before = original.dumps()
    upgraded = upgrade_project(original)
    assert original.dumps() == before  # the original snapshot is untouched
    data = upgraded.to_dict()
    assert data['schema'] == 'sipi.project/2' and [n['node_id'] for n in data['nodes']] == ['main']
    assert [sorted(d['overrides']) for d in data['designs']] == [[], [], ['main'], ['main']]
    # Losslessness: the version-1 bytes and checksum are rebuilt from the version-2 project alone.
    rebuilt = back_to_version_1(SavedGraphProject.loads(upgraded.dumps()))
    assert SavedProject.from_dict(rebuilt).dumps() == before
    assert rebuilt['content_sha256'] == original.to_dict()['content_sha256']
    for design_id in original.design_ids:
        assert upgraded.prepare(design_id, 'main').to_dict() == original.prepare(design_id).to_dict()
        assert upgraded.prepare(design_id, 'main').source_text == original.design(design_id)['source_text']
        selected = original.current_record(design_id)
        current = upgraded.current_record(design_id, 'main')
        assert (current is None) == (selected is None)
        if selected is not None:
            assert current.dumps() == selected.dumps()
    # Selected version-1 results are current; identical designs now share them.
    assert states(upgraded, 'a')['main'] == ('current', None, 'run:a2')
    assert states(upgraded, 'c')['main'] == ('current', None, 'run:c')
    assert states(upgraded, 'd')['main'] == ('current', None, 'run:d')
    assert upgraded.current_record('b', 'main') is None and states(upgraded, 'b')['main'][0] == 'current'
    assert upgraded.find_record('run:late')[0] == 'd'
    named = upgrade_project(original, node_id='line', node_label='선로')
    assert named.node('line')['label'] == '선로' and back_to_version_1(named, 'line') == rebuilt
    # The byte limit of the original is kept. Version 2 wraps each record, so a project at its limit can need more.
    one = request1(10)
    single = SavedProject(one, project_id='project:1', design_id='a', title='선로', label='기준').attach_record(
        'a', SavedExecutionRecord(one, one.run(), run_id='run:1', artifacts=ENGINE))
    tight = SavedProject.loads(single.dumps(), max_project_bytes=len(single.dumps().encode()))
    with pytest.raises(ValueError, match='exceeds max_project_bytes'):
        upgrade_project(tight)
    roomy = upgrade_project(tight, max_project_bytes=len(single.dumps().encode()) + 1024)
    assert roomy.dumps() == upgrade_project(single).dumps()
    assert roomy._max_project_bytes == len(single.dumps().encode()) + 1024
    assert upgraded._max_project_bytes == original._max_project_bytes


def test_versions_are_never_converted_implicitly():
    original = project1()
    upgraded = upgrade_project(original)
    with pytest.raises(ValueError, match='convert it explicitly with upgrade_project'):
        SavedGraphProject.loads(original.dumps())
    with pytest.raises(ValueError, match='convert it explicitly with upgrade_project'):
        SavedGraphProject.from_dict(original.to_dict())
    with pytest.raises(ValueError):
        SavedProject.loads(upgraded.dumps())
    relabelled = upgraded.to_dict()
    relabelled['schema'] = 'sipi.project/1'
    with pytest.raises(ValueError, match='missing or unknown fields'):
        SavedProject.from_dict(rehash(relabelled))
    for bad in (original.to_dict(), original.dumps(), upgraded):
        with pytest.raises(ValueError, match='must be a SavedProject'):
            upgrade_project(bad)


def test_version_1_bytes_and_reader_are_unchanged():
    """Pinned before this stage: the version-1 writer gives the same bytes and its reader the same answers."""
    original = project1()
    assert hashlib.sha256(original.dumps().encode('utf-8')).hexdigest() == PROJECT_1_SHA256
    data = original.to_dict()
    assert set(data) == {'schema', 'project_id', 'title', 'designs', 'content_sha256'}
    assert set(data['designs'][0]) == {'design_id', 'label', 'source_text', 'controls', 'records', 'selected_run_id'}
    reopened = SavedProject.loads(original.dumps())
    assert reopened.dumps() == original.dumps() and reopened.design_ids == ('a', 'b', 'c', 'd')
    assert reopened.current_record('a').run_id == 'run:a2' and reopened.current_record('b') is None


def failed(request):
    """A receipt of a failed execution of the request (as a host would record a refused solve)."""
    receipt = request.run()
    receipt['execution'] = dict(receipt['execution'], status='failed', result=None,
                                error=dict(type='ValueError', message='synthetic failure'))
    return receipt


def test_failed_run_is_kept_but_not_current():
    saved = run(project(), 'a', 'a', 'run:a-failed', execution=failed)
    status = saved.status('a', artifacts=ENGINE)
    assert (status['a'].state, status['a'].reason, status['a'].run_id) == ('stale', 'run-not-complete', None)
    assert status['a'].definition_sha256 == saved.definition_sha256('a', 'a')
    assert status['cr'].state == 'none' and status['cr'].definition_sha256 is None
    # Both the node and its consumer are planned; nothing tries to pass the failure on.
    assert saved.plan('a', ['cr'], artifacts=ENGINE) == ('a', 'cr')
    # The record stays in the history and survives a round trip byte for byte.
    restored = SavedGraphProject.loads(saved.dumps())
    assert restored.dumps() == saved.dumps()
    assert restored.find_record('run:a-failed')[1] == 'a'
    assert restored.status('a', artifacts=ENGINE)['a'].reason == 'run-not-complete'
    # A later complete run is current, and the consumer can run on it.
    saved = run(restored, 'a', 'a', 'run:a-ok')
    assert saved.status('a', artifacts=ENGINE)['a'].run_id == 'run:a-ok'
    assert saved.plan('a', ['cr'], artifacts=ENGINE) == ('cr',)
    saved = run(saved, 'a', 'cr', 'run:cr')
    assert {n: s.state for n, s in saved.status('a', artifacts=ENGINE).items()} == dict(
        a='current', cr='current', ca='none')


def test_failure_after_success_keeps_the_success_current():
    saved = run(project(), 'a', 'a', 'run:a-ok')
    saved = run(saved, 'a', 'a', 'run:a-failed', execution=failed)
    assert saved.status('a', artifacts=ENGINE)['a'].run_id == 'run:a-ok'
    assert saved.plan('a', ['a'], artifacts=ENGINE) == ()


def test_selected_failed_run_leaves_the_node_stale():
    saved = run(project(), 'a', 'a', 'run:a-ok')
    saved = run(saved, 'a', 'a', 'run:a-failed', execution=failed, select=True)
    assert saved.current_record('a', 'a').run_id == 'run:a-failed'  # the explicit selection is kept
    status = saved.status('a', artifacts=ENGINE)['a']
    assert (status.state, status.reason) == ('stale', 'run-not-complete')
    assert SavedGraphProject.loads(saved.dumps()).current_record('a', 'a').run_id == 'run:a-failed'


def test_incomplete_run_is_not_current():
    def incomplete(request):
        receipt = request.run()
        receipt['execution'] = dict(receipt['execution'], status='incomplete')
        return receipt
    saved = run(project(), 'a', 'a', 'run:a-incomplete', execution=incomplete)
    status = saved.status('a', artifacts=ENGINE)['a']
    assert (status.state, status.reason) == ('stale', 'run-not-complete')
    assert saved.plan('a', ['a'], artifacts=ENGINE) == ('a',)


def _full_edit(self, design_id=None):
    """The reference edit: the whole project as data, every record validated again."""
    data = self.to_dict()
    return data if design_id is None else (data, data['designs'][self._index(design_id)])


def _full_replace(self, data, *, repair=False, added=None):
    for design in data['designs']:
        for wrapper in design['records']:
            if 'schema' not in wrapper['record']:  # attached in this edit
                wrapper['record'] = added[wrapper['record']['run_id']][0].to_dict()
    data['content_sha256'] = rehash(data)['content_sha256']
    result = type(self).__new__(type(self))
    result._assign(data, self._max_project_bytes, self._cache, repair, copy=False)
    return result


@pytest.mark.parametrize('seed', range(4))
def test_incremental_edits_match_full_validation(seed, monkeypatch):
    """Random edit sequences: edits that carry stored records over give the bytes, checksum,
    request IDs, statuses and refusals of edits that parse and validate the whole project."""
    import random
    rng = random.Random(seed)
    incremental = project()
    reference = incremental
    runs, accepted, refused = 0, set(), set()

    def both(edit):
        outcome = []
        for mode in ('incremental', 'reference'):
            target = incremental if mode == 'incremental' else reference
            with monkeypatch.context() as patch:
                if mode == 'reference':
                    patch.setattr(SavedGraphProject, '_edit', _full_edit)
                    patch.setattr(SavedGraphProject, '_replace', _full_replace)
                try:
                    outcome.append(edit(target))
                except ValueError as error:
                    outcome.append(('refused', str(error)))
        a, b = outcome
        if isinstance(a, tuple):
            assert a == b
            refused.add(kind)
            return incremental, reference
        assert not isinstance(b, tuple), b
        assert a.dumps() == b.dumps()
        accepted.add(kind)
        return a, b

    for step in range(40):
        designs, nodes = incremental.design_ids, incremental.node_ids
        design, other = rng.choice(designs), rng.choice(designs + ('missing',))
        node_id = rng.choice(nodes + ('missing',))
        kind = rng.choice(['attach', 'attach', 'select', 'add_design', 'duplicate', 'remove_design', 'override',
                           'clear', 'update', 'add_node', 'remove_node', 'remove_record'])
        if kind == 'attach' and node_id in nodes:
            try:
                request = incremental.prepare(design, node_id, artifacts=ENGINE)
            except ValueError:  # no current upstream result
                continue
            runs += 1
            record = SavedExecutionRecord(request, request.run(), run_id=f'run:{seed}:{runs}', artifacts=ENGINE)
            select = rng.random() < 0.5
            edit = lambda p: p.attach_record(design, node_id, record, select=select)
        elif kind == 'select':
            pool = [w['record']['run_id'] for d in designs for w in incremental.design(d)['records']]
            run_id = rng.choice(pool + [None, 'run:none'])
            edit = lambda p: p.select_record(design, node_id, run_id)
        elif kind == 'add_design':
            edit = lambda p: p.add_design(f'd{step}', f'설계 {step}', overrides={'a': text(lumped(5. + step))})
        elif kind == 'duplicate':
            edit = lambda p: p.duplicate_design(other, f'c{step}', 'copy')
        elif kind == 'remove_design':
            edit = lambda p: p.remove_design(other)
        elif kind == 'override':
            edit = lambda p: p.set_override(design, node_id, text(lumped(20. + step)) if node_id == 'a'
                                            else text(consumer(load=60 + step)))
        elif kind == 'clear':
            edit = lambda p: p.clear_override(design, node_id)
        elif kind == 'update':
            edit = lambda p: p.update_node(node_id, text(lumped(30. + step)) if node_id == 'a'
                                           else text(consumer(load=70 + step)))
        elif kind == 'add_node':
            edit = lambda p: p.add_node(f'n{step}', 'extra', text(lumped(40. + step)))
        elif kind == 'remove_node':
            edit = lambda p: p.remove_node(node_id)
        elif kind == 'remove_record':
            pool = [w['record']['run_id'] for w in incremental.design(design)['records']]
            chosen = rng.choice(pool + ['run:none'])
            edit = lambda p: p.remove_record(design, chosen)
        else:  # an attach to a missing node
            continue
        incremental, reference = both(edit)
        # The full readers accept the result as it is.
        assert SavedGraphProject.from_dict(incremental.to_dict()).dumps() == incremental.dumps()
        for d in incremental.design_ids:
            assert states(incremental, d) == states(SavedGraphProject.loads(incremental.dumps()), d)
    assert runs > 0 and {'attach', 'select'} <= accepted and refused, (accepted, refused)


def test_a_consumer_without_an_upstream_result_is_refused_with_a_public_error():
    saved = project()
    graph = saved.graph('a')
    calls = {'prepare': lambda: saved.prepare('a', 'cr', artifacts=ENGINE),
             'resolve': lambda: graph.resolve('cr', artifacts=ENGINE),
             'request': lambda: graph.request('cr', artifacts=ENGINE),
             'input_sha256': lambda: graph.input_sha256('cr', artifacts=ENGINE)}
    for name, call in calls.items():
        with pytest.raises(ValueError, match='node cr: upstream a has no current result') as raised:
            call()
        assert type(raised.value) is ValueError, name
    # Nothing else changes: the definition hash is still unknown and the plan runs the upstream first.
    assert saved.definition_sha256('a', 'cr', artifacts=ENGINE) is None
    assert saved.plan('a', ['cr'], artifacts=ENGINE) == ('a', 'cr')
    saved = run(saved, 'a', 'a', 'run:a')
    assert saved.prepare('a', 'cr', artifacts=ENGINE).request_id == saved.graph('a').request(
        'cr', saved.results('a'), artifacts=ENGINE).request_id
