"""Automatic low-frequency handling (dc) for the eye and TDR screens, through the adapter.

The choice follows the engine's own rules without any field solve: data from 0 Hz are
"given"; a network whose every nested model has a 0 Hz response is "model"
(sipi.model_dc.with_dc_sample accepts it); anything else is "extrapolate", with the
engine's reason for refusing "model" in its own words.
"""
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute  # noqa: E402
from sipi.network import rlgc_network  # noqa: E402

V = 1.5e8


def rlgc(first):
    return dict(kind='rlgc', frequency_hz=(first + np.arange(0, 40) * 1e8).tolist(), length_m=.15, reference_ohms=50., names=['s'],
                R=[[0.]], L=[[60 / V]], G=[[0.]], C=[[1 / (60 * V)]])


def touchstone(first):
    f = first + np.arange(0, 40) * 1e8
    net = rlgc_network(f, R=[[0.]], L=[[60 / V]], G=[[0.]], C=[[1 / (60 * V)]], length=.15, names=['s'])
    view = execute(dict(action='network-view', source={'network': dict(frequency_hz=net.frequency.tolist(), port_names=list(net.port_names),
                        reference_ohms=net.z_ref.tolist(), s=dict(real=net.s.real.tolist(), imag=net.s.imag.tolist()))}))
    return dict(kind='touchstone', text=view['touchstone'], ports=2, port_names=['near:s', 'far:s'])


def test_data_from_zero_hertz_are_given():
    assert execute(dict(action='dc-choice', network=rlgc(0.)))['dc'] == 'given'
    assert execute(dict(action='dc-choice', network=touchstone(0.)))['dc'] == 'given'


def test_a_model_with_a_zero_hertz_response_is_evaluated_there():
    reply = execute(dict(action='dc-choice', network=rlgc(1e8)))
    assert reply['dc'] == 'model' and reply['refused'] is None and reply['surface_conductor'] is False


def test_touchstone_without_zero_hertz_is_extrapolated_with_the_engine_reason():
    reply = execute(dict(action='dc-choice', network=touchstone(1e8)))
    assert reply['dc'] == 'extrapolate'
    assert reply['refused'].startswith("dc 'model': network: Touchstone data hold no model to evaluate at 0 Hz")


def test_the_choice_builds_a_valid_time_domain_document():
    doc = dict(schema='sipi.tdr/1', network=rlgc(1e8), measurement=dict(kind='tdr', basis='single-ended', port='near:s'),
               rise=dict(kind='gaussian', t20_80_s=30e-12),
               time_domain=dict(dt_s=2e-12, duration_s=10e-9, pre_time_s=.2e-9, dc=execute(dict(action='dc-choice', network=rlgc(1e8)))['dc'], band_taper=.1),
               distance=None, budgets=dict(max_waveform_samples=2**16, max_seconds=30.))
    assert '"dc": "model"' in execute(dict(action='tdr-document', document=doc))['document_text']


@pytest.mark.parametrize('request_', [dict(action='dc-choice'), dict(action='dc-choice', network=[]), dict(action='dc-choice', network=rlgc(0.), extra=1)])
def test_wrong_requests_are_refused(request_):
    with pytest.raises(ValueError):
        execute(request_)
