# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""The generated public API reference is current and its gap report is correct."""
import dataclasses
import importlib.util
from pathlib import Path
import types

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('api_reference', TOOLS / 'api_reference.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


def test_generated_pages_are_current():
    assert api.outdated() == [], 'run python tools/api_reference.py --write'


def test_every_public_name_has_an_entry():
    import sipi
    text = (api.ROOT / api.EN_PAGE).read_text(encoding='utf-8')
    ko = (api.ROOT / api.KO_PAGE).read_text(encoding='utf-8')
    for name in sipi.__all__:
        assert f'### `{name}`\n' in text and f'### `{name}`\n' in ko, name


def _fake_module(tmp_path):
    @dataclasses.dataclass
    class Row:
        width: float

    def line(width, frequency):
        """A line.

        Width in metres and frequency in Hz."""

    def bare(width):
        """Has a docstring but no unit."""

    def plain(name):
        """No quantity, so no unit is needed."""

    def shaped(frequency):
        """Returns (F, N, N) arrays; an array shape is not a unit."""

    def terminal(voltage):
        """Held at ``voltage`` (V)."""

    module = types.ModuleType('fake')
    module.__all__ = ['Row', 'line', 'bare', 'plain', 'shaped', 'terminal', 'LIMIT']
    for obj in (Row, line, bare, plain, shaped, terminal):
        obj.__module__ = 'fake'
        setattr(module, obj.__name__, obj)
    module.LIMIT = 3
    docs = tmp_path / api.DOCS
    docs.mkdir(parents=True)
    (docs / 'lines.md').write_text('Use `line` and `line` and `Row`.\n', encoding='utf-8')
    (docs / 'other.md').write_text('`line` once; `bare`.\n', encoding='utf-8')
    return module


def test_gaps_and_rendering(tmp_path):
    module = _fake_module(tmp_path)
    found = api.entries(module, root=tmp_path)
    assert api.gaps(found) == (['Row'], ['bare', 'shaped'])
    assert {e['name']: e for e in found}['terminal']['units'] == ['V']
    by_name = {e['name']: e for e in found}
    assert by_name['line']['units'] == ['metres', 'Hz'] and by_name['line']['page'] == 'lines.md'
    assert by_name['line']['summary'] == 'A line.'
    assert by_name['LIMIT']['signature'] == 'LIMIT = 3'
    en, ko = api.render_en(found), api.render_ko(found)
    assert '### `Row`\n\n```text\nRow(width: float) -> None\n```\n\n*No docstring.*' in en
    assert 'Units named: metres, Hz. See [lines](lines.md).' in en
    assert '### `line`\n\n```text\nline(width, frequency)\n```\n\n함수. 설명: [lines](lines.md).' in ko
    assert api.outdated(root=tmp_path, module=module) == [api.EN_PAGE, api.KO_PAGE]
    (tmp_path / api.KO_PAGE).parent.mkdir(parents=True)
    api.write(root=tmp_path, module=module)
    assert api.outdated(root=tmp_path, module=module) == []
