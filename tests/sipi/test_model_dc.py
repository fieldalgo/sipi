# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""time_domain.dc = "model": the nested model evaluated at 0 Hz."""
import copy
import json

import numpy as np
import pytest

from sipi import CrossSection
from sipi.eye_document import EyeDocument
from sipi.execution import execute_saved
from sipi.model_dc import SURFACE_DC_NOTE, has_surface_conductor, with_dc_sample
from sipi.tdr_document import TdrDocument

import test_eye_document as eye
import test_tdr_document as tdr


def without(result, *, notes_first=False):
    out = copy.deepcopy(result)
    diagnostics = out.get('diagnostics', out)
    diagnostics.pop('dc_method', None)
    if notes_first:
        diagnostics['notes'].pop(0)
    return json.dumps(out, sort_keys=True)


def eye_run(network, dc):
    return execute_saved(EyeDocument(network, **eye.fields(
        time_domain=dict(eye.fields()['time_domain'], dc=dc))).dumps())['result']


def test_eye_model_equals_given_with_the_model_dc_sample():
    # The saved RLGC pair starts at 50 MHz; "model" evaluates it at 0 Hz too
    # and must equal "given" on the same model with 0 Hz in its list.
    modelled = eye_run(eye.network(), 'model')
    given = eye_run(dict(eye.network(), frequency_hz=[0.]+eye.FREQUENCY), 'given')
    assert modelled['diagnostics']['dc_method'] == 'model'
    assert modelled['diagnostics']['notes'][0] == 'DC from the network model evaluated at 0 Hz'
    assert without(modelled, notes_first=True) == without(given)
    # Already with 0 Hz: "model" adds nothing and equals "given" again.
    again = eye_run(dict(eye.network(), frequency_hz=[0.]+eye.FREQUENCY), 'model')
    assert without(again, notes_first=True) == without(given)


def test_eye_given_and_extrapolate_documents_are_unchanged():
    # Existing modes keep their bytes and results (the pinned receipts in
    # test_execution and test_eye_document cover the full documents).
    doc = eye.document()
    assert EyeDocument.loads(doc.dumps()).dumps() == doc.dumps()
    assert doc.to_dict()['time_domain']['dc'] == 'extrapolate'


def tdr_run(network, dc):
    return execute_saved(TdrDocument(network, **tdr.fields(
        time_domain=dict(tdr.fields()['time_domain'], dc=dc))).dumps())['result']


def test_tdr_model_equals_given():
    plain = dict(tdr.network(), frequency_hz=tdr.FREQUENCY[1:])
    modelled = tdr_run(plain, 'model')
    given = tdr_run(tdr.network(), 'given')
    assert modelled['notes'][0] == 'DC from the network model evaluated at 0 Hz'
    assert without(modelled, notes_first=True) == without(given)
    assert without(tdr_run(tdr.network(), 'model'), notes_first=True) == without(given)


def surface_line():
    from test_execution import line
    doc = line().to_dict()
    doc['frequency_hz'] = [1e9, 2e9]
    doc['conductor'] = dict(kind='surface', conductivity=58e6, ground_thickness=35e-6,
                            relative_permeability=1., roughness_rms=0.)
    return dict(kind='transmission-line', document=doc)


def test_refusals_name_the_path_before_any_work(monkeypatch):
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('meshed'))
    with pytest.raises(ValueError, match=r"dc 'model': network: Touchstone data hold no model"):
        with_dc_sample(dict(kind='touchstone', text='', ports=1, port_names=['a']))
    with pytest.raises(ValueError, match=r"network.document.conductor: surface-impedance conductors "
                                         r"have no DC response"):
        with_dc_sample(surface_line())
    transform = dict(kind='network-transform', document=dict(
        schema='sipi.network-transforms/1', network=eye.network(),
        operations=[dict(kind='terminate-ports', loads={'far:n': [50.]*len(eye.FREQUENCY)})]))
    with pytest.raises(ValueError, match=r"operations\[0\].loads.far:n: a load given per frequency"):
        with_dc_sample(transform)
    nested = dict(kind='network-assembly', document=dict(
        schema='sipi.network-assembly/1', network=eye.network(),
        connections=[dict(network=surface_line(), ports=[['far:p', 'near:signal']])]))
    with pytest.raises(ValueError, match=r"connections\[0\].network.document.conductor"):
        with_dc_sample(nested)
    # The eye document refuses at validation with the same message.
    with pytest.raises(ValueError, match='surface-impedance conductors have no DC response'):
        EyeDocument(surface_line(), **eye.fields(
            link=dict(drive={'near:signal': 1.}, observe={'far:signal': 1.},
                      terminations_ohms={'near:signal': 50., 'far:signal': 50.}, aggressors=[]),
            rx=dict(ctle=None, dfe=None), time_domain=dict(eye.fields()['time_domain'], dc='model')))


def test_models_with_dc_are_accepted_without_meshing(monkeypatch):
    from test_execution import line
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('meshed'))
    for value in (dict(kind='transmission-line', document=line().to_dict()),
                  dict(kind='volume-line', document=line(volume=True).to_dict()),
                  eye.network()):
        out, decoded = with_dc_sample(value)
        assert decoded[2][0] == 0 and value != out          # the input is not modified
    already = dict(eye.network(), frequency_hz=[0.]+eye.FREQUENCY)
    assert with_dc_sample(already)[0] == already


def test_model_sample_counts_against_the_field_budget(monkeypatch):
    from test_execution import line
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('meshed'))
    data = dict(schema='sipi.eye/1', network=dict(kind='transmission-line', document=line().to_dict()),
                **eye.fields(link=dict(drive={'near:signal': 1.}, observe={'far:signal': 1.},
                                       terminations_ohms={'near:signal': 50., 'far:signal': 50.},
                                       aggressors=[]), rx=dict(ctle=None, dfe=None),
                             time_domain=dict(eye.fields()['time_domain'], dc='model')))
    doc = EyeDocument.loads(json.dumps(data))
    assert list(doc.frequency) == [0., 1e3, 2e3]
    with pytest.raises(ValueError, match='max_evaluations'):
        doc.analyze(max_evaluations=2)                       # 2 saved + the 0 Hz sample


def test_surface_conductor_detection():
    assert has_surface_conductor(surface_line())
    assert not has_surface_conductor(eye.network())
    assert 'volume-line' in SURFACE_DC_NOTE and '0 Hz sample' in SURFACE_DC_NOTE
