# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Every English/Korean document pair links to its counterpart at the top."""
import importlib.util
from pathlib import Path
import subprocess
import sys

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('doc_language_links', TOOLS / 'doc_language_links.py')
links = importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)


def test_repository_documents_pass_check():
    files = links.markdown_files()
    assert len(links.pairs(files)) > 700
    assert links.problems(files=files) == []


def test_fix_moves_old_switchers_and_is_idempotent(tmp_path):
    (tmp_path / 'docs/packages/sipi').mkdir(parents=True)
    (tmp_path / 'docs/locales/ko/pages/packages/sipi').mkdir(parents=True)
    en = 'docs/packages/sipi/a.md'
    ko = 'docs/locales/ko/pages/packages/sipi/a.md'
    (tmp_path / en).write_text(
        '# A\n\nIntro.\n\n**English** | [한국어](https://github.com/fieldalgo/sipi/blob/main/'
        'docs/locales/ko/pages/packages/sipi/a.md)\n\nBody.\n\n[Next](b.md) ·\n[한국어](x.md)\n',
        encoding='utf-8')
    (tmp_path / ko).write_text('# 가\n\n[English](../../../../../packages/sipi/a.md) · [다음](b.md)\n\n본문.\n',
                               encoding='utf-8')
    files = [en, ko]
    assert links.fix_text(ko, (tmp_path / ko).read_text(encoding='utf-8')) == (tmp_path / ko).read_text(encoding='utf-8')
    fixed = links.fix_text(en, (tmp_path / en).read_text(encoding='utf-8'))
    assert fixed == ('# A\n\n[한국어](../../locales/ko/pages/packages/sipi/a.md)\n\nIntro.\n\nBody.\n\n'
                     '[Next](b.md)\n')
    assert links.fix_text(en, fixed) == fixed
    (tmp_path / en).write_text(fixed, encoding='utf-8')
    missing = links.problems(root=tmp_path, files=files)
    assert all('unpaired' in p for p in missing)


def test_check_command_line():
    result = subprocess.run([sys.executable, str(TOOLS / 'doc_language_links.py'), '--check'],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
