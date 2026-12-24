"""`sipi run` on files the web app saves gives the adapter's own results.

Needs the field solver (real galerkin/meshine). Time budget on a CI runner: about
5 s for the section and line cases; the width search adds about 2 min, so it is
marked `slow` (select with `-m slow`, exclude with `-m "not slow"`).
Comparisons use the workbench's native/Worker parity criteria: scalars and
matrices to 1e-6 relative, S-parameters to 1e-7 absolute. Same-process results
are expected to agree exactly; the margin keeps the check valid across hosts.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute  # noqa: E402
from sipi import cli  # noqa: E402

PAIR = dict(width=.3e-3, gap=.2e-3, substrate_height=.2e-3, thickness=.035e-3, eps_r=4.0, box_width=8e-3, air_height=2e-3)
RTOL, ATOL_S = 1e-6, 1e-7


def run(tmp_path, name, text):
    source, out = tmp_path / f'{name}.json', tmp_path / f'{name}.receipt.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    receipt_text = out.read_text(encoding='utf-8')
    opened = execute(dict(action='receipt-open', text=receipt_text))
    assert opened['consistent'] is True and opened['status'] == 'complete'
    return json.loads(receipt_text)['execution']['result']


def close(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    assert a.shape == b.shape
    assert np.all(np.abs(a - b) <= RTOL * np.maximum(np.abs(a), np.abs(b)) + 1e-300), (a, b)


@pytest.mark.parametrize('schema', ['sipi.template-section/1', 'sipi.template-section/2'])
def test_cli_section_result_matches_the_catalog_calculation(tmp_path, schema):
    web = execute(dict(action='catalog-analyze', template='coupled_microstrip', parameters=PAIR, schema=schema))
    cli_result = run(tmp_path, 'section', web['document_text'])
    for key, name in (('C', 'C_f_per_m'), ('L', 'L_h_per_m'), ('C0', 'C0_f_per_m')):
        close(cli_result[name], web['line'][key])


def test_cli_line_result_matches_the_channel_model_line(tmp_path):
    section = execute(dict(action='catalog-document', template='coupled_microstrip', parameters=PAIR))['document']
    line = json.dumps(dict(schema='sipi.transmission-line/8', cross_section=section, frequency_hz=[1e9, 5e9], materials={},
                           length_m=.1, reference_ohms=50, conductor=dict(kind='surface', conductivity=5.8e7, ground_thickness=3.5e-5,
                                                                          relative_permeability=1, roughness=dict(kind='smooth'))))
    web = execute(dict(action='saved-analyze', text=line))['execution']['result']
    cli_result = run(tmp_path, 'line', line)
    for key in ('R_ohm_per_m', 'L_h_per_m', 'G_s_per_m', 'C_f_per_m'):
        close(cli_result[key], web[key])
    for part in ('real', 'imag'):
        assert np.max(np.abs(np.asarray(cli_result['network']['s'][part]) - np.asarray(web['network']['s'][part]))) <= ATOL_S


# Layer materials of the model line (sipi.dielectric documents, materials.js): every kind
# the web saves, on the substrate; the air keeps its section value.
WIDEBAND = dict(schema='sipi.dielectric/1', kind='wideband', parameters=dict(eps_ref=4.2, tan_delta_ref=.017, reference_hz=1e9, low_hz=1e3, high_hz=1e12))
LINE_MATERIALS = dict(
    constant=dict(schema='sipi.dielectric/1', kind='constant', parameters=dict(eps_r=4.3, tan_delta=.02)),
    wideband=WIDEBAND,
    debye=dict(schema='sipi.dielectric/1', kind='debye', parameters=dict(eps_inf=3.9, strengths=[.3, .1], relaxation_hz=[1e8, 1e10])),
    table=dict(schema='sipi.dielectric/1', kind='table', parameters=dict(frequency=[1e8, 1e9, 1e10], eps_r=[4.4, 4.3, 4.2], tan_delta=[.015, .018, .02])),
    principal=dict(schema='sipi.dielectric/2', kind='principal-axes', parameters=dict(
        axis1=dict(schema='sipi.dielectric/1', kind='constant', parameters=dict(eps_r=4.3, tan_delta=.02)), axis2=WIDEBAND, angle_rad=0.)))


@pytest.mark.parametrize('kind', LINE_MATERIALS)
def test_cli_line_with_a_layer_material_matches_the_channel_model_line(tmp_path, kind):
    section = execute(dict(action='catalog-document', template='coupled_microstrip', parameters=PAIR))['document']
    names = [m['name'] for m in execute(dict(action='material-names', document=section))['materials']]
    assert 'substrate' in names
    # The file the web saves for this material, opened again, is what the line uses.
    saved = execute(dict(action='material-document', document=LINE_MATERIALS[kind]))['document_text']
    material = execute(dict(action='material-open', text=saved))['document']
    line = json.dumps(dict(schema='sipi.transmission-line/8', cross_section=section, frequency_hz=[1e9, 5e9], materials=dict(substrate=material),
                           length_m=.1, reference_ohms=50, conductor=dict(kind='surface', conductivity=5.8e7, ground_thickness=3.5e-5,
                                                                          relative_permeability=1, roughness=dict(kind='smooth'))))
    web = execute(dict(action='saved-analyze', text=line))['execution']['result']
    cli_result = run(tmp_path, 'line', line)
    for key in ('R_ohm_per_m', 'L_h_per_m', 'G_s_per_m', 'C_f_per_m'):
        close(cli_result[key], web[key])
    for part in ('real', 'imag'):
        assert np.max(np.abs(np.asarray(cli_result['network']['s'][part]) - np.asarray(web['network']['s'][part]))) <= ATOL_S
    # The material is used: G differs from the same line with the section's constant value.
    plain = execute(dict(action='saved-analyze', text=json.dumps({**json.loads(line), 'materials': {}})))['execution']['result']
    assert not np.allclose(plain['G_s_per_m'], web['G_s_per_m'], rtol=1e-3, atol=0)


@pytest.mark.slow
def test_cli_runs_the_saved_width_search_like_the_web(tmp_path):
    design = dict(target=100, bounds=[.1e-3, .6e-3], tolerance=.1)
    web = execute(dict(action='design', template='coupled_microstrip', parameters=PAIR, design=design))['design']
    saved = execute(dict(action='design-document', template='coupled_microstrip', parameters=PAIR, design=design))['document_text']
    cli_result = run(tmp_path, 'search', saved)
    close(cli_result['parameter'], web['width'])
    close(cli_result['value'], web['impedance'])
    close(cli_result['refined_value'], web['refined_impedance'])
