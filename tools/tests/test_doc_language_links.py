# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Every English/Korean document pair links to its counterpart at the top."""
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
KO_PAGES = 'docs/locales/ko/pages/'
# Documents deliberately kept in one language; a new unpaired document must be added here.
UNPAIRED = {
    'AGENTS.md',
    'CHANGELOG.md',  # each entry is bilingual
    'CONTRIBUTING.md',
    'README.md',
    'docs/third-party.md',
    'workbench/PYTHON_NOTICES.md',
}
LINK = re.compile(r'\[(English|한국어)\]\(([^)\s]*)\)')


def markdown_files():
    try:
        out = subprocess.run(['git', 'ls-files', '-z', '*.md'], cwd=ROOT, check=True,
                             capture_output=True).stdout.decode('utf-8')
        return sorted(p for p in out.split('\0') if p and (ROOT / p).is_file())
    except (OSError, subprocess.CalledProcessError):
        return sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*.md')
                      if '.git' not in p.parts)


def counterpart(path):
    """Return (counterpart path, label linking to it)."""
    if path.endswith('.ko.md'):
        return path[:-len('.ko.md')] + '.md', 'English'
    if path.startswith(KO_PAGES):
        return 'docs/' + path[len(KO_PAGES):], 'English'
    if path.startswith('docs/packages/'):
        return KO_PAGES + path[len('docs/'):], '한국어'
    return path[:-len('.md')] + '.ko.md', '한국어'


def pairs():
    files = markdown_files()
    present = set(files)
    found = []
    for path in files:
        other, label = counterpart(path)
        if other in present:
            found.append((path, other, label))
    return files, found


def test_unpaired_documents_are_declared():
    files, found = pairs()
    paired = {p for p, _, _ in found}
    assert sorted(set(files) - paired) == sorted(UNPAIRED)
    assert len(found) % 2 == 0 and len(found) > 700


def test_each_pair_links_its_counterpart_on_the_first_link_line():
    _, found = pairs()
    bad = []
    for path, other, label in found:
        lines = (ROOT / path).read_text(encoding='utf-8').split('\n')
        want = f'[{label}]({os.path.relpath(other, os.path.dirname(path) or ".").replace(os.sep, "/")})'
        if not (lines[0].startswith('# ') and len(lines) > 2 and lines[1] == ''
                and lines[2].startswith(want)):
            bad.append(f'{path}: line 3 should start with {want}')
    assert not bad, '\n'.join(bad)


def test_language_links_are_relative_and_resolve():
    files, found = pairs()
    partner = {p: (o, label) for p, o, label in found}
    bad = []
    for path in files:
        text = (ROOT / path).read_text(encoding='utf-8')
        for label, target in LINK.findall(text):
            if '://' in target:
                if path not in partner:  # e.g. a pinned upstream page for an unpaired notice
                    continue
                bad.append(f'{path}: absolute {label} link {target}')
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), target.split('#')[0]))
            if not (ROOT / resolved).is_file():
                bad.append(f'{path}: missing {label} target {target}')
            elif path in partner and partner[path][1] == label and resolved.replace(os.sep, '/') != partner[path][0]:
                bad.append(f'{path}: {label} link {target} is not {partner[path][0]}')
    assert not bad, '\n'.join(bad)
