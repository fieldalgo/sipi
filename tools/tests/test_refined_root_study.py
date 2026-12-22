"""tools/design_refined_root/study.py builds its width search from today's workbench adapter
and passes one refinement policy per variant (refinement None, then {'policy': 'root'}).

Since 74856a4 the adapter's design_inputs() puts its own refinement policy into the search
options; passing both stopped every case with a TypeError. This builds the study's setup on
the real adapter once (one default-mesh analysis of a stripline) and replaces the search itself.
"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / 'workbench' / 'desktop' / 'engine.py'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_each_variant_passes_one_refinement_policy(monkeypatch):
    import sipi
    study = load('design_refined_root_study', ROOT / 'tools' / 'design_refined_root' / 'study.py')
    adapter = study.load_adapter(ENGINE)
    inputs = study.setup(adapter, 'stripline')
    factory, mesh, options, quantity, target = inputs
    assert 'refinement' not in options and options['search_tolerance'] == pytest.approx(.05)
    assert quantity == 'z0' and target > 0

    calls = []

    def seek(factory, bounds, target, **keywords):
        calls.append(keywords)
        raise sipi.GoalSeekError('stopped by the test before any field solve', history=[])
    monkeypatch.setattr(sipi, 'seek_impedance', seek)
    monkeypatch.setattr(study, 'load_adapter', lambda path: adapter)
    monkeypatch.setattr(study, 'setup', lambda adapter, template: inputs)
    record = study.run(str(ENGINE), 'stripline', .1)
    assert [call['refinement'] for call in calls] == [None, {'policy': 'root'}]
    assert all(call['search_tolerance'] == options['search_tolerance'] and call['mesh'] is mesh
               and call['max_evaluations'] == 32 and call['quantity'] == 'z0' for call in calls)
    assert record['check']['status'] == record['root']['status'] == 'failed'
    assert record['target'] == target and record['search_tolerance'] == options['search_tolerance']
