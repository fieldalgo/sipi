# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Korean documents use the standard terms of the English/Korean glossary."""
import importlib.util
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('doc_terms', TOOLS / 'doc_terms.py')
terms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(terms)


def test_repository_korean_documents_use_the_glossary():
    files = terms.markdown_files()
    assert len(terms.korean_documents(files)) > 350
    assert terms.problems(files=files) == []


def test_the_two_glossaries_list_the_same_terms():
    table = terms.load_table()
    assert table['박스'] == '상자' and table['샘플링'] == '표집' and table['샘플'] == '표본'
    assert list(table) == sorted(table, key=lambda v: (-len(v), v))  # longest variant first


def test_fix_replaces_prose_only_and_adjusts_particles():
    table = {'커패시턴스': '정전용량', '공면': '코플래너', '샘플링': '표집', '샘플': '표본',
             '전도율': '전도도'}
    text = ('커패시턴스를 계산하고 커패시턴스는 C입니다. 공면을 쓰고 공면이 넓다. 샘플로 본다.\n'
            '샘플링과 샘플이 다르다. 전도율은 S/m. `커패시턴스` [공면](공면.md)\n'
            '<!-- 샘플 -->\n```python\nx = "커패시턴스"\n```\n커패시턴스와 커패시턴스입니다\n')
    fixed = terms.fix_text(text, table)
    assert fixed == ('정전용량을 계산하고 정전용량은 C입니다. 코플래너를 쓰고 코플래너가 넓다. 표본으로 본다.\n'
                     '표집과 표본이 다르다. 전도도는 S/m. `커패시턴스` [코플래너](공면.md)\n'
                     '<!-- 샘플 -->\n```python\nx = "커패시턴스"\n```\n정전용량과 정전용량입니다\n')
    assert terms.find(fixed, table) == []
    assert terms.fix_text(fixed, table) == fixed


@pytest.mark.parametrize('word, final', [('상자', 'none'), ('표본', 'other'), ('전도율', 'rieul'),
                                         ('odd 모드', 'none'), ('S/m', 'none')])
def test_final_consonant(word, final):
    assert terms._final(word) == final


def test_check_reports_line_numbers(tmp_path):
    for path in (terms.GLOSSARY_KO, terms.GLOSSARY_EN):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text((terms.ROOT / path).read_text(encoding='utf-8'), encoding='utf-8')
    page = 'docs/locales/ko/pages/packages/sipi/a.md'
    (tmp_path / page).write_text('# 가\n\n박스 폭과 `박스`\n', encoding='utf-8')
    assert terms.problems(root=tmp_path, files=[page]) == [f"{page}:3: '박스' -> '상자'"]
    assert terms.fix(root=tmp_path, files=[page]) == {page: 1}
    assert (tmp_path / page).read_text(encoding='utf-8') == '# 가\n\n상자 폭과 `박스`\n'
