"""Dielectric material documents in the web adapter (material-document, material-open,
material-names): the engine's canonical form, save → open round trips and sampled values.

No field solve; about 1 s. Pre-registered criteria: a saved file reopens as the same
document and the same bytes for every kind; refused inputs stay refused; sampled values
equal the engine's own `permittivity` to 1e-12 relative.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute  # noqa: E402
import sipi  # noqa: E402
from sipi.dielectric import dielectric_from_dict, dielectric_to_dict  # noqa: E402

CONSTANT = dict(schema='sipi.dielectric/1', kind='constant', parameters=dict(eps_r=4.3, tan_delta=.02))
WIDEBAND = dict(schema='sipi.dielectric/1', kind='wideband', parameters=dict(eps_ref=4.2, tan_delta_ref=.017, reference_hz=1e9, low_hz=1e3, high_hz=1e12))
DEBYE = dict(schema='sipi.dielectric/1', kind='debye', parameters=dict(eps_inf=3.9, strengths=[.3, .1], relaxation_hz=[1e8, 1e10]))
TABLE = dict(schema='sipi.dielectric/1', kind='table', parameters=dict(frequency=[1e8, 1e9, 1e10], eps_r=[4.4, 4.3, 4.2], tan_delta=[.015, .018, .02]))
PRINCIPAL = dict(schema='sipi.dielectric/2', kind='principal-axes', parameters=dict(axis1=CONSTANT, axis2=WIDEBAND, angle_rad=.25))
TENSOR = dict(schema='sipi.dielectric/3', kind='tensor-debye', parameters=dict(
    eps_inf=[3.5, 3.9], eps_inf_angle_rad=0., strengths=[[.4, .2]], relaxation_hz=[2e9], angles_rad=[.3]))
ALL = dict(constant=CONSTANT, wideband=WIDEBAND, debye=DEBYE, table=TABLE, principal=PRINCIPAL, tensor=TENSOR)


def canonical(doc):
    return json.dumps(dielectric_to_dict(dielectric_from_dict(doc)), sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)


@pytest.mark.parametrize('name', ALL)
def test_saved_material_reopens_as_the_same_document_and_bytes(name):
    saved = execute(dict(action='material-document', document=ALL[name]))
    assert saved['document'] == dielectric_to_dict(dielectric_from_dict(ALL[name]))
    assert saved['document_text'] == canonical(ALL[name])
    opened = execute(dict(action='material-open', text=saved['document_text']))
    assert opened['document_text'] == saved['document_text']
    assert opened['document'] == saved['document']
    # Saving the opened document again gives the same bytes (save → open → save).
    assert execute(dict(action='material-document', document=opened['document']))['document_text'] == saved['document_text']


def test_open_accepts_any_layout_and_returns_the_canonical_text():
    text = json.dumps(WIDEBAND, separators=(',', ':'))
    opened = execute(dict(action='material-open', text=text))
    assert opened['document_text'] == canonical(WIDEBAND) and opened['document_text'] != text


@pytest.mark.parametrize('name', ['constant', 'wideband', 'debye', 'table'])
def test_samples_are_the_engines_own_values(name):
    f = [1e8, 3e8, 1e9, 1e10]
    reply = execute(dict(action='material-document', document=ALL[name], frequency_hz=f))
    eps = dielectric_from_dict(ALL[name]).permittivity(np.asarray(f))
    s = reply['samples']
    assert s['frequency_hz'] == f
    for got, want in ((s['eps_real'], eps.real), (s['eps_imag'], eps.imag), (s['tan_delta'], -eps.imag/eps.real)):
        np.testing.assert_allclose(got, want, rtol=1e-12, atol=0)
    assert json.loads(json.dumps(reply, allow_nan=False)) == reply


def test_tensor_models_return_no_samples():
    for doc in (PRINCIPAL, TENSOR):
        assert execute(dict(action='material-document', document=doc, frequency_hz=[1e9]))['samples'] is None


@pytest.mark.parametrize('request_, message', [
    (dict(action='material-open', text='{"schema": "sipi.dielectric/1", "schema": "sipi.dielectric/1", "kind": "constant", "parameters": {"eps_r": 4, "tan_delta": 0}}'), 'duplicate'),
    (dict(action='material-open', text='{"schema": "sipi.dielectric/1", "kind": "constant", "parameters": {"eps_r": NaN, "tan_delta": 0}}'), 'nonfinite'),
    (dict(action='material-open', text=json.dumps(dict(CONSTANT, kind='lorentz'))), 'unsupported'),
    (dict(action='material-open', text=json.dumps(dict(CONSTANT, parameters=dict(eps_r=4, tan_delta=0, extra=1)))), 'every declared field'),
    (dict(action='material-open', text=json.dumps(dict(WIDEBAND, parameters=dict(eps_ref=4, tan_delta_ref=.02, reference_hz=1e9)))), 'every declared field'),
    (dict(action='material-open', text=json.dumps(dict(schema='sipi.cross-section/1'))), 'sipi.dielectric'),
    (dict(action='material-open', text='[]'), 'sipi.dielectric'),
    (dict(action='material-open', text=' ' * (200*1024 + 1)), '200 KiB'),
    (dict(action='material-open', text=json.dumps(CONSTANT), extra=1), 'only raw text'),
    (dict(action='material-document', document=dict(DEBYE, parameters=dict(eps_inf=3.9, strengths=[-.1], relaxation_hz=[1e9]))), 'strengths'),
    (dict(action='material-document', document=CONSTANT, frequency_hz=[]), 'frequencies'),
    (dict(action='material-document', document=CONSTANT, frequency_hz=[True]), 'frequencies'),
    (dict(action='material-document', document=CONSTANT, frequency_hz=[1e9] * 202), 'frequencies'),
    (dict(action='material-document', document=TABLE, frequency_hz=[1e11]), 'outside the dielectric table'),
    (dict(action='material-names', document={}), 'missing or unknown fields'),
    (dict(action='material-names', document={}, extra=1), 'only the cross-section document'),
])
def test_invalid_material_requests_are_refused(request_, message):
    with pytest.raises((ValueError, TypeError), match=message):
        execute(request_)


def test_material_names_are_the_sections_layers_and_regions_in_order():
    section = sipi.CrossSectionDocument(sipi.microstrip(width=.5e-3, substrate_height=1e-3, eps_r=4.4, tan_delta=.01, thickness=35e-6)).to_dict()
    names = execute(dict(action='material-names', document=section))['materials']
    assert names == [{'name': 'substrate', 'eps_r': 4.4, 'tan_delta': .01}, {'name': 'air', 'eps_r': 1.0, 'tan_delta': 0.0}]
    # The names a transmission-line document accepts as its materials keys.
    line = dict(schema='sipi.transmission-line/8', cross_section=section, frequency_hz=[1e9], materials={n['name']: WIDEBAND for n in names},
                length_m=.1, reference_ohms=50, conductor=dict(kind='surface', conductivity=5.8e7, ground_thickness=3.5e-5,
                                                               relative_permeability=1, roughness=dict(kind='smooth')))
    assert execute(dict(action='saved-normalize', text=json.dumps(line)))['document_text']
