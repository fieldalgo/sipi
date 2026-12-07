# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Containers that admit transmission-line/10, then /11 and /12, by new versions only.

circuit/3, network-assembly/3, network-transforms/4, network-band/3 and
line-length-design/4 admit everything their predecessors admit plus a nested
transmission-line/10 (and the new assembly/transforms versions). Earlier
versions keep refusing them, so their accepted documents are unchanged. A
wrapped per-face line gives the same network, bit for bit, as the line alone.

circuit/5, network-assembly/6, network-transforms/6, network-band/5 and
line-length-design/5 do the same for transmission-line/11 (per-face metals on
a microstrip): each is its newest predecessor plus /11 and the new nested
assembly and transforms versions.

circuit/6, network-assembly/7, network-transforms/7, network-band/6 and
line-length-design/6 do the same for transmission-line/12 (per-face metals on
a microstrip with corner-power face panels by default).
"""
import json

import numpy as np
import pytest

from sipi.assembly_document import NetworkAssemblyDocument
from sipi.band import NetworkBandDocument
from sipi.circuit_document import CircuitDocument
from sipi.connection import connect_networks
from sipi.crosssection import CrossSection
from sipi.execution import execute_saved, normalize_saved, saved_schemas
from sipi.length_design import LineLengthDesignDocument
from sipi.network_document import NetworkTransformDocument
from sipi.termination import terminate_network

from test_default_line_faces import ELEVEN, F, ROUGH, faces, line, micro_faces, micro_line

NEAR, FAR = 'near:signal', 'far:signal'
RLGC = dict(kind='rlgc', frequency_hz=[0, 1e6, 1e9], R=[[10]], L=[[400e-9]], G=[[0]], C=[[100e-12]],
            length_m=1, reference_ohms=50, names=['signal'])
LIMITS = [dict(name='loss', input_port=NEAR, output_port=FAR, frequency_hz=list(F), minimum=.5, maximum=None)]
NEW = ('sipi.circuit/3', 'sipi.network-assembly/3', 'sipi.network-transforms/4', 'sipi.network-band/3',
       'sipi.line-length-design/4')


def per_face(**changes):
    """A per-face stripline, panel by default, as saved and as written sparsely."""
    doc = line(faces(top=ROUGH))
    raw = doc.to_dict()
    sparse = {k: v for k, v in raw.items() if k not in ('current_method', 'panel')}
    return doc, raw, dict(kind='transmission-line', document=dict(sparse, **changes))


def circuit(network, schema='sipi.circuit/3'):
    return CircuitDocument(network, schema=schema, excitation=dict(kind='sources', voltages={NEAR: 1}),
                           terminations={FAR: 100})


def assembly(network, schema='sipi.network-assembly/3'):
    return NetworkAssemblyDocument(network, schema=schema, connections=[dict(network=network, ports=[[FAR, NEAR]])])


def transforms(network, schema='sipi.network-transforms/4'):
    return NetworkTransformDocument(network, schema=schema, operations=[dict(kind='renormalize', reference_ohms=75)])


def band(network, schema='sipi.network-band/3'):
    return NetworkBandDocument(network, limits=LIMITS, schema=schema)


def design(network, schema='sipi.line-length-design/4'):
    return LineLengthDesignDocument(network, bounds=[0, 10], limits=LIMITS, schema=schema)


@pytest.fixture
def no_fields(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('validation solved fields'))


def test_new_versions_admit_line10_and_write_its_defaults_without_solving(no_fields):
    assert set(NEW) <= set(saved_schemas())
    _, raw, network = per_face()
    _, _, zero = per_face(length_m=0.)
    saved = [circuit(network), assembly(network), transforms(network), band(network), design(zero),
             transforms(dict(kind='network-assembly', document=assembly(network).to_dict())),
             circuit(dict(kind='network-transform', document=transforms(network).to_dict())),
             band(dict(kind='network-assembly', document=assembly(network).to_dict()))]
    for doc in saved:
        text = doc.dumps()
        assert normalize_saved(text) == text and type(doc).loads(text).dumps() == text
        assert json.loads(text)['schema'] in NEW
        assert raw['schema'] == 'sipi.transmission-line/10' and raw['current_method'] == 'panel'
        assert json.dumps(raw, sort_keys=True)[1:-1] in json.dumps(json.loads(text), sort_keys=True) or \
            json.dumps(dict(raw, length_m=0.), sort_keys=True)[1:-1] in json.dumps(json.loads(text), sort_keys=True)


@pytest.mark.parametrize('make,old', [
    (circuit, ('sipi.circuit/1', 'sipi.circuit/2')),
    (assembly, ('sipi.network-assembly/1', 'sipi.network-assembly/2')),
    (transforms, ('sipi.network-transforms/1', 'sipi.network-transforms/2', 'sipi.network-transforms/3')),
    (band, ('sipi.network-band/1', 'sipi.network-band/2')),
    (design, ('sipi.line-length-design/2', 'sipi.line-length-design/3')),
], ids=['circuit', 'assembly', 'transforms', 'band', 'length'])
def test_earlier_versions_keep_refusing_line10(no_fields, make, old):
    _, _, network = per_face(length_m=0.) if make is design else per_face()
    for schema in old:
        with pytest.raises(ValueError, match='nested transmission-line/10 requires circuit/3, network-assembly/3'):
            make(network, schema=schema)


def test_earlier_containers_keep_refusing_the_new_nested_containers(no_fields):
    _, _, network = per_face()
    nested_assembly = dict(kind='network-assembly', document=assembly(RLGC).to_dict())
    nested_transforms = dict(kind='network-transform', document=transforms(RLGC).to_dict())
    for schema in ('sipi.circuit/1', 'sipi.circuit/2'):
        with pytest.raises(ValueError, match='nested network-assembly/3 requires circuit/3'):
            circuit(nested_assembly, schema=schema)
        with pytest.raises(ValueError, match='nested network-transforms/4 requires circuit/3'):
            circuit(nested_transforms, schema=schema)
    for schema in ('sipi.network-band/1', 'sipi.network-band/2'):
        limits = [dict(LIMITS[0], frequency_hz=[0, 1e9])]
        with pytest.raises(ValueError, match='nested network-assembly/3 requires'):
            NetworkBandDocument(nested_assembly, limits=limits, schema=schema)
    for schema in ('sipi.network-transforms/2', 'sipi.network-transforms/3'):
        with pytest.raises(ValueError, match='nested network-assembly/3 requires'):
            transforms(nested_assembly, schema=schema)
    # The previous generation still says which containers it needs.
    from test_default_line import line8
    with pytest.raises(ValueError, match='nested transmission-line/8 requires circuit/2'):
        circuit(dict(kind='transmission-line', document=line8().to_dict()), schema='sipi.circuit/1')


def test_new_versions_without_line10_are_the_previous_versions_with_a_new_schema_name():
    from test_default_line import line8
    line8_network = dict(kind='transmission-line', document=line8(current_method='volume-p1').to_dict())
    pairs = [(circuit(RLGC, 'sipi.circuit/2'), circuit(RLGC)),
             (assembly(RLGC, 'sipi.network-assembly/2'), assembly(RLGC)),
             (transforms(RLGC, 'sipi.network-transforms/3'), transforms(RLGC)),
             (circuit(line8_network, 'sipi.circuit/2'), circuit(line8_network))]
    for old, new in pairs:
        o, n = old.to_dict(), new.to_dict()
        assert n == dict(o, schema=n['schema'])
        assert new.dumps() == old.dumps().replace(json.dumps(o['schema']), json.dumps(n['schema']))
    for old, new in pairs[:3]:
        np.testing.assert_array_equal(old.analyze().network.s, new.analyze().network.s)
    limits = [dict(LIMITS[0], frequency_hz=[0, 1e9])]
    old = NetworkBandDocument(RLGC, limits=limits, schema='sipi.network-band/2')
    new = NetworkBandDocument(RLGC, limits=limits, schema='sipi.network-band/3')
    assert new.to_dict() == dict(old.to_dict(), schema='sipi.network-band/3')


@pytest.fixture(scope='module')
def standalone():
    doc, _, _ = per_face()
    return doc, doc.analyze()


def test_wrapped_line10_is_the_standalone_line_bit_for_bit(standalone):
    doc, direct = standalone
    network = dict(kind='transmission-line', document=doc.to_dict())
    out = circuit(network).analyze()
    assert out.extraction.input_json == doc.dumps()
    np.testing.assert_array_equal(out.network.s, direct.network.s)
    for key in 'RLGC':
        np.testing.assert_array_equal(getattr(out.extraction, key), getattr(direct, key))
    expected = terminate_network(direct.network, source_voltages={NEAR: 1}, terminations={FAR: 100})
    for key in ('a', 'b', 'voltage', 'current', 'network_power'):
        np.testing.assert_array_equal(getattr(out.response, key), getattr(expected, key))
    saved = assembly(network)
    joined = connect_networks(direct.network, direct.network, [[FAR, NEAR]],
                              port_names=saved.to_dict()['connections'][0]['port_names'])
    np.testing.assert_array_equal(saved.analyze().network.s, joined.s)
    np.testing.assert_array_equal(transforms(network).analyze().network.s, direct.network.renormalized(75).s)
    assessment = band(network).analyze()
    np.testing.assert_array_equal(assessment.network.s, direct.network.s)
    executed = execute_saved(circuit(network).dumps())
    assert executed['status'] == 'complete'
    assert executed['result']['network'] == execute_saved(doc.dumps())['result']['network']


def test_length_design4_extracts_the_per_face_line_once():
    doc, _, zero = per_face(length_m=0.)
    result = design(zero).solve()
    direct = line(faces(top=ROUGH)).to_dict()
    standalone = type(doc).from_dict(dict(direct, length_m=0.)).analyze()
    for key in 'RLGC':
        np.testing.assert_array_equal(getattr(result.extraction, key), getattr(standalone, key))
    assert result.feasible_length_m < result.infeasible_length_m and result.feasible.passed


NEW11 = ('sipi.circuit/5', 'sipi.network-assembly/6', 'sipi.network-transforms/6', 'sipi.network-band/5',
         'sipi.line-length-design/5')
PREVIOUS11 = {'sipi.circuit/5': 'sipi.circuit/4', 'sipi.network-assembly/6': 'sipi.network-assembly/5',
              'sipi.network-transforms/6': 'sipi.network-transforms/5', 'sipi.network-band/5': 'sipi.network-band/4',
              'sipi.line-length-design/5': 'sipi.line-length-design/4'}
MESSAGE11 = 'nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6'


def per_face11(**changes):
    """A per-face microstrip (transmission-line/11), panel by default, saved and written sparsely."""
    doc = micro_line('single', micro_faces('single', bottom=ROUGH))
    raw = doc.to_dict()
    sparse = {k: v for k, v in raw.items() if k not in ('current_method', 'panel')}
    return doc, raw, dict(kind='transmission-line', document=dict(sparse, **changes))


def test_new_versions_admit_line11_and_write_its_defaults_without_solving(no_fields):
    assert set(NEW11) <= set(saved_schemas())
    _, raw, network = per_face11()
    _, _, zero = per_face11(length_m=0.)
    assert raw['schema'] == ELEVEN and raw['current_method'] == 'panel'
    nested_assembly = dict(kind='network-assembly', document=assembly(network, 'sipi.network-assembly/6').to_dict())
    nested_transforms = dict(kind='network-transform',
                             document=transforms(network, 'sipi.network-transforms/6').to_dict())
    saved = [circuit(network, 'sipi.circuit/5'), assembly(network, 'sipi.network-assembly/6'),
             transforms(network, 'sipi.network-transforms/6'), band(network, 'sipi.network-band/5'),
             design(zero, 'sipi.line-length-design/5'), transforms(nested_assembly, 'sipi.network-transforms/6'),
             circuit(nested_transforms, 'sipi.circuit/5'), band(nested_assembly, 'sipi.network-band/5'),
             circuit(nested_assembly, 'sipi.circuit/5')]
    for doc in saved:
        text = doc.dumps()
        assert normalize_saved(text) == text and type(doc).loads(text).dumps() == text
        assert json.loads(text)['schema'] in NEW11
        assert json.dumps(raw, sort_keys=True)[1:-1] in json.dumps(json.loads(text), sort_keys=True) or \
            json.dumps(dict(raw, length_m=0.), sort_keys=True)[1:-1] in json.dumps(json.loads(text), sort_keys=True)


@pytest.mark.parametrize('make,old', [
    (circuit, ('sipi.circuit/1', 'sipi.circuit/2', 'sipi.circuit/3', 'sipi.circuit/4')),
    (assembly, ('sipi.network-assembly/1', 'sipi.network-assembly/2', 'sipi.network-assembly/3',
                'sipi.network-assembly/4', 'sipi.network-assembly/5')),
    (transforms, tuple(f'sipi.network-transforms/{v}' for v in (1, 2, 3, 4, 5))),
    (band, tuple(f'sipi.network-band/{v}' for v in (1, 2, 3, 4))),
    (design, ('sipi.line-length-design/2', 'sipi.line-length-design/3', 'sipi.line-length-design/4')),
], ids=['circuit', 'assembly', 'transforms', 'band', 'length'])
def test_earlier_versions_keep_refusing_line11(no_fields, make, old):
    _, _, network = per_face11(length_m=0.) if make is design else per_face11()
    for schema in old:
        with pytest.raises(ValueError, match=MESSAGE11):
            make(network, schema=schema)


def test_earlier_containers_keep_refusing_the_line11_nested_containers(no_fields):
    nested_assembly = dict(kind='network-assembly', document=assembly(RLGC, 'sipi.network-assembly/6').to_dict())
    nested_transforms = dict(kind='network-transform', document=transforms(RLGC, 'sipi.network-transforms/6').to_dict())
    limits = [dict(LIMITS[0], frequency_hz=[0, 1e9])]
    for schema in ('sipi.circuit/3', 'sipi.circuit/4'):
        with pytest.raises(ValueError, match='nested network-assembly/6 requires circuit/5'):
            circuit(nested_assembly, schema=schema)
        with pytest.raises(ValueError, match='nested network-transforms/6 requires circuit/5'):
            circuit(nested_transforms, schema=schema)
    for schema in ('sipi.network-band/3', 'sipi.network-band/4'):
        with pytest.raises(ValueError, match='nested network-assembly/6 requires'):
            NetworkBandDocument(nested_assembly, limits=limits, schema=schema)
    for schema in ('sipi.network-transforms/4', 'sipi.network-transforms/5'):
        with pytest.raises(ValueError, match='nested network-assembly/6 requires'):
            transforms(nested_assembly, schema=schema)


def test_line11_versions_without_line11_are_the_previous_versions_with_a_new_schema_name():
    _, _, line10 = per_face()
    limits = [dict(LIMITS[0], frequency_hz=[0, 1e9])]
    pairs = [(make(network, PREVIOUS11[schema]), make(network, schema)) for make, schema, network in (
        (circuit, 'sipi.circuit/5', RLGC), (assembly, 'sipi.network-assembly/6', RLGC),
        (transforms, 'sipi.network-transforms/6', RLGC), (circuit, 'sipi.circuit/5', line10),
        (assembly, 'sipi.network-assembly/6', line10), (band, 'sipi.network-band/5', line10))]
    pairs.append((NetworkBandDocument(RLGC, limits=limits, schema='sipi.network-band/4'),
                  NetworkBandDocument(RLGC, limits=limits, schema='sipi.network-band/5')))
    _, _, zero10 = per_face(length_m=0.)
    pairs.append((design(zero10, 'sipi.line-length-design/4'), design(zero10, 'sipi.line-length-design/5')))
    for old, new in pairs:
        o, n = old.to_dict(), new.to_dict()
        assert n == dict(o, schema=n['schema'])
        assert new.dumps() == old.dumps().replace(json.dumps(o['schema']), json.dumps(n['schema']))
    for old, new in pairs[:3]:
        np.testing.assert_array_equal(old.analyze().network.s, new.analyze().network.s)


@pytest.fixture(scope='module')
def standalone11():
    doc, _, _ = per_face11()
    return doc, doc.analyze()


def test_wrapped_line11_is_the_standalone_microstrip_bit_for_bit(standalone11):
    doc, direct = standalone11
    network = dict(kind='transmission-line', document=doc.to_dict())
    out = circuit(network, 'sipi.circuit/5').analyze()
    assert out.extraction.input_json == doc.dumps()
    np.testing.assert_array_equal(out.network.s, direct.network.s)
    for key in 'RLGC':
        np.testing.assert_array_equal(getattr(out.extraction, key), getattr(direct, key))
    expected = terminate_network(direct.network, source_voltages={NEAR: 1}, terminations={FAR: 100})
    for key in ('a', 'b', 'voltage', 'current', 'network_power'):
        np.testing.assert_array_equal(getattr(out.response, key), getattr(expected, key))
    saved = assembly(network, 'sipi.network-assembly/6')
    joined = connect_networks(direct.network, direct.network, [[FAR, NEAR]],
                              port_names=saved.to_dict()['connections'][0]['port_names'])
    np.testing.assert_array_equal(saved.analyze().network.s, joined.s)
    np.testing.assert_array_equal(transforms(network, 'sipi.network-transforms/6').analyze().network.s,
                                  direct.network.renormalized(75).s)
    np.testing.assert_array_equal(band(network, 'sipi.network-band/5').analyze().network.s, direct.network.s)
    executed = execute_saved(circuit(network, 'sipi.circuit/5').dumps())
    assert executed['status'] == 'complete'
    assert executed['result']['network'] == execute_saved(doc.dumps())['result']['network']


def test_length_design5_extracts_the_per_face_microstrip_once():
    doc, _, zero = per_face11(length_m=0.)
    result = design(zero, 'sipi.line-length-design/5').solve()
    standalone = type(doc).from_dict(dict(doc.to_dict(), length_m=0.)).analyze()
    for key in 'RLGC':
        np.testing.assert_array_equal(getattr(result.extraction, key), getattr(standalone, key))
    assert result.feasible_length_m < result.infeasible_length_m and result.feasible.passed


TWELVE = 'sipi.transmission-line/12'
NEW12 = ('sipi.circuit/6', 'sipi.network-assembly/7', 'sipi.network-transforms/7', 'sipi.network-band/6',
         'sipi.line-length-design/6')
PREVIOUS12 = {'sipi.circuit/6': 'sipi.circuit/5', 'sipi.network-assembly/7': 'sipi.network-assembly/6',
              'sipi.network-transforms/7': 'sipi.network-transforms/6', 'sipi.network-band/6': 'sipi.network-band/5',
              'sipi.line-length-design/6': 'sipi.line-length-design/5'}
MESSAGE12 = 'nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7'


def per_face12(**changes):
    """A per-face microstrip (transmission-line/12), corner panels by default, saved and written sparsely."""
    doc = micro_line('single', micro_faces('single', bottom=ROUGH), schema=TWELVE)
    raw = doc.to_dict()
    sparse = {k: v for k, v in raw.items() if k not in ('current_method', 'panel')}
    return doc, raw, dict(kind='transmission-line', document=dict(sparse, **changes))


def test_new_versions_admit_line12_and_write_its_defaults_without_solving(no_fields):
    assert set(NEW12) <= set(saved_schemas())
    _, raw, network = per_face12()
    _, _, zero = per_face12(length_m=0.)
    assert raw['schema'] == TWELVE and raw['current_method'] == 'panel' and raw['panel']['extrapolate'] is True
    nested_assembly = dict(kind='network-assembly', document=assembly(network, 'sipi.network-assembly/7').to_dict())
    nested_transforms = dict(kind='network-transform',
                             document=transforms(network, 'sipi.network-transforms/7').to_dict())
    saved = [circuit(network, 'sipi.circuit/6'), assembly(network, 'sipi.network-assembly/7'),
             transforms(network, 'sipi.network-transforms/7'), band(network, 'sipi.network-band/6'),
             design(zero, 'sipi.line-length-design/6'), transforms(nested_assembly, 'sipi.network-transforms/7'),
             circuit(nested_transforms, 'sipi.circuit/6'), band(nested_assembly, 'sipi.network-band/6'),
             circuit(nested_assembly, 'sipi.circuit/6')]
    for doc in saved:
        text = doc.dumps()
        assert normalize_saved(text) == text and type(doc).loads(text).dumps() == text
        assert json.loads(text)['schema'] in NEW12
        assert json.dumps(raw, sort_keys=True)[1:-1] in json.dumps(json.loads(text), sort_keys=True) or \
            json.dumps(dict(raw, length_m=0.), sort_keys=True)[1:-1] in json.dumps(json.loads(text), sort_keys=True)


@pytest.mark.parametrize('make,old', [
    (circuit, tuple(f'sipi.circuit/{v}' for v in (1, 2, 3, 4, 5))),
    (assembly, tuple(f'sipi.network-assembly/{v}' for v in (1, 2, 3, 4, 5, 6))),
    (transforms, tuple(f'sipi.network-transforms/{v}' for v in (1, 2, 3, 4, 5, 6))),
    (band, tuple(f'sipi.network-band/{v}' for v in (1, 2, 3, 4, 5))),
    (design, tuple(f'sipi.line-length-design/{v}' for v in (2, 3, 4, 5))),
], ids=['circuit', 'assembly', 'transforms', 'band', 'length'])
def test_earlier_versions_keep_refusing_line12(no_fields, make, old):
    _, _, network = per_face12(length_m=0.) if make is design else per_face12()
    for schema in old:
        with pytest.raises(ValueError, match=MESSAGE12):
            make(network, schema=schema)


def test_earlier_containers_keep_refusing_the_line12_nested_containers(no_fields):
    nested_assembly = dict(kind='network-assembly', document=assembly(RLGC, 'sipi.network-assembly/7').to_dict())
    nested_transforms = dict(kind='network-transform', document=transforms(RLGC, 'sipi.network-transforms/7').to_dict())
    limits = [dict(LIMITS[0], frequency_hz=[0, 1e9])]
    for schema in ('sipi.circuit/4', 'sipi.circuit/5'):
        with pytest.raises(ValueError, match='nested network-assembly/7 requires circuit/6'):
            circuit(nested_assembly, schema=schema)
        with pytest.raises(ValueError, match='nested network-transforms/7 requires circuit/6'):
            circuit(nested_transforms, schema=schema)
    for schema in ('sipi.network-band/4', 'sipi.network-band/5'):
        with pytest.raises(ValueError, match='nested network-assembly/7 requires'):
            NetworkBandDocument(nested_assembly, limits=limits, schema=schema)
    for schema in ('sipi.network-transforms/5', 'sipi.network-transforms/6'):
        with pytest.raises(ValueError, match='nested network-assembly/7 requires'):
            transforms(nested_assembly, schema=schema)


def test_line12_versions_without_line12_are_the_previous_versions_with_a_new_schema_name():
    _, _, line11 = per_face11()
    limits = [dict(LIMITS[0], frequency_hz=[0, 1e9])]
    pairs = [(make(network, PREVIOUS12[schema]), make(network, schema)) for make, schema, network in (
        (circuit, 'sipi.circuit/6', RLGC), (assembly, 'sipi.network-assembly/7', RLGC),
        (transforms, 'sipi.network-transforms/7', RLGC), (circuit, 'sipi.circuit/6', line11),
        (assembly, 'sipi.network-assembly/7', line11), (band, 'sipi.network-band/6', line11))]
    pairs.append((NetworkBandDocument(RLGC, limits=limits, schema='sipi.network-band/5'),
                  NetworkBandDocument(RLGC, limits=limits, schema='sipi.network-band/6')))
    _, _, zero11 = per_face11(length_m=0.)
    pairs.append((design(zero11, 'sipi.line-length-design/5'), design(zero11, 'sipi.line-length-design/6')))
    for old, new in pairs:
        o, n = old.to_dict(), new.to_dict()
        assert n == dict(o, schema=n['schema'])
        assert new.dumps() == old.dumps().replace(json.dumps(o['schema']), json.dumps(n['schema']))
    for old, new in pairs[:3]:
        np.testing.assert_array_equal(old.analyze().network.s, new.analyze().network.s)


@pytest.fixture(scope='module')
def standalone12():
    doc, _, _ = per_face12()
    return doc, doc.analyze()


def test_wrapped_line12_is_the_standalone_microstrip_bit_for_bit(standalone12):
    doc, direct = standalone12
    network = dict(kind='transmission-line', document=doc.to_dict())
    out = circuit(network, 'sipi.circuit/6').analyze()
    assert out.extraction.input_json == doc.dumps()
    np.testing.assert_array_equal(out.network.s, direct.network.s)
    for key in 'RLGC':
        np.testing.assert_array_equal(getattr(out.extraction, key), getattr(direct, key))
    expected = terminate_network(direct.network, source_voltages={NEAR: 1}, terminations={FAR: 100})
    for key in ('a', 'b', 'voltage', 'current', 'network_power'):
        np.testing.assert_array_equal(getattr(out.response, key), getattr(expected, key))
    saved = assembly(network, 'sipi.network-assembly/7')
    joined = connect_networks(direct.network, direct.network, [[FAR, NEAR]],
                              port_names=saved.to_dict()['connections'][0]['port_names'])
    np.testing.assert_array_equal(saved.analyze().network.s, joined.s)
    np.testing.assert_array_equal(transforms(network, 'sipi.network-transforms/7').analyze().network.s,
                                  direct.network.renormalized(75).s)
    np.testing.assert_array_equal(band(network, 'sipi.network-band/6').analyze().network.s, direct.network.s)
    executed = execute_saved(circuit(network, 'sipi.circuit/6').dumps())
    assert executed['status'] == 'complete'
    assert executed['result']['network'] == execute_saved(doc.dumps())['result']['network']


def test_length_design6_extracts_the_corner_face_microstrip_once():
    doc, _, zero = per_face12(length_m=0.)
    result = design(zero, 'sipi.line-length-design/6').solve()
    standalone = type(doc).from_dict(dict(doc.to_dict(), length_m=0.)).analyze()
    for key in 'RLGC':
        np.testing.assert_array_equal(getattr(result.extraction, key), getattr(standalone, key))
    assert result.feasible_length_m < result.infeasible_length_m and result.feasible.passed


THIRTEEN = 'sipi.transmission-line/13'
NEW13 = ('sipi.circuit/7', 'sipi.network-assembly/8', 'sipi.network-transforms/8', 'sipi.network-band/7',
         'sipi.line-length-design/7')
PREVIOUS13 = {'sipi.circuit/7': 'sipi.circuit/6', 'sipi.network-assembly/8': 'sipi.network-assembly/7',
              'sipi.network-transforms/8': 'sipi.network-transforms/7', 'sipi.network-band/7': 'sipi.network-band/6',
              'sipi.line-length-design/7': 'sipi.line-length-design/6'}
MESSAGE13 = 'nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8'


def per_face13(**changes):
    """A per-face microstrip (transmission-line/13), three-level corner panels by default, saved sparsely."""
    doc = micro_line('single', micro_faces('single', bottom=ROUGH), schema=THIRTEEN)
    raw = doc.to_dict()
    sparse = {k: v for k, v in raw.items() if k not in ('current_method', 'panel')}
    return doc, raw, dict(kind='transmission-line', document=dict(sparse, **changes))


def test_new_versions_admit_line13_and_write_its_defaults_without_solving(no_fields):
    assert set(NEW13) <= set(saved_schemas())
    _, raw, network = per_face13()
    _, _, zero = per_face13(length_m=0.)
    assert raw['schema'] == THIRTEEN and raw['current_method'] == 'panel' and raw['panel']['extrapolate'] is True
    nested_assembly = dict(kind='network-assembly', document=assembly(network, 'sipi.network-assembly/8').to_dict())
    nested_transforms = dict(kind='network-transform',
                             document=transforms(network, 'sipi.network-transforms/8').to_dict())
    saved = [circuit(network, 'sipi.circuit/7'), assembly(network, 'sipi.network-assembly/8'),
             transforms(network, 'sipi.network-transforms/8'), band(network, 'sipi.network-band/7'),
             design(zero, 'sipi.line-length-design/7'), transforms(nested_assembly, 'sipi.network-transforms/8'),
             circuit(nested_transforms, 'sipi.circuit/7'), band(nested_assembly, 'sipi.network-band/7'),
             circuit(nested_assembly, 'sipi.circuit/7')]
    for doc in saved:
        text = doc.dumps()
        assert normalize_saved(text) == text and type(doc).loads(text).dumps() == text
        assert json.loads(text)['schema'] in NEW13
        assert json.dumps(raw, sort_keys=True)[1:-1] in json.dumps(json.loads(text), sort_keys=True) or \
            json.dumps(dict(raw, length_m=0.), sort_keys=True)[1:-1] in json.dumps(json.loads(text), sort_keys=True)


@pytest.mark.parametrize('make,old', [
    (circuit, tuple(f'sipi.circuit/{v}' for v in (1, 2, 3, 4, 5, 6))),
    (assembly, tuple(f'sipi.network-assembly/{v}' for v in (1, 2, 3, 4, 5, 6, 7))),
    (transforms, tuple(f'sipi.network-transforms/{v}' for v in (1, 2, 3, 4, 5, 6, 7))),
    (band, tuple(f'sipi.network-band/{v}' for v in (1, 2, 3, 4, 5, 6))),
    (design, tuple(f'sipi.line-length-design/{v}' for v in (2, 3, 4, 5, 6))),
], ids=['circuit', 'assembly', 'transforms', 'band', 'length'])
def test_earlier_versions_keep_refusing_line13(no_fields, make, old):
    _, _, network = per_face13(length_m=0.) if make is design else per_face13()
    for schema in old:
        with pytest.raises(ValueError, match=MESSAGE13):
            make(network, schema=schema)


def test_earlier_containers_keep_refusing_the_line13_nested_containers(no_fields):
    nested_assembly = dict(kind='network-assembly', document=assembly(RLGC, 'sipi.network-assembly/8').to_dict())
    nested_transforms = dict(kind='network-transform', document=transforms(RLGC, 'sipi.network-transforms/8').to_dict())
    limits = [dict(LIMITS[0], frequency_hz=[0, 1e9])]
    for schema in ('sipi.circuit/4', 'sipi.circuit/6'):
        with pytest.raises(ValueError, match='nested network-assembly/8 requires circuit/7'):
            circuit(nested_assembly, schema=schema)
        with pytest.raises(ValueError, match='nested network-transforms/8 requires circuit/7'):
            circuit(nested_transforms, schema=schema)
    for schema in ('sipi.network-band/4', 'sipi.network-band/6'):
        with pytest.raises(ValueError, match='nested network-assembly/8 requires'):
            NetworkBandDocument(nested_assembly, limits=limits, schema=schema)
    for schema in ('sipi.network-transforms/5', 'sipi.network-transforms/7'):
        with pytest.raises(ValueError, match='nested network-assembly/8 requires'):
            transforms(nested_assembly, schema=schema)


def test_line13_versions_without_line13_are_the_previous_versions_with_a_new_schema_name():
    _, _, line12 = per_face12()
    limits = [dict(LIMITS[0], frequency_hz=[0, 1e9])]
    pairs = [(make(network, PREVIOUS13[schema]), make(network, schema)) for make, schema, network in (
        (circuit, 'sipi.circuit/7', RLGC), (assembly, 'sipi.network-assembly/8', RLGC),
        (transforms, 'sipi.network-transforms/8', RLGC), (circuit, 'sipi.circuit/7', line12),
        (assembly, 'sipi.network-assembly/8', line12), (band, 'sipi.network-band/7', line12))]
    pairs.append((NetworkBandDocument(RLGC, limits=limits, schema='sipi.network-band/6'),
                  NetworkBandDocument(RLGC, limits=limits, schema='sipi.network-band/7')))
    _, _, zero12 = per_face12(length_m=0.)
    pairs.append((design(zero12, 'sipi.line-length-design/6'), design(zero12, 'sipi.line-length-design/7')))
    for old, new in pairs:
        o, n = old.to_dict(), new.to_dict()
        assert n == dict(o, schema=n['schema'])
        assert new.dumps() == old.dumps().replace(json.dumps(o['schema']), json.dumps(n['schema']))
    for old, new in pairs[:3]:
        np.testing.assert_array_equal(old.analyze().network.s, new.analyze().network.s)


@pytest.fixture(scope='module')
def standalone13():
    doc, _, _ = per_face13()
    return doc, doc.analyze()


def test_wrapped_line13_is_the_standalone_microstrip_bit_for_bit(standalone13):
    doc, direct = standalone13
    network = dict(kind='transmission-line', document=doc.to_dict())
    out = circuit(network, 'sipi.circuit/7').analyze()
    assert out.extraction.input_json == doc.dumps()
    np.testing.assert_array_equal(out.network.s, direct.network.s)
    for key in 'RLGC':
        np.testing.assert_array_equal(getattr(out.extraction, key), getattr(direct, key))
    expected = terminate_network(direct.network, source_voltages={NEAR: 1}, terminations={FAR: 100})
    for key in ('a', 'b', 'voltage', 'current', 'network_power'):
        np.testing.assert_array_equal(getattr(out.response, key), getattr(expected, key))
    saved = assembly(network, 'sipi.network-assembly/8')
    joined = connect_networks(direct.network, direct.network, [[FAR, NEAR]],
                              port_names=saved.to_dict()['connections'][0]['port_names'])
    np.testing.assert_array_equal(saved.analyze().network.s, joined.s)
    np.testing.assert_array_equal(transforms(network, 'sipi.network-transforms/8').analyze().network.s,
                                  direct.network.renormalized(75).s)
    np.testing.assert_array_equal(band(network, 'sipi.network-band/7').analyze().network.s, direct.network.s)
    executed = execute_saved(circuit(network, 'sipi.circuit/7').dumps())
    assert executed['status'] == 'complete'
    assert executed['result']['network'] == execute_saved(doc.dumps())['result']['network']


def test_length_design7_extracts_the_corner_face_microstrip_once():
    doc, _, zero = per_face13(length_m=0.)
    result = design(zero, 'sipi.line-length-design/7').solve()
    standalone = type(doc).from_dict(dict(doc.to_dict(), length_m=0.)).analyze()
    for key in 'RLGC':
        np.testing.assert_array_equal(getattr(result.extraction, key), getattr(standalone, key))
    assert result.feasible_length_m < result.infeasible_length_m and result.feasible.passed
