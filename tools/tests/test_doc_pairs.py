# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""English and Korean document pairs keep the same headings, code and tables."""
import importlib.util
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('doc_pairs', TOOLS / 'doc_pairs.py')
pairs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pairs)

EN = '''# Title

[한국어](../../locales/ko/pages/packages/sipi/a.md)

Intro.

```python
x = 1  # one
```

| A | B |
|---|---|
| 1 | 2 |

## Next

```text
diagram
```
'''


def test_repository_pairs_pass_check():
    assert pairs.main(['--check']) == 0


def test_known_differences_still_differ():
    found = pairs.check()
    assert set(pairs.KNOWN) <= set(found)


def test_translated_comments_and_text_blocks_are_allowed():
    ko = EN.replace('Intro.', '소개.').replace('# one', '# 하나').replace('diagram', '그림') \
        .replace('| A | B |', '| 가 | 나 |').replace('## Next', '## 다음')
    assert pairs.compare(EN, ko) == []


def test_missing_code_table_row_and_heading_are_reported():
    assert pairs.compare(EN, EN.replace('```python\nx = 1  # one\n```\n', '')) == ['code blocks 2 vs 1']
    assert pairs.compare(EN, EN.replace('x = 1', 'x = 2')) == ['code block 1 differs']
    assert pairs.compare(EN, EN.replace('```python', '```py')) == ['code block 1 is `python` vs `py`']
    assert pairs.compare(EN, EN.replace('| 1 | 2 |\n', '')) == ['tables [2] vs [1]']
    assert pairs.compare(EN, EN.replace('## Next', '### Next')) == ['heading levels differ']
    assert pairs.compare(EN, EN.replace('## Next\n', '')) == ['headings 2 vs 1']


def test_wrapped_line_starting_with_a_bar_is_not_a_table():
    text = 'Peak\n|Z|, from the engine.\n'
    assert pairs.structure(text)[2] == []


def test_html_comments_are_ignored():
    assert pairs.compare(EN, EN + '\n<!--\n## Hidden\n```python\ny\n```\n-->\n') == []
