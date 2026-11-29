# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Deterministic mutation checks for the saved-text loaders the workbench opens.

Each loader receives seeded mutations of a valid saved document: deleted
fields, changed types, nonfinite and huge numbers, deep nesting, long and
unusual strings, duplicate and unknown fields and forged schema versions.
A loader must either accept the text (and reload its own canonical output) or
reject it with ValueError/TypeError, without meshing and within a bounded time.
Only the standard-library random module is used; the seeds are fixed.
"""
import copy
import faulthandler
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import meshine
import pytest

from sipi.design_document import ImpedanceDesignDocument
from sipi.execution import _REGISTRY, normalize_saved
from sipi.execution_record import SavedExecutionRecord
from sipi.execution_request import SavedExecutionRequest
from sipi.project import SavedProject
from sipi.quasistatic_line_document import QuasistaticLineDocument
from sipi.study import ImpedanceStudyDocument
from sipi.template_document import TemplateSectionDocument

FIXTURES = Path(__file__).with_name('fixtures')
LIMIT = 200 * 1024  # the workbench's saved-text limit
CASES = 160  # mutations per loader and seed
SECONDS_PER_CASE = 2.0
ACCEPTED_ERRORS = (ValueError, TypeError)  # includes JSONDecodeError and UnicodeError
ARTIFACTS = [dict(component='sipi', version='example-only', kind='wheel', sha256='1' * 64)]
ODD = (None, True, False, 0, -1, 1.5, -0.0, '', 'x', [], {}, [1.0], {'a': 1},
       1e308, -1e308, 5e-324, 2 ** 63, 10 ** 400, -(10 ** 400),
       '‮\U0001F600́', '\u0000', 'x' * 100000)


class Meshed(BaseException):
    """Raised if a loader reaches mesh generation; not an accepted rejection."""


def _no_mesh(*_args, **_kwargs):
    raise Meshed('a saved-text loader reached mesh generation')


def _template(schema):
    return TemplateSectionDocument('microstrip', dict(width=1e-3, substrate_height=5e-4, eps_r=4.0,
                                                      thickness=3.5e-5), schema=schema)


def _rehash(data):
    # Keep the envelope digest current so mutations reach the structural checks.
    if isinstance(data, dict) and 'content_sha256' in data:
        body = {k: v for k, v in data.items() if k != 'content_sha256'}
        data['content_sha256'] = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(',', ':'),
            ensure_ascii=False).encode('utf-8', 'surrogatepass')).hexdigest()
    return data


def _seeds():
    examples = json.loads((FIXTURES / 'loader-fuzz-seeds.json').read_text(encoding='utf-8'))['documents']
    classes = {'sipi.impedance-design/3': ImpedanceDesignDocument, 'sipi.impedance-study/4': ImpedanceStudyDocument}
    cases = []
    for name, data in sorted(examples.items()):
        cases.append((f'saved:{name}', data, lambda t: normalize_saved(t, max_input_bytes=LIMIT), False))
        if data['schema'] in classes:
            cases.append((f'{classes[data["schema"]].__name__}:{name}', data, classes[data['schema']].loads, False))
    study = json.loads((FIXTURES / 'impedance-study-v1.json').read_text(encoding='utf-8'))
    cases.append(('ImpedanceStudyDocument:study-v1', study, ImpedanceStudyDocument.loads, False))
    for schema in ('sipi.template-section/1', 'sipi.template-section/2'):
        data = _template(schema).to_dict()
        cases.append((f'saved:{schema}', data, lambda t: normalize_saved(t, max_input_bytes=LIMIT), False))
        cases.append((f'TemplateSectionDocument:{schema}', data, TemplateSectionDocument.loads, False))
    line = QuasistaticLineDocument(_template('sipi.template-section/1'), [1e6, 1e9],
                                   resistance=0.0, length=0.05, z_ref=50.0)
    cases.append(('QuasistaticLineDocument', line.to_dict(), QuasistaticLineDocument.loads, False))
    request = SavedExecutionRequest(json.dumps(examples['rlc']), max_input_bytes=LIMIT,
                                    max_evaluations=128, diagnostics=[])
    record = SavedExecutionRecord(request, request.run(), run_id='fuzz:1', artifacts=ARTIFACTS)
    project = SavedProject(request, project_id='fuzz', design_id='a', title='Fuzz',
                           label='Plan').attach_record('a', record, select=True)
    cases.append(('SavedExecutionRecord', record.to_dict(),
                  lambda t: SavedExecutionRecord.loads(t, max_record_bytes=LIMIT), True))
    cases.append(('SavedProject', project.to_dict(),
                  lambda t: SavedProject.loads(t, max_project_bytes=LIMIT), True))
    return cases


def _paths(node, at=()):
    yield at
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _paths(value, at + (key,))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _paths(value, at + (index,))


def _at(node, path):
    for key in path:
        node = node[key]
    return node


def _nested(depth, leaf=1.0):
    for _ in range(depth):
        leaf = [leaf]
    return leaf


def _mutate(rng, data, schemas):
    data = copy.deepcopy(data)
    paths = list(_paths(data))[1:]
    path = rng.choice(paths)
    parent, key = _at(data, path[:-1]), path[-1]
    kind = rng.choice(('delete', 'type', 'number', 'unknown', 'schema', 'nested-schema', 'deep', 'string'))
    if kind == 'delete':
        del parent[key]
    elif kind == 'type':
        parent[key] = copy.deepcopy(rng.choice(ODD))
    elif kind == 'number':
        value = _at(data, path)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            parent[key] = rng.choice((-value, value * 1e300, value + 1e-300, 0, 10 ** 30,
                                      float(2 ** 53 + 1), 10 ** 400))
        else:
            parent[key] = rng.choice((1e308, 10 ** 400, -1))
    elif kind == 'unknown':
        objects = [p for p in _paths(data) if isinstance(_at(data, p), dict)]
        _at(data, rng.choice(objects))['unknown_field'] = rng.choice(ODD[:13])
    elif kind == 'schema':
        data['schema'] = rng.choice(schemas + [data['schema'] + '0', data['schema'].rsplit('/', 1)[0] + '/99'])
    elif kind == 'nested-schema':
        tagged = [p for p in _paths(data) if isinstance(_at(data, p), dict) and 'schema' in _at(data, p)]
        _at(data, rng.choice(tagged))['schema'] = rng.choice(schemas)
    elif kind == 'deep':
        parent[key] = _nested(rng.choice((20, 31, 33, 50, 70, 400)))
    else:
        parent[key] = rng.choice(('\ud800', 'é' * 50000, ' ', '/'.join(['..'] * 100), 'NaN'))
    return kind, data


def _text_mutation(rng, text):
    kind = rng.choice(('nan', 'infinity', 'overflow', 'duplicate', 'surrogate', 'bigint', 'deep-text', 'truncate'))
    body = text[:-1] + ','
    return kind, {
        'nan': body + '"unknown_field":NaN}',
        'infinity': body + '"unknown_field":-Infinity}',
        'overflow': body + '"unknown_field":1e999}',
        'duplicate': text[:1] + '"schema":"sipi.forged/1",' + text[1:],
        'surrogate': body + '"unknown_field":"\\udc00"}',
        'bigint': body + '"unknown_field":' + '9' * 5000 + '}',
        'deep-text': body + '"unknown_field":' + '[' * 100000 + ']' * 100000 + '}',
        'truncate': text[:rng.randrange(1, len(text))],
    }[kind]


@pytest.fixture
def no_mesh(monkeypatch):
    for name, module in list(sys.modules.items()):
        if name.startswith('sipi') and getattr(module, 'generate', None) is meshine.generate:
            monkeypatch.setattr(module, 'generate', _no_mesh)


SEEDS = _seeds()


@pytest.mark.parametrize('index', range(len(SEEDS)), ids=[s[0] for s in SEEDS])
def test_mutated_saved_text_is_accepted_or_rejected_before_meshing(index, no_mesh):
    name, data, load, rehash = SEEDS[index]
    load(json.dumps(data))  # the unmutated seed is valid
    rng = random.Random(f'sipi-loader-fuzz:{name}')
    schemas = sorted(_REGISTRY)
    counts = {}
    faulthandler.dump_traceback_later(120, exit=True)  # a hang fails instead of stalling CI
    try:
        for case in range(CASES):
            if case % 4 == 3:
                kind, text = _text_mutation(rng, json.dumps(_rehash(copy.deepcopy(data)) if rehash else data,
                                                            separators=(',', ':')))
            else:
                kind, mutated = _mutate(rng, data, schemas)
                text = json.dumps(_rehash(mutated) if rehash else mutated)
            start = time.perf_counter()
            try:
                loaded = load(text)
            except ACCEPTED_ERRORS:
                outcome = 'rejected'
            else:
                outcome = 'accepted'
                canonical = loaded if isinstance(loaded, str) else loaded.dumps()
                assert load(canonical) == loaded if isinstance(loaded, str) else load(canonical).dumps() == canonical, (name, case, kind)
            elapsed = time.perf_counter() - start
            assert elapsed < SECONDS_PER_CASE, (name, case, kind, elapsed)
            counts[outcome] = counts.get(outcome, 0) + 1
    finally:
        faulthandler.cancel_dump_traceback_later()
    assert counts.get('rejected', 0) > CASES // 2, counts


LOADERS = {
    'saved': lambda t: normalize_saved(t, max_input_bytes=LIMIT),
    'template': TemplateSectionDocument.loads,
    'design': ImpedanceDesignDocument.loads,
    'study': ImpedanceStudyDocument.loads,
    'line': QuasistaticLineDocument.loads,
    'record': lambda t: SavedExecutionRecord.loads(t, max_record_bytes=LIMIT),
    'project': lambda t: SavedProject.loads(t, max_project_bytes=LIMIT),
}


@pytest.mark.parametrize('loader', sorted(LOADERS))
@pytest.mark.parametrize('text', [
    '{"schema":"sipi.template-section/1","x":' + '[' * 100000 + ']' * 100000 + '}',
    '{"schema":"sipi.template-section/1","x":' + json.dumps(_nested(33)) + '}',
    '{"schema":"sipi.template-section/1","x":' + '{"a":' * 65 + '1' + '}' * 65 + '}',
], ids=['parser-recursion', 'array-dimensions', 'object-depth'])
def test_excessive_nesting_is_a_value_error(loader, text):
    with pytest.raises(ValueError, match='nest'):
        LOADERS[loader](text)


def test_nesting_limits_admit_their_boundary():
    from sipi._validation import _json_loads
    assert _json_loads(json.dumps({'x': _nested(31)}))['x'] == _nested(31)
    assert _json_loads('{"a":' * 63 + '1' + '}' * 63) is not None


@pytest.mark.parametrize('value', [10 ** 400, -(10 ** 400)])
def test_integer_beyond_float_range_is_a_value_error(value):
    data = _template('sipi.template-section/1').to_dict()
    data['cross_section']['traces'][0]['width'] = value
    with pytest.raises(ValueError, match='finite real number'):
        normalize_saved(json.dumps(data), max_input_bytes=LIMIT)
    with pytest.raises(ValueError, match='finite real number'):
        TemplateSectionDocument.loads(json.dumps(data))


def _strict_loaders():
    # Every document class whose loads parses through the bounded helper.
    import importlib
    import inspect
    import pkgutil
    import sipi
    found = {}
    for info in pkgutil.iter_modules(sipi.__path__):
        module = importlib.import_module('sipi.' + info.name)
        for name, value in vars(module).items():
            if (inspect.isclass(value) and value.__module__ == module.__name__
                    and isinstance(vars(value).get('loads'), classmethod)
                    and '_json_loads(text' in inspect.getsource(vars(value)['loads'].__func__)):
                found[f'{info.name}.{name}'] = value
    return found


STRICT_LOADERS = _strict_loaders()


def test_strict_loaders_are_discovered():
    # 121 classes at the time of writing; a shrinking count means a loader stopped using the helper.
    assert len(STRICT_LOADERS) >= 121, len(STRICT_LOADERS)


@pytest.mark.parametrize('name', sorted(STRICT_LOADERS))
def test_every_strict_loads_rejects_excessive_nesting_before_validation(name):
    loads = STRICT_LOADERS[name].loads
    for text in ('{"schema":"x","y":' + '[' * 100000 + ']' * 100000 + '}',
                 '{"schema":"x","y":' + json.dumps(_nested(33)) + '}',
                 '{"schema":"x","y":"\\ud800"}'):
        with pytest.raises(ValueError, match='nest|surrogate'):
            loads(text)


@pytest.mark.parametrize('index', range(len(SEEDS)), ids=[s[0] for s in SEEDS])
def test_bounded_parse_leaves_valid_text_unchanged(index):
    from sipi._validation import _float, _json_loads, _reject_number, _unique_object
    _, data, load, _ = SEEDS[index]
    hooks = dict(object_pairs_hook=_unique_object, parse_constant=_reject_number, parse_float=_float)
    for text in (json.dumps(data), json.dumps(data, indent=2, ensure_ascii=False)):
        assert _json_loads(text, **hooks) == json.loads(text, **hooks)
        loaded = load(text)
        canonical = loaded if isinstance(loaded, str) else loaded.dumps()
        assert canonical == (load(canonical) if isinstance(loaded, str) else load(canonical).dumps())
