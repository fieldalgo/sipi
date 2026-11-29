# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved documents that rebuild templates keep their exact v1 output.

The fixture was written by running this module as a script on main 8f08849,
before sipi.impedance-study/5 existed. Each entry keeps a saved document's
canonical text and the SHA-256 of every cross-section that loading it (and,
for impedance studies, sampling its rows) builds from a template. Loading the
same text later must give the same text and the same sections, byte for byte.
The entry names the document's version 'document_schema', not 'schema', so the
fixture's own records are never read as saved documents.
"""
from functools import wraps
import hashlib
import json
from pathlib import Path

import pytest

from sipi import CrossSectionDocument
from sipi._template_registry import _TEMPLATES, _TEMPLATES_V2
from sipi.execution import normalize_saved
from sipi.study import ImpedanceStudyDocument, _analyze_study

FIXTURE = Path(__file__).parent/'fixtures'/'saved-template-rebuild-v1.json'


class _Built(Exception):
    pass


def _sections(text, monkeypatch):
    """Canonical text and the hashes of all template sections built from it."""
    built = []
    for catalog in (_TEMPLATES, _TEMPLATES_V2):
        for name, factory in list(catalog.items()):
            def record(*args, _factory=factory, **kwargs):
                section = _factory(*args, **kwargs)
                built.append(hashlib.sha256(CrossSectionDocument(section).dumps().encode()).hexdigest())
                return section
            monkeypatch.setitem(catalog, name, wraps(factory)(record))
    canonical = normalize_saved(text, max_input_bytes=1 << 22)
    if json.loads(text)['schema'].startswith('sipi.impedance-study/'):
        def stop(section, mesh):
            raise _Built
        result = _analyze_study(ImpedanceStudyDocument.loads(text), max_evaluations=10000,
                                document_factory=stop)
        assert all(row.error_type == '_Built' for row in result.rows)
    return canonical, built


def _entries():
    return json.loads(FIXTURE.read_text(encoding='utf-8'))['documents']


@pytest.mark.parametrize('index', range(len(_entries()) if FIXTURE.exists() else 0), ids=lambda i: f'doc{i}')
def test_saved_document_rebuilds_the_recorded_text_and_sections(index, monkeypatch):
    entry = _entries()[index]
    canonical, built = _sections(entry['text'], monkeypatch)
    assert json.loads(entry['text'])['schema'] == entry['document_schema']
    assert canonical == entry['text']
    assert built == entry['sections']


def test_fixture_covers_the_versions_that_rebuild_templates():
    schemas = {entry['document_schema'] for entry in _entries()}
    for schema in ('sipi.impedance-study/1', 'sipi.impedance-study/2', 'sipi.impedance-study/3',
                   'sipi.impedance-study/4', 'sipi.impedance-design/1', 'sipi.impedance-design/2',
                   'sipi.impedance-design/3', 'sipi.impedance-design/4', 'sipi.pair-impedance-design/1',
                   'sipi.pair-impedance-design/2', 'sipi.sampled-impedance-design/1',
                   'sipi.corner-impedance-design/1', 'sipi.corner-impedance-study/1',
                   'sipi.line-quantity-design/1', 'sipi.line-quantity-study/1', 'sipi.template-section/1',
                   'sipi.impedance-yield/1', 'sipi.yield-design/1'):
        assert schema in schemas
    # Surface templates with null box parameters, whose v1 and v2 boxes differ.
    assert sum(json.loads(entry['text']).get('parameters', {}).get('box_width', 0) is None
               for entry in _entries()) >= 8


def _null_box_documents():
    """Surface-template documents with automatic boxes (written on main 8f08849)."""
    from sipi.dielectric import ConstantDielectric
    from sipi.design_document import ImpedanceDesignDocument
    from sipi.pair_design_document import PairImpedanceDesignDocument
    from sipi.sampled_design_document import SampledImpedanceDesignDocument
    from sipi.corner_study import CornerImpedanceStudyDocument
    from sipi.corner_goal_document import CornerImpedanceDesignDocument
    from sipi.line_goal_document import LineQuantityDesignDocument
    mesh = dict(edge_size=20e-6, far_size=.4e-3, grade=.3)
    micro = dict(width=.4e-3, substrate_height=.5e-3, eps_r=4.)
    pair = dict(width=.4e-3, gap=.2e-3, substrate_height=.5e-3, eps_r=4.)
    coplanar = dict(width=.4e-3, gap=.2e-3, ground_width=.5e-3, substrate_height=.5e-3, eps_r=4.)
    width = dict(kind='sweep', count=2, variables=[dict(name='width', lower=.3e-3, upper=.5e-3)])
    substrate = {'substrate': ConstantDielectric(4., .02)}
    out = [
        ImpedanceStudyDocument('microstrip', micro, quantity='z0', mesh=mesh, sampling=width),
        ImpedanceStudyDocument('coupled_microstrip', pair, quantity='z_diff', mesh=mesh, fixed_pitch_m=.6e-3,
            sampling=dict(kind='corners', variables=[dict(name='width', lower=.3e-3, upper=.5e-3)])),
        ImpedanceStudyDocument('unbacked_coplanar', coplanar, quantity='z0', mesh=mesh,
            sampling=dict(kind='uniform', count=3, seed=7, variables=[
                dict(name='gap', lower=.15e-3, upper=.25e-3), dict(name='substrate_height', lower=.4e-3, upper=.6e-3)])),
        ImpedanceStudyDocument('asymmetric_coupled_microstrip', dict(left_width=.4e-3, right_width=.3e-3,
            gap=.2e-3, substrate_height=.5e-3, eps_r=4.), quantity='z_diff_forward', mesh=mesh,
            sampling=dict(kind='normal', count=3, seed=3, correlation=[[1.]], variables=[
                dict(name='left_width', mean=.4e-3, std=.01e-3)])),
        ImpedanceStudyDocument('layered_stripline', dict(width=.3e-3, lower_height=.4e-3, upper_height=.6e-3,
            lower_eps_r=3.5, upper_eps_r=4.2), quantity='z0', mesh=mesh, fixed_plane_spacing_m=1e-3,
            sampling=dict(kind='sweep', count=2, variables=[dict(name='lower_height', lower=.35e-3, upper=.45e-3)])),
        ImpedanceStudyDocument('microstrip', micro, quantity='z0', mesh=mesh, sampling=width,
            frequency=1e9, materials=substrate),
        ImpedanceStudyDocument('grounded_coplanar', coplanar, quantity='z0', mesh=mesh, frequency=1e9,
            materials=substrate, material_variables={'dk': dict(region='substrate', path=['eps_r'])},
            sampling=dict(kind='corners', variables=[dict(name='width', lower=.3e-3, upper=.5e-3),
                                                     dict(name='dk', lower=3.8, upper=4.4)])),
        ImpedanceDesignDocument('microstrip', micro, variable='width', bounds=[.2e-3, 1e-3], target=50., mesh=mesh),
        ImpedanceDesignDocument('microstrip', micro, variable='width', bounds=[.2e-3, 1e-3], target=50., mesh=mesh,
            frequency=1e9, materials=substrate),
        ImpedanceDesignDocument('microstrip', micro, variable='dk', bounds=[3., 5.], target=50., mesh=mesh,
            frequency=1e9, materials=substrate, material_variables={'dk': dict(region='substrate', path=['eps_r'])}),
        ImpedanceDesignDocument('unbacked_coplanar', coplanar, variable='width', bounds=[.2e-3, .6e-3],
            target=50., mesh=mesh, search_tolerance=.05),
        PairImpedanceDesignDocument('coupled_microstrip', pair, variables=['width', 'gap'],
            bounds=[[.3e-3, .5e-3], [.1e-3, .3e-3]], targets={'z_diff': 100., 'z_common': 30.},
            tolerances={'z_diff': 1., 'z_common': 1.}, mesh=mesh),
        PairImpedanceDesignDocument('coupled_microstrip', pair, variables=['width', 'dk'],
            bounds=[[.3e-3, .5e-3], [3.8, 4.4]], targets={'z_diff': 100., 'z_common': 30.},
            tolerances={'z_diff': 1., 'z_common': 1.}, mesh=mesh, frequency=1e9, materials=substrate,
            material_variables={'dk': dict(region='substrate', path=['eps_r'])}),
        SampledImpedanceDesignDocument('coupled_microstrip', pair, variables=['width', 'dk'],
            bounds=[[.3e-3, .5e-3], [3.8, 4.4]], frequencies=[1e8, 1e9], targets=[100., 98.],
            tolerances=[1., 1.], quantity='z_diff', mesh=mesh, materials=substrate,
            material_variables={'dk': dict(region='substrate', path=['eps_r'])}),
    ]
    design = ImpedanceDesignDocument('microstrip', dict(micro, thickness=35e-6), variable='width',
                                     bounds=[.2e-3, 1e-3], target=50., mesh=mesh)
    out.append(CornerImpedanceDesignDocument(design, 5e-6))
    out.append(CornerImpedanceStudyDocument(ImpedanceStudyDocument('microstrip', dict(micro, thickness=35e-6),
        quantity='z0', mesh=mesh, sampling=width), 5e-6))
    source = ImpedanceStudyDocument('microstrip', dict(micro, thickness=35e-6), quantity='z0', mesh=mesh,
                                    sampling=width, frequency=1e9, materials=substrate)
    out.append(LineQuantityDesignDocument(source, conductor=dict(kind='surface', conductivity=58e6,
        relative_permeability=1., roughness=dict(kind='hammerstad', rms_m=.5e-6), ground_thickness=35e-6),
        quantity='impedance_real', target=50., tolerance=.5, max_evaluations=24))
    return out


def _write_fixture():  # pragma: no cover - run by hand, before changing the documents
    import pytest as _pytest
    from test_execution import documents
    entries = []
    for doc in [*_null_box_documents(), *documents()]:
        text = doc.dumps()
        with _pytest.MonkeyPatch.context() as patch:
            canonical, built = _sections(text, patch)
        if built:
            assert canonical == text
            entries.append(dict(document_schema=json.loads(text)['schema'], text=text, sections=built))
    FIXTURE.write_text(json.dumps(dict(source='sipi main 8f08849', documents=entries),
                                  indent=1, ensure_ascii=False)+'\n', encoding='utf-8')
    return len(entries)


if __name__ == '__main__':  # pragma: no cover
    print(_write_fixture())
