# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Links between this repository's documents are relative and resolve."""
import importlib.util
from pathlib import Path
import subprocess
import sys

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('doc_relative_links', TOOLS / 'doc_relative_links.py')
links = importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)
BASE = 'https://github.com/fieldalgo/sipi/blob/main/'


def test_repository_documents_pass_check():
    assert links.problems() == []


def test_pypi_description_keeps_absolute_links():
    readme = (links.ROOT / 'README.md').read_text(encoding='utf-8')
    assert BASE in readme
    assert links.fix_text('README.md', readme) == readme


def test_fix_rewrites_only_same_repository_main_links(tmp_path):
    (tmp_path / 'docs/packages/sipi').mkdir(parents=True)
    (tmp_path / 'docs/locales/ko/pages/packages/sipi').mkdir(parents=True)
    (tmp_path / 'docs/packages/sipi/b.md').write_text('# B\n', encoding='utf-8')
    path = 'docs/locales/ko/pages/packages/sipi/a.md'
    text = (f'# A\n\n[b]({BASE}docs/packages/sipi/b.md#x) · [dir](https://github.com/fieldalgo/sipi/tree/main/docs)\n'
            f'[gone]({BASE}docs/missing.md) · [pin](https://github.com/fieldalgo/sipi/blob/8f08849/docs/b.md)\n'
            '[other](https://github.com/fieldalgo/openphysics/blob/main/docs/README.md)\n')
    fixed = links.fix_text(path, text, tmp_path)
    assert fixed == ('# A\n\n[b](../../../../../packages/sipi/b.md#x) · [dir](../../../../..)\n'
                     f'[gone]({BASE}docs/missing.md) · [pin](https://github.com/fieldalgo/sipi/blob/8f08849/docs/b.md)\n'
                     '[other](https://github.com/fieldalgo/openphysics/blob/main/docs/README.md)\n')
    assert links.fix_text(path, fixed, tmp_path) == fixed
    (tmp_path / path).write_text(fixed, encoding='utf-8')
    found = links.problems(tmp_path, [path])
    assert found == [f'{path}: absolute same-repository link {BASE}docs/missing.md']
    (tmp_path / path).write_text('# A\n\n[x](nope.md)\n\n```\n[y](code.md)\n```\n', encoding='utf-8')
    assert links.problems(tmp_path, [path]) == [f'{path}: missing link target nope.md']


def test_check_command_line():
    result = subprocess.run([sys.executable, str(TOOLS / 'doc_relative_links.py'), '--check'],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
