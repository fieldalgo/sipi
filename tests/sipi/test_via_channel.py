# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Vias as network sources in sipi.network-assembly/4, the only container that admits them."""
import json

import numpy as np
import pytest
from sipi import (CrossSectionDocument, DifferentialViaDocument, NetworkAssemblyDocument, ViaDocument,
                  cascade_networks, connect_networks)
from sipi.circuit_document import CircuitDocument
from sipi.crosssection import CrossSection
from sipi.default_line import DefaultPanelTransmissionLineDocument as Line8
from sipi.execution import execute_saved, normalize_saved, saved_schemas
from sipi.network_document import NetworkTransformDocument
from sipi.templates import coupled_microstrip, microstrip
from sipi.via import Via

from test_via import four_layer
from test_via_pair import pair

F = [0., 5e8, 1e9, 2e9]
MESH = dict(edge_size=10e-6, far_size=.2e-3, grade=.1)


def line(section, length=.01):
    doc = Line8(CrossSectionDocument(section, mesh=MESH), F, materials={}, conductor={'kind': 'perfect'},
                length=length, current_method='volume-p1')
    return dict(kind='transmission-line', document=doc.to_dict())


def single_line(length=.01):
    return line(microstrip(width=.3e-3, substrate_height=.2e-3, eps_r=4.), length)


def pair_line(length=.01):
    return line(coupled_microstrip(width=.2e-3, gap=.2e-3, substrate_height=.2e-3, eps_r=4.), length)


def via_input(doc):
    return dict(kind='via', document=doc.to_dict())


def channel(schema='sipi.network-assembly/4', via=None):
    via = via or ViaDocument(four_layer(), F)
    return NetworkAssemblyDocument(single_line(), schema=schema, connections=[
        dict(network=via_input(via), ports=[['far:signal', 'entry']]),
        dict(network=single_line(.02), ports=[['exit', 'near:signal']])])


def differential(schema='sipi.network-assembly/4'):
    via = DifferentialViaDocument(pair(), F)
    return NetworkAssemblyDocument(pair_line(), schema=schema, connections=[
        dict(network=via_input(via), ports=[['far:positive', 'entry_p'], ['far:negative', 'entry_n']]),
        dict(network=pair_line(.02), ports=[['exit_p', 'near:positive'], ['exit_n', 'near:negative']])])


def no_fields(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('parsing reached a field solve')
    monkeypatch.setattr(CrossSection, 'mesh', forbidden)
    monkeypatch.setattr(Via, '_solve', forbidden)


@pytest.fixture(scope='module')
def single():
    doc = channel()
    return doc, doc.analyze()


def test_registered_and_normalized_without_solving(monkeypatch):
    no_fields(monkeypatch)
    assert {'sipi.network-assembly/4', 'sipi.via/1', 'sipi.differential-via/1'} <= set(saved_schemas())
    for doc in (channel(), differential(), ViaDocument(four_layer(), F), DifferentialViaDocument(pair(), F)):
        text = doc.dumps()
        assert normalize_saved(text) == text
        assert type(doc).loads(text).dumps() == text
    # The nested via document is stored canonically (resolved mesh refinement).
    raw = ViaDocument(four_layer(), F).to_dict()
    sparse = {k: v for k, v in raw.items() if k != 'mesh'}
    stored = NetworkAssemblyDocument(single_line(), schema='sipi.network-assembly/4', connections=[
        dict(network=dict(kind='via', document=sparse), ports=[['far:signal', 'entry']])])
    assert stored.to_dict()['connections'][0]['network']['document'] == raw
    assert stored.port_names == ('near:signal', 'exit')
    assert list(stored.z_ref) == [50., 50.]


def test_older_and_other_containers_refuse_vias(monkeypatch):
    no_fields(monkeypatch)
    for schema in ('sipi.network-assembly/1', 'sipi.network-assembly/2', 'sipi.network-assembly/3'):
        with pytest.raises(ValueError, match='nested via/1 requires network-assembly/4'):
            NetworkAssemblyDocument(dict(kind='rlgc', frequency_hz=F, R=[[0]], L=[[2.5e-7]], G=[[0]], C=[[1e-10]],
                                         length_m=.01, reference_ohms=50, names=['signal']), schema=schema,
                                    connections=[dict(network=via_input(ViaDocument(four_layer(), F)),
                                                      ports=[['far:signal', 'entry']])])
    # Version 1 already stops at the nested transmission-line/8; version 3
    # admits the lines (and /10) and stops at the via.
    text = channel().dumps().replace('sipi.network-assembly/4', 'sipi.network-assembly/3')
    with pytest.raises(ValueError, match='nested via/1 requires network-assembly/4'):
        normalize_saved(text)
    nested = dict(kind='network-assembly', document=channel().to_dict())
    with pytest.raises(ValueError, match='nested network-assembly/4 requires network-assembly/4'):
        CircuitDocument(nested, schema='sipi.circuit/2', excitation=dict(kind='sources', voltages={'near:signal': 1}),
                        terminations={})
    with pytest.raises(ValueError, match='nested via/1 requires network-assembly/4'):
        CircuitDocument(via_input(ViaDocument(four_layer(), F)), schema='sipi.circuit/2',
                        excitation=dict(kind='sources', voltages={'entry': 1}), terminations={})
    with pytest.raises(ValueError):
        NetworkTransformDocument(via_input(ViaDocument(four_layer(), F)),
                                 operations=[dict(kind='renormalize', reference_ohms=75)],
                                 schema='sipi.network-transforms/3')


def test_frequency_above_f_max_is_refused_with_the_via_reason(monkeypatch):
    no_fields(monkeypatch)
    f_max, _ = four_layer().frequency_limit()
    data = channel().to_dict()
    for component in [data['network']]+[step['network'] for step in data['connections']]:
        component['document']['frequency_hz'][-1] = 1.01*f_max
    with pytest.raises(ValueError, match=r"exceeds this via model's f_max .*return_loop"):
        NetworkAssemblyDocument.from_dict(data)
    with pytest.raises(ValueError, match="f_max"):
        normalize_saved(json.dumps(data))


@pytest.mark.parametrize('edit,message', [
    (lambda via: via.update(extra=1), 'unknown fields'),
    (lambda via: via.update(schema='sipi.lumped-network/1'), 'sipi.via/1 or sipi.differential-via/1'),
    (lambda via: via.pop('pitch', None) or via.update(schema='sipi.differential-via/1'), 'missing'),
    (lambda via: via['ground_vias'].update(count=2), 'plane-pair cavity'),
], ids=['extra', 'schema', 'pitch', 'cavity'])
def test_nested_via_documents_are_strict(monkeypatch, edit, message):
    no_fields(monkeypatch)
    data = channel().to_dict()
    edit(data['connections'][0]['network']['document'])
    with pytest.raises(ValueError, match=message):
        NetworkAssemblyDocument.from_dict(data)
    data = channel().to_dict()
    data['connections'][0]['network']['extra'] = 1
    with pytest.raises(ValueError, match='unknown fields'):
        NetworkAssemblyDocument.from_dict(data)


def test_container_runs_the_same_via_and_lines_bit_for_bit(single):
    doc, result = single
    via = ViaDocument(four_layer(), F).analyze()
    first, _, second = result.source_networks
    assert np.array_equal(result.source_networks[1].s, via.network.s)
    assert result.source_networks[1].port_names == ('entry', 'exit')
    assert result.extractions[1].record() == via.record()
    direct = connect_networks(connect_networks(first, via.network, [('far:signal', 'entry')]), second,
                              [('exit', 'near:signal')])
    assert np.array_equal(result.network.s, direct.s)
    assert result.network.port_names == ('near:signal', 'far:signal')
    assert np.array_equal(result.network.z_ref, [50., 50.])
    # Port order near-then-far, so the same channel is also a plain cascade.
    cascade = cascade_networks(cascade_networks(first, via.network), second)
    assert np.max(abs(cascade.s-result.network.s)) < 1e-12
    out = execute_saved(doc.dumps())['result']
    assert out['network']['port_names'] == ['near:signal', 'far:signal']
    assert np.array_equal(np.array(out['network']['s']['real'])+1j*np.array(out['network']['s']['imag']),
                          result.network.s)


def test_single_channel_s21_and_reflection(single):
    _, result = single
    s = result.network.s
    s21, s11 = abs(s[:, 1, 0]), abs(s[:, 0, 0])
    print('channel |S21|', s21, '|S11|', s11)
    assert s21[0] == pytest.approx(1, abs=1e-12) and s11[0] < 1e-12
    gram = np.einsum('fji,fjk->fik', s.conj(), s)
    assert np.max(abs(gram-np.eye(2))) < 1e-9          # lossless lines and via
    assert np.all(s11[1:] > 0) and np.all(s21 <= 1+1e-12)


def test_differential_channel_runs_the_pair_and_has_no_mode_conversion():
    doc = differential()
    result = doc.analyze()
    pair_result = DifferentialViaDocument(pair(), F).analyze()
    assert np.array_equal(result.source_networks[1].s, pair_result.network.s)
    assert result.network.port_names == ('near:positive', 'near:negative', 'far:positive', 'far:negative')
    mixed = result.network.mixed_mode()
    sdd21, scd21 = abs(mixed.s[:, 1, 0]), abs(mixed.s[:, 3, 0])
    print('differential channel |Sdd21|', sdd21, '|Scd21|', scd21)
    assert sdd21[0] == pytest.approx(1, abs=1e-12)
    # The via adds no mode conversion; the residual comes from the coupled
    # line extractions' mesh asymmetry (the lines alone give the same order).
    via_mixed = pair_result.network.mixed_mode().s
    assert np.max(abs(via_mixed[:, 2:, :2])) < 1e-12
    first, _, second = result.source_networks
    lines = cascade_networks(first, second).mixed_mode().s
    print('lines alone |Scd21|', abs(lines[:, 3, 0]))
    assert np.max(scd21) < 1e-3 and np.max(abs(lines[:, 3, 0])) > 0
