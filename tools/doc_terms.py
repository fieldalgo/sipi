# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Keep the Korean documents on the standard terms of the glossary.

The glossary (``docs/locales/ko/pages/packages/sipi/glossary.md``) has one table
row per concept: English term, standard Korean term, the Korean variants not to
use, a one-line definition and related pages. ``--check`` reports every variant
that appears in the prose of a Korean document (fenced code blocks, inline code,
link targets and HTML comments are ignored, and so are the glossary pages
themselves). ``--fix`` replaces each variant by the standard term and adjusts a
following particle (을/를, 은/는, 이/가, 과/와, 으로/로) to the new word's final
sound. The English glossary must list the same English terms, standard terms and
variants, in the same order.

    python tools/doc_terms.py --check
    python tools/doc_terms.py --fix
"""
import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
GLOSSARY_KO = 'docs/locales/ko/pages/packages/sipi/glossary.md'
GLOSSARY_EN = 'docs/packages/sipi/glossary.md'
KO_PAGES = 'docs/locales/ko/pages/'
CODE = re.compile(r'`[^`\n]*`')
LINK_TARGET = re.compile(r'\]\([^)\n]*\)')
COMMENT = re.compile(r'<!--.*?-->', re.S)
FENCE = re.compile(r'^[ \t]*(```|~~~)')
# (after a final consonant, after a vowel); 으로/로 is handled separately.
PARTICLES = (('을', '를'), ('은', '는'), ('이', '가'), ('과', '와'))


def markdown_files(root=ROOT):
    try:
        out = subprocess.run(['git', 'ls-files', '-z', '*.md'], cwd=root, check=True,
                             capture_output=True).stdout.decode('utf-8')
        return sorted(p for p in out.split('\0') if p and (root / p).is_file())
    except (OSError, subprocess.CalledProcessError):
        return sorted(p.relative_to(root).as_posix() for p in root.rglob('*.md')
                      if '.git' not in p.parts)


def korean_documents(files):
    return [p for p in files if (p.startswith(KO_PAGES) or p.endswith('.ko.md'))
            and p != GLOSSARY_KO]


def _cells(line):
    return [cell.strip() for cell in line.strip().strip('|').split('|')]


def glossary_rows(text):
    """(english, standard, variants) of each table row whose third column lists variants."""
    rows = []
    for line in text.splitlines():
        if not line.startswith('|') or set(line) <= set('|-: '):
            continue
        cells = _cells(line)
        if len(cells) < 5 or not cells[1].startswith('`'):
            continue  # header
        english = cells[0]
        standard = CODE.findall(cells[1])
        variants = [v[1:-1] for v in CODE.findall(cells[2])]
        if len(standard) != 1:
            raise ValueError(f'glossary row needs one standard term: {line}')
        rows.append((english, standard[0][1:-1], tuple(variants)))
    return rows


def replacements(rows):
    """Variant -> standard, longest variant first so that a longer one is matched before its prefix."""
    found = {}
    for _, standard, variants in rows:
        for variant in variants:
            if variant in found and found[variant] != standard:
                raise ValueError(f'variant {variant!r} has two standard terms')
            found[variant] = standard
    return dict(sorted(found.items(), key=lambda item: (-len(item[0]), item[0])))


def _final(word):
    """'none', 'rieul' or 'other' for the final consonant of the last Hangul syllable of a word."""
    last = word.rstrip()[-1:]
    if not last or not '가' <= last <= '힣':
        return 'none'  # Latin endings such as 'odd 모드' are not expected; treat as a vowel
    jong = (ord(last) - 0xAC00) % 28
    return 'none' if jong == 0 else ('rieul' if jong == 8 else 'other')


def _hangul(ch):
    return '가' <= ch <= '힣'


def _particle(standard, rest):
    """Return (old particle length, new particle) for the particle at the start of rest, or None."""
    final = _final(standard)
    for consonant, vowel in PARTICLES:
        for old in (consonant, vowel):
            if rest.startswith(old) and not _hangul(rest[len(old):len(old) + 1]):
                return len(old), consonant if final != 'none' else vowel
    for old in ('으로', '로'):
        if rest.startswith(old) and not _hangul(rest[len(old):len(old) + 1]):
            return len(old), '으로' if final == 'other' else '로'
    return None


def _prose_spans(text):
    """(start, end) of the parts of a Markdown text outside code, link targets and comments."""
    masked = [False] * len(text)
    position, fenced = 0, False
    for line in text.splitlines(keepends=True):
        if FENCE.match(line):
            fenced = not fenced
            masked[position:position + len(line)] = [True] * len(line)
        elif fenced:
            masked[position:position + len(line)] = [True] * len(line)
        position += len(line)
    for pattern in (CODE, LINK_TARGET, COMMENT):
        for match in pattern.finditer(text):
            masked[match.start():match.end()] = [True] * (match.end() - match.start())
    return masked


def find(text, table):
    """(offset, variant, standard) of every variant in the prose of text."""
    masked = _prose_spans(text)
    taken = [False] * len(text)
    found = []
    for variant, standard in table.items():
        start = text.find(variant)
        while start != -1:
            end = start + len(variant)
            if not any(masked[start:end]) and not any(taken[start:end]):
                taken[start:end] = [True] * len(variant)
                found.append((start, variant, standard))
            start = text.find(variant, start + 1)
    return sorted(found)


def fix_text(text, table):
    out, last = [], 0
    for start, variant, standard in find(text, table):
        if start < last:
            continue
        out.append(text[last:start])
        out.append(standard)
        last = start + len(variant)
        particle = _particle(standard, text[last:])
        if particle is not None:
            out.append(particle[1])
            last += particle[0]
    out.append(text[last:])
    return ''.join(out)


def load_table(root=ROOT):
    ko = glossary_rows((root / GLOSSARY_KO).read_text(encoding='utf-8'))
    en = glossary_rows((root / GLOSSARY_EN).read_text(encoding='utf-8'))
    if [row[1:] for row in en] != [row[1:] for row in ko] or len(en) != len(ko):
        raise ValueError('the English and Korean glossaries list different terms')
    return replacements(ko)


def problems(root=ROOT, files=None):
    table = load_table(root)
    found = []
    for path in korean_documents(files if files is not None else markdown_files(root)):
        text = (root / path).read_text(encoding='utf-8')
        for start, variant, standard in find(text, table):
            line = text.count('\n', 0, start) + 1
            found.append(f'{path}:{line}: {variant!r} -> {standard!r}')
    return found


def fix(root=ROOT, files=None):
    table = load_table(root)
    changed = {}
    for path in korean_documents(files if files is not None else markdown_files(root)):
        text = (root / path).read_text(encoding='utf-8')
        count = len(find(text, table))
        if count:
            (root / path).write_text(fix_text(text, table), encoding='utf-8')
            changed[path] = count
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true', help='report variants; exit 1 if any')
    group.add_argument('--fix', action='store_true', help='replace variants by the standard terms')
    args = parser.parse_args(argv)
    if args.check:
        found = problems()
        print('\n'.join(found) if found else 'Korean documents use the glossary terms.')
        return 1 if found else 0
    changed = fix()
    for path, count in changed.items():
        print(f'{path}: {count}')
    print(f'{sum(changed.values())} replacements in {len(changed)} documents')
    return 0


if __name__ == '__main__':
    sys.exit(main())
