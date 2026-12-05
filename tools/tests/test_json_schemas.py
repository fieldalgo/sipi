# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Generated JSON Schemas: current, accept every saved example, reject what they claim to.

A small built-in checker evaluates the keyword subset the generator writes, so
no JSON Schema library is a test or runtime dependency.
"""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('json_schemas', ROOT / 'tools' / 'json_schemas.py')
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)

from sipi.execution import normalize_saved, saved_schemas  # noqa: E402

SUBSET = {'$schema', '$id', 'title', 'description', 'type', 'properties', 'required',
          'additionalProperties', 'const', 'enum', 'allOf', 'if', 'then', '$ref'}


def schema_file(relative):
    return json.loads((generator.OUT / relative).read_text(encoding='utf-8'))


def valid(value, schema, base='.'):
    """Evaluate the generator's keyword subset; unknown keywords fail loudly."""
    unknown = set(schema) - SUBSET
    assert not unknown, unknown
    if '$ref' in schema:
        target = (Path(base) / schema['$ref']).as_posix()
        if not valid(value, schema_file(target), str(Path(target).parent)):
            return False
    if schema.get('type') == 'object' and not isinstance(value, dict):
        return False
    if 'const' in schema and not (type(value) is type(schema['const']) and value == schema['const']):
        return False
    if 'enum' in schema and not any(type(value) is type(e) and value == e for e in schema['enum']):
        return False
    if isinstance(value, dict):
        properties = schema.get('properties', {})
        if any(key not in value for key in schema.get('required', ())):
            return False
        if schema.get('additionalProperties') is False and set(value) - set(properties):
            return False
        if not all(valid(value[k], s, base) for k, s in properties.items() if k in value):
            return False
    for part in schema.get('allOf', ()):
        if 'if' in part:
            if valid(value, part['if'], base) and not valid(value, part['then'], base):
                return False
        elif not valid(value, part, base):
            return False
    return True


def accepted(document):
    """Both the per-version schema and the index accept the document."""
    if not valid(document, schema_file(generator.INDEX)):
        return False
    own = valid(document, schema_file(generator.path(document['schema'])),
                str(Path(generator.path(document['schema'])).parent))
    return own


def engine_accepts(document):
    try:
        normalize_saved(json.dumps(document))
    except ValueError:
        return False
    return True


def nested_documents(value, names):
    if isinstance(value, dict):
        if value.get('schema') in names:
            yield value
        for item in value.values():
            yield from nested_documents(item, names)
    elif isinstance(value, list):
        for item in value:
            yield from nested_documents(item, names)


@pytest.fixture(scope='module')
def samples():
    return [document.to_dict() for document in generator._samples()]


def test_generated_files_are_current():
    files = generator.build()
    assert generator.differences(files) == []
    assert len(files) == len(saved_schemas()) + 1
    for relative, text in files.items():
        data = json.loads(text)
        assert data['$schema'] == 'https://json-schema.org/draft/2020-12/schema'
        assert data['$id'] == generator.BASE + relative


def test_every_registered_version_has_one_schema_and_the_index_lists_all():
    names = saved_schemas()
    index = schema_file(generator.INDEX)
    assert index['properties']['schema']['enum'] == list(names)
    assert [p['then']['$ref'] for p in index['allOf']] == [generator.path(n) for n in names]
    for name in names:
        data = schema_file(generator.path(name))
        assert data['properties']['schema'] == {'const': name}
        assert 'schema' in data['required'] and data['additionalProperties'] is False


def test_every_saved_sample_and_fixture_is_accepted(samples):
    """Registry samples, their nested documents and every repository JSON fixture."""
    names = set(saved_schemas())
    corpus = [d for sample in samples for d in nested_documents(sample, names)]
    listed = subprocess.run(['git', 'ls-files', '*.json'], cwd=ROOT, capture_output=True,
                            text=True, check=True).stdout.split()
    fixtures = 0
    for relative in listed:
        if relative.startswith('schemas/'):
            continue
        for document in nested_documents(json.loads((ROOT / relative).read_text(encoding='utf-8')), names):
            if relative == 'docs/_static/examples/saved-eye.json':
                # Tutorial 16 opens this Touchstone example with a 1 MiB input budget.
                text = json.dumps(document)
                with pytest.raises(ValueError, match='exceeds max_input_bytes'):
                    normalize_saved(text)
                normalize_saved(text, max_input_bytes=1_048_576)
            else:
                assert engine_accepts(document), relative
            corpus.append(document)
            fixtures += 1
    assert fixtures >= 90 and len(corpus) >= len(samples)
    rejected = [d['schema'] for d in corpus if not accepted(d)]
    assert rejected == []


def test_schema_rejects_what_the_engine_rejects_at_the_top_level(samples):
    """For every version: a missing required field, an extra field, another version, a non-object."""
    seen = set()
    for sample in samples:
        name = sample['schema']
        if name in seen:
            continue
        seen.add(name)
        data = schema_file(generator.path(name))
        variants = [dict(sample, unexpected_field=1), dict(sample, schema=name + '-unregistered'), [sample]]
        for key in data['required']:
            if key != 'schema':
                variants.append({k: v for k, v in sample.items() if k != key})
        for variant in variants:
            text = json.dumps(variant)
            with pytest.raises(ValueError):
                normalize_saved(text)
            assert not (isinstance(variant, dict) and accepted(variant)), (name, variant if not isinstance(variant, dict) else sorted(variant))
    assert seen == set(saved_schemas())


# The schemas are looser than the engine here; docs/packages/sipi/json_schemas.md lists these.
LOOSER = {
    'wrong value type': lambda d: d.update(frequency_hz='1e9'),
    'out-of-range number': lambda d: d.update(length_m=-1.),
    'nested object field': lambda d: d['section'].update(unexpected_field=1),
    'nested document version': lambda d: d['section'].update(schema='sipi.template-section/9'),
    'cross-field rule': lambda d: d.update(frequency_hz=[2e8, 1e8]),
}


@pytest.mark.parametrize('case', sorted(LOOSER))
def test_listed_looser_cases_are_engine_only(case, samples):
    sample = next(s for s in samples if s['schema'] == 'sipi.quasistatic-line/1')
    variant = copy.deepcopy(sample)
    LOOSER[case](variant)
    assert not engine_accepts(variant)
    assert accepted(variant)


@pytest.mark.parametrize('version', (8, 9, 10))
def test_default_panel_line_of_versions_8_to_10_is_accepted(version, samples):
    """A surface line left to its default panel current, as written and as normalized.

    Versions 8 to 10 default a surface conductor to the panel current: the
    engine accepts the document without `current_method` and writes `panel`
    into its canonical form. Both forms must pass the schema (regression: the
    schemas once lacked `panel` and required `current_method`).
    """
    sample = next(s for s in samples if s['schema'] == 'sipi.transmission-line/10'
                  and s.get('current_method') == 'volume-p1-recovered')
    written = {k: v for k, v in sample.items() if k not in ('current_method', 'recovery')}
    written['schema'] = f'sipi.transmission-line/{version}'
    canonical = json.loads(normalize_saved(json.dumps(written)))
    assert canonical['current_method'] == 'panel' and 'panel' in canonical
    assert accepted(written) and accepted(canonical)

def test_check_mode_reports_a_stale_file(tmp_path, monkeypatch):
    files = generator.build()
    out = tmp_path / 'schemas'
    for relative, text in files.items():
        (out / relative).parent.mkdir(parents=True, exist_ok=True)
        (out / relative).write_text(text, encoding='utf-8')
    assert generator.differences(files, out) == []
    (out / generator.INDEX).write_text('{}\n', encoding='utf-8')
    (out / 'retired' / '1.schema.json').parent.mkdir()
    (out / 'retired' / '1.schema.json').write_text('{}\n', encoding='utf-8')
    assert generator.differences(files, out) == [generator.INDEX, 'retired/1.schema.json']
    monkeypatch.setattr(generator, 'OUT', out)
    assert generator.main(['--check']) == 1
