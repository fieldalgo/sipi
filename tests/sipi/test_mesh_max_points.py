# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Optional cross-section point limit (max_points): default unchanged, validation,
warning, and the Python and CLI paths that carry it."""
import inspect
import json
import warnings

import meshine
import numpy as np
import pytest
from meshine import MeshSizeLimitError

import sipi
from sipi import MeshPointLimitWarning, cli, crosssection
from sipi import _mesh_input
from sipi.accuracy import estimate_accuracy
from sipi.design import GoalMeshSizeLimitError, seek_impedance
from sipi.execution import execute_saved
from sipi.execution_request import SavedExecutionRequest
from sipi.template_document import TemplateSectionDocument
from sipi.templates import microstrip

MS = dict(width=.3e-3, substrate_height=.2e-3, eps_r=4., thickness=35e-6)
# The default microstrip mesh has about 5,500 points and its accuracy refinement
# about 18,000 (docs: accuracy); these limits fall between and below them.
BETWEEN, BELOW = 8000, 2000


def section():
    return microstrip(**MS)


def spy(monkeypatch):
    calls, original = [], crosssection.generate

    def recording(*args, **kwargs):
        calls.append(kwargs.get('max_points', 'absent'))
        return original(*args, **kwargs)
    monkeypatch.setattr(crosssection, 'generate', recording)
    return calls


def matrices(meshed):
    lp = meshed.line_parameters()
    return np.asarray(lp.C).tobytes() + np.asarray(lp.C0).tobytes(), meshed.mesh.num_nodes


def test_the_default_is_meshines_limit_and_the_default_call_is_unchanged(monkeypatch):
    assert _mesh_input.DEFAULT_MAX_POINTS == inspect.signature(meshine.generate).parameters['max_points'].default
    calls = spy(monkeypatch)
    plain = matrices(section().mesh())
    explicit = matrices(section().mesh(max_points=300_000))
    assert calls == ['absent', 300_000]        # no keyword unless the caller passes one
    assert plain == explicit


def test_a_lower_limit_refuses_and_none_lifts_it_with_the_same_mesh():
    plain = matrices(section().mesh())
    with pytest.raises(MeshSizeLimitError, match=f'more than {BELOW} points.*SIPI:'):
        section().mesh(max_points=BELOW)
    with pytest.warns(MeshPointLimitWarning, match='None'):
        lifted = matrices(section().mesh(max_points=None))
    assert lifted == plain
    assert matrices(section().mesh(max_points=np.int64(BETWEEN))) == plain


@pytest.mark.parametrize('value, error', [(True, TypeError), (1.5, TypeError), ('300000', TypeError),
                                          (0, ValueError), (-5, ValueError)])
def test_max_points_is_an_integer_of_at_least_one_or_none(value, error):
    with pytest.raises(error, match='max_points must be an integer >= 1 or None'):
        section().mesh(max_points=value)


def test_only_none_or_a_limit_above_the_default_warns():
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        section().mesh(max_points=300_000)
    with pytest.warns(MeshPointLimitWarning, match='300,001.*1.55 million points'):
        section().mesh(max_points=300_001)


def test_estimate_accuracy_applies_and_records_a_given_limit():
    doc = TemplateSectionDocument('microstrip', MS)
    plain = estimate_accuracy(doc)
    assert 'max_points' not in plain['discretization']['mesh']
    with pytest.raises(MeshSizeLimitError):          # the refined mesh needs about 18,000 points
        estimate_accuracy(doc, max_points=BETWEEN)
    with pytest.warns(MeshPointLimitWarning):
        lifted = estimate_accuracy(doc, max_points=None)
    assert lifted['discretization']['mesh'].pop('max_points') is None
    assert json.dumps(lifted, sort_keys=True) == json.dumps(plain, sort_keys=True)
    assert _mesh_input._MAX_POINTS.get() is _mesh_input.INHERIT     # the scope ends with the call


def test_execute_saved_keeps_its_output_and_scopes_the_limit():
    text = TemplateSectionDocument('microstrip', MS).dumps()
    plain = execute_saved(text)
    assert execute_saved(text, max_points=300_000) == plain
    out = execute_saved(text, diagnostics=['accuracy'], max_points=BETWEEN)
    accuracy = out['result'].pop('accuracy')
    assert out == plain and accuracy['status'] == 'failed'
    assert accuracy['error']['type'] == 'MeshSizeLimitError'
    with pytest.raises(MeshSizeLimitError):
        execute_saved(text, max_points=BELOW)
    assert _mesh_input._MAX_POINTS.get() is _mesh_input.INHERIT     # restored after an exception too
    complete = execute_saved(text, diagnostics=['accuracy'])
    assert 'max_points' not in complete['result']['accuracy']['discretization']['mesh']


def test_seek_impedance_applies_the_limit_to_its_meshes():
    def factory(width):
        return microstrip(**dict(MS, width=width))
    with pytest.raises(GoalMeshSizeLimitError, match=f'more than {BELOW} points') as caught:
        seek_impedance(factory, (.2e-3, .5e-3), 50., max_points=BELOW)
    assert caught.value.stage == 'search'
    assert _mesh_input._MAX_POINTS.get() is _mesh_input.INHERIT


def test_request_identity_and_controls_do_not_include_the_limit():
    text = TemplateSectionDocument('microstrip', MS).dumps()
    request = SavedExecutionRequest(text, diagnostics=('accuracy',))
    assert 'max_points' not in request.controls
    plain, bounded = request.run(), request.run(max_points=BETWEEN)
    assert bounded['request'] == plain['request']
    assert bounded['execution']['result']['accuracy']['status'] == 'failed'
    assert bounded['execution']['result']['accuracy']['error']['type'] == 'MeshSizeLimitError'


def test_cli_max_points(tmp_path, capsys):
    source = tmp_path/'input.json'
    source.write_text(TemplateSectionDocument('microstrip', MS).dumps(), encoding='utf-8')
    assert cli.main(['run', str(source), '--diagnostic', 'accuracy']) == 0
    plain = json.loads(capsys.readouterr().out)
    assert cli.main(['run', str(source), '--diagnostic', 'accuracy', '--max-points', str(BETWEEN)]) == 0
    bounded = json.loads(capsys.readouterr().out)
    assert bounded['request'] == plain['request']
    assert bounded['execution']['result']['accuracy']['status'] == 'failed'
    with pytest.warns(MeshPointLimitWarning):
        assert cli.main(['run', str(source), '--diagnostic', 'accuracy', '--max-points', 'none']) == 0
    lifted = json.loads(capsys.readouterr().out)
    assert lifted['execution']['result']['accuracy']['discretization']['mesh']['max_points'] is None
    for bad in ('0', '1.5', 'many'):
        with pytest.raises(SystemExit) as exit_:
            cli.main(['run', str(source), '--max-points', bad])
        assert exit_.value.code == 2
        assert 'max points must be an integer >= 1 or none' in capsys.readouterr().err


def test_the_warning_is_public():
    assert sipi.MeshPointLimitWarning is MeshPointLimitWarning and issubclass(MeshPointLimitWarning, UserWarning)
