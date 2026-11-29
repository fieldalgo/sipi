# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Keep every English/Korean document pair linked to its counterpart at the top.

Pairs are ``X.md`` <-> ``X.ko.md`` and ``docs/packages/...`` <->
``docs/locales/ko/pages/packages/...``. Line 3 of each paired document (after the
``# Title`` and a blank line) starts with ``[한국어](relative)`` or
``[English](relative)``. ``--fix`` rewrites the documents idempotently: absolute
GitHub language links become relative, old ``**English** | [한국어](...)``
switcher lines and stand-alone language-link lines elsewhere move to line 3, and
a navigation line that began with the language link keeps its other links.
Body text is not otherwise changed. ``--check`` reports what ``--fix`` would
change and any link that does not resolve.

    python tools/doc_language_links.py --check
    python tools/doc_language_links.py --fix
"""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
KO_PAGES = 'docs/locales/ko/pages/'
# Documents deliberately kept in one language; a new unpaired document must be added here.
UNPAIRED = frozenset({
    'AGENTS.md',
    'CHANGELOG.md',  # each entry is bilingual
    'CONTRIBUTING.md',
    'README.md',
    'docs/third-party.md',
    'workbench/PYTHON_NOTICES.md',
})
LINK = re.compile(r'\[(English|한국어)\]\(([^)\s]*)\)')
ABSOLUTE = 'https://github.com/fieldalgo/sipi/blob/main/'


def markdown_files(root=ROOT):
    try:
        out = subprocess.run(['git', 'ls-files', '-z', '*.md'], cwd=root, check=True,
                             capture_output=True).stdout.decode('utf-8')
        return sorted(p for p in out.split('\0') if p and (root / p).is_file())
    except (OSError, subprocess.CalledProcessError):
        return sorted(p.relative_to(root).as_posix() for p in root.rglob('*.md')
                      if '.git' not in p.parts)


def counterpart(path):
    """Return (counterpart path, label of the link to it, label of this document)."""
    if path.endswith('.ko.md'):
        return path[:-len('.ko.md')] + '.md', 'English', '한국어'
    if path.startswith(KO_PAGES):
        return 'docs/' + path[len(KO_PAGES):], 'English', '한국어'
    if path.startswith('docs/packages/'):
        return KO_PAGES + path[len('docs/'):], '한국어', 'English'
    return path[:-len('.md')] + '.ko.md', '한국어', 'English'


def pairs(files):
    present = set(files)
    return {p: counterpart(p)[:2] for p in files if counterpart(p)[0] in present}


def top_link(path):
    other, label, _ = counterpart(path)
    rel = os.path.relpath(other, os.path.dirname(path) or '.').replace(os.sep, '/')
    return f'[{label}]({rel})'


def fix_text(path, text):
    """Return ``text`` with the counterpart link on line 3 (idempotent)."""
    _, label, current = counterpart(path)
    link = top_link(path)
    any_link = rf'\[{re.escape(label)}\]\([^)\s]*\)'
    switcher = re.compile(rf'^(?:{any_link}(?: \| \*\*{current}\*\*)?|\*\*{current}\*\* \| {any_link})\s*$')
    leading = re.compile(rf'^{any_link} ·\s?')
    lines = text.split('\n')
    if not (len(lines) > 1 and lines[0].startswith('# ') and lines[1] == ''):
        raise ValueError(f'{path}: expected "# Title" and a blank line')
    rest = lines[2:]
    if rest and re.match(any_link, rest[0]):
        first = re.sub(rf'^{any_link}(?: \| \*\*{current}\*\*)?', lambda _: link, rest[0], count=1)
        rest = rest[1:]
    elif rest and switcher.match(rest[0]):
        first, rest = link, rest[1:]
    else:
        first, rest = link, [''] + rest
    body = []
    i = 0
    while i < len(rest):
        line = rest[i]
        if switcher.match(line):  # moved to line 3
            if body and body[-1].endswith(' ·'):
                body[-1] = body[-1][:-2]
            elif i + 2 < len(rest) and rest[i + 1] == '':
                i += 1
            elif body and body[-1] == '':
                body.pop()
            i += 1
            continue
        match = leading.match(line)
        if match:
            line = line[match.end():]
            if not line.strip():
                i += 1
                continue
        line = re.sub(rf'\[{re.escape(label)}\]\({re.escape(ABSOLUTE)}[^)\s]*\)', lambda _: link, line)
        body.append(line)
        i += 1
    return '\n'.join(lines[:2] + [first] + body)


def problems(root=ROOT, files=None):
    files = markdown_files(root) if files is None else files
    paired = pairs(files)
    found = []
    unpaired = set(files) - set(paired)
    if unpaired != UNPAIRED:
        found.append(f'unpaired documents {sorted(unpaired)} != declared {sorted(UNPAIRED)}')
    for path in files:
        text = (root / path).read_text(encoding='utf-8')
        if path in paired:
            try:
                if fix_text(path, text) != text:
                    found.append(f'{path}: --fix would change it')
            except ValueError as error:
                found.append(str(error))
            lines = text.split('\n')
            if not (len(lines) > 2 and lines[2].startswith(top_link(path))):
                found.append(f'{path}: line 3 should start with {top_link(path)}')
        for label, target in LINK.findall(text):
            if '://' in target:
                if path in paired:  # unpaired notices may cite a pinned upstream page
                    found.append(f'{path}: absolute {label} link {target}')
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), target.split('#')[0]))
            resolved = resolved.replace(os.sep, '/')
            if not (root / resolved).is_file():
                found.append(f'{path}: missing {label} target {target}')
            elif path in paired and paired[path][1] == label and resolved != paired[path][0]:
                found.append(f'{path}: {label} link {target} is not {paired[path][0]}')
    return found


def fix(root=ROOT):
    files = markdown_files(root)
    changed = []
    for path in pairs(files):
        file = root / path
        text = file.read_text(encoding='utf-8')
        new = fix_text(path, text)
        if new != text:
            file.write_text(new, encoding='utf-8')
            changed.append(path)
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--fix', action='store_true', help='rewrite documents in place')
    mode.add_argument('--check', action='store_true', help='report problems; exit 1 if any')
    args = parser.parse_args(argv)
    if args.fix:
        changed = fix()
        print(f'{len(changed)} documents changed')
    found = problems()
    for line in found:
        print(line, file=sys.stderr)
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
