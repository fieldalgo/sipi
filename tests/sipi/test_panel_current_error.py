# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Panel current refusals: a typed error with alternatives, and a failed receipt."""
import json

import pytest

from sipi import CrossSectionDocument, cutout_reference_microstrip
from sipi.cli import main
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.execution import execute_saved
from sipi.panel_line import PanelCurrentError
from sipi.templates import microstrip, unbacked_coplanar
import sipi.open_panel_line as open_panel_line

COPPER = dict(kind='surface', conductivity=58e6, ground_thickness=35e-6, relative_permeability=1.,
              roughness=dict(kind='smooth'))
SOLVER = 'ground Fourier/quadrature refinement did not converge'


def cutout_line(ground_modes=512):
    # Inner-plane strips 0.2 mm above the bottom ground in a box about 200 times wider:
    # 512 ground modes (explicit here; the default for this section is now 1024) miss
    # the 1e-10 ground refinement check.
    section = cutout_reference_microstrip(width=.3e-3, cutout_width=.6e-3, plane_width=1e-3,
        lower_height=.2e-3, upper_height=.3e-3, lower_eps_r=4, upper_eps_r=4, thickness=35e-6,
        plane_thickness=35e-6)
    options = dict(panel=dict(panels_per_edge=64, interpolation_degree=14, ground_modes=ground_modes))
    return DefaultPanelTransmissionLineDocument(CrossSectionDocument(section), [1e9], materials={},
                                                length=.02, conductor=COPPER, **options)


def test_refusal_is_a_value_error_that_names_the_alternatives():
    with pytest.raises(PanelCurrentError) as caught:
        cutout_line().analyze()
    error = caught.value
    assert isinstance(error, ValueError)
    message = str(error)
    assert message.startswith(SOLVER + '. The panel current solve refused')
    assert 'ground_modes' in message and 'volume-p1' in message
    assert (error.stage, error.cause_type, error.cause_message) == ('panel currents', 'ValueError', SOLVER)


def test_saved_execution_records_a_failed_receipt_instead_of_raising():
    doc = cutout_line()
    receipt = execute_saved(doc.dumps())
    assert receipt['status'] == 'failed' and receipt['result'] is None
    assert receipt['input'] == doc.to_dict()
    error = receipt['error']
    assert error['type'] == 'PanelCurrentError' and error['stage'] == 'panel currents'
    assert error['cause_message'] == SOLVER and 'volume-p1' in error['message']
    # The record keeps the equivalent panel-line input that ran.
    assert error['input'] == json.loads(doc.equivalent_document().dumps())


def test_sipi_run_writes_the_failed_receipt_and_exits_1(tmp_path, capsys):
    source, output = tmp_path / 'line.json', tmp_path / 'result.json'
    source.write_text(cutout_line().dumps(), encoding='utf-8')
    assert main(['run', str(source), '--output', str(output)]) == 1
    receipt = json.loads(output.read_text(encoding='utf-8'))
    assert receipt['execution']['status'] == 'failed'
    assert receipt['execution']['error']['type'] == 'PanelCurrentError'


def test_the_named_alternative_runs():
    receipt = execute_saved(cutout_line(ground_modes=2048).dumps())
    assert receipt['status'] == 'complete' and receipt['error'] is None


def test_open_panel_refusals_are_wrapped_the_same_way(monkeypatch):
    def refuse(*args, **kwargs):
        raise ValueError('boundary matrix quadrature/interpolation did not converge')
    monkeypatch.setattr(open_panel_line, 'open_panel_conductor_loss_by_boundary', refuse)
    section = unbacked_coplanar(width=.3e-3, gap=.2e-3, ground_width=1e-3, substrate_height=.2e-3,
                                eps_r=4, thickness=35e-6)
    doc = DefaultPanelTransmissionLineDocument(CrossSectionDocument(section), [1e9], materials={},
                                               length=.02, conductor=COPPER)
    receipt = execute_saved(doc.dumps())
    assert receipt['status'] == 'failed'
    assert receipt['error']['type'] == 'PanelCurrentError'
    assert receipt['error']['message'].startswith('boundary matrix quadrature/interpolation did not '
                                                  'converge. The open panel current solve refused')
    assert 'ground_modes' not in receipt['error']['message']


def test_successful_receipts_keep_their_shape():
    section = microstrip(width=.3e-3, substrate_height=.2e-3, eps_r=4, thickness=35e-6)
    doc = DefaultPanelTransmissionLineDocument(CrossSectionDocument(section), [1e9], materials={},
                                               length=.02, conductor=COPPER)
    receipt = execute_saved(doc.dumps())
    assert receipt['status'] == 'complete' and receipt['error'] is None
    assert set(receipt) == {'schema', 'input', 'status', 'result', 'error'}
