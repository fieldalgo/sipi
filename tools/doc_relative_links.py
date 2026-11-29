# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Keep links between this repository's documents relative.

``--fix`` rewrites Markdown links of the form
``](https://github.com/fieldalgo/sipi/blob/main/PATH#anchor)`` and the same with
``tree/main`` to a path relative to the linking document, when PATH exists in the
checkout. Only the link target changes; link text and body stay as they are, and
rerunning changes nothing. Links to other repositories and links pinned to a commit
are left alone. ``README.md`` is excluded: it is the PyPI description, whose links
must stay absolute (``tools/check_release.py``).

``--check`` reports any remaining same-repository ``main`` link outside the excluded
files and any relative link (outside code blocks) whose target does not exist.

    python tools/doc_relative_links.py --check
    python tools/doc_relative_links.py --fix
"""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
# Files whose same-repository links stay absolute: the PyPI description (pyproject readme).
EXCLUDED = frozenset({'README.md'})
ABSOLUTE = re.compile(r'\]\(https://github\.com/fieldalgo/sipi/(?:blob|tree)/main/([^)\s#]*)(#[^)\s]*)?\)')
LINK = re.compile(r'\]\(([^)\s]+)\)')
FENCE = re.compile(r'^(```|~~~).*?^\1', re.M | re.S)


def markdown_files(root=ROOT):
    try:
        out = subprocess.run(['git', 'ls-files', '-z', '*.md'], cwd=root, check=True,
                             capture_output=True).stdout.decode('utf-8')
        return sorted(p for p in out.split('\0') if p and (root / p).is_file())
    except (OSError, subprocess.CalledProcessError):
        return sorted(p.relative_to(root).as_posix() for p in root.rglob('*.md')
                      if '.git' not in p.parts)


def fix_text(path, text, root=ROOT):
    """Return ``text`` with same-repository ``main`` links made relative (idempotent)."""
    if path in EXCLUDED:
        return text

    def relative(match):
        target, anchor = match.group(1).rstrip('/'), match.group(2) or ''
        if not (root / target).exists():
            return match.group(0)
        rel = os.path.relpath(target or '.', os.path.dirname(path) or '.').replace(os.sep, '/')
        return f']({rel}{anchor})'

    return ABSOLUTE.sub(relative, text)


def problems(root=ROOT, files=None):
    files = markdown_files(root) if files is None else files
    found = []
    for path in files:
        text = (root / path).read_text(encoding='utf-8')
        if path not in EXCLUDED:
            for match in ABSOLUTE.finditer(text):
                found.append(f'{path}: absolute same-repository link {match.group(0)[2:-1]}')
        for target in LINK.findall(FENCE.sub('', text)):
            if '://' in target or target.startswith(('#', 'mailto:')):
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), target.split('#')[0]))
            if not (root / resolved).exists():
                found.append(f'{path}: missing link target {target}')
    return found


def fix(root=ROOT):
    changed = {}
    for path in markdown_files(root):
        file = root / path
        text = file.read_text(encoding='utf-8')
        new = fix_text(path, text, root)
        if new != text:
            file.write_text(new, encoding='utf-8')
            changed[path] = len(ABSOLUTE.findall(text)) - len(ABSOLUTE.findall(new))
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--fix', action='store_true', help='rewrite documents in place')
    mode.add_argument('--check', action='store_true', help='report problems; exit 1 if any')
    args = parser.parse_args(argv)
    if args.fix:
        changed = fix()
        print(f'{sum(changed.values())} links in {len(changed)} documents changed')
    found = problems()
    for line in found:
        print(line, file=sys.stderr)
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
