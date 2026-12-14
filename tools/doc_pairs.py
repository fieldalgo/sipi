# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Keep every English/Korean document pair structurally the same.

Pairs are those of ``tools/doc_language_links.py``. For each pair ``--check``
compares, outside HTML comments:

- the sequence of heading levels;
- the fenced code blocks: their number, their info strings, and their code with
  ``#`` comments and trailing blanks removed (comments may be translated; a
  ``text`` or unlabelled block is compared by count only, since diagrams and
  sample output may be translated);
- the tables: their number and the number of rows of each.

A Korean page is a full translation of its English page, so these must match.
``KNOWN`` lists the pairs that still differ, with the reason; a listed pair that
now matches is reported too, so the list only shrinks.

    python tools/doc_pairs.py --check
    python tools/doc_pairs.py --report   # every difference, including KNOWN pairs
"""
import argparse
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doc_language_links as dl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COMMENT = re.compile(r'<!--.*?-->', re.S)
FENCE = re.compile(r'^(\s*)(`{3,}|~{3,})(.*)$')
TABLE_RULE = re.compile(r'^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$')
COMPARED = {'python', 'py', 'sh', 'bash', 'shell', 'console', 'json', 'toml', 'yaml',
            'powershell', 'ps1', 'bat', 'cmd'}

# English page -> why its Korean page still differs. Remove an entry when fixed.
KNOWN = {
    'docs/packages/sipi/web_cost.md': 'Korean page is being rebuilt on the codex/pdn-target-bands stack; translate after it lands',
    'tools/accuracy_order/README.md': 'Korean page is being rebuilt on the codex/pdn-target-bands stack; translate after it lands',
    'workbench/COST.md': 'Korean page is being rebuilt on the codex/pdn-target-bands stack; translate after it lands',
    'workbench/THIRD_PARTY.md': 'Korean page is being rebuilt on the codex/pdn-target-bands stack; translate after it lands',
}


def strip_comments(code, info):
    out = []
    for line in code.split('\n'):
        if info not in {'json', 'bat', 'cmd'}:
            line = re.sub(r'(^|\s)#(?![!]).*$', '', line)
        if line.strip():
            out.append(line.rstrip())
    return '\n'.join(out)


def structure(text):
    text = COMMENT.sub('', text)
    heads, blocks, tables = [], [], []
    lines = text.split('\n')
    i = 0
    rows = 0
    while i < len(lines):
        line = lines[i]
        m = FENCE.match(line)
        if m:
            fence, info = m.group(2), m.group(3).strip().split(' ')[0].lower()
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence):
                body.append(lines[i])
                i += 1
            if rows:
                tables.append(rows)
                rows = 0
            code = '\n'.join(body)
            blocks.append((info, strip_comments(code, info) if info in COMPARED else None))
            i += 1
            continue
        h = re.match(r'^(#{1,6}) \S', line)
        if h:
            heads.append(len(h.group(1)))
        if line.strip().startswith('|') and line.strip().endswith('|'):
            if not TABLE_RULE.match(line):
                rows += 1
        elif rows:
            tables.append(rows)
            rows = 0
        i += 1
    if rows:
        tables.append(rows)
    return heads, blocks, tables


def compare(en_text, ko_text):
    he, be, te = structure(en_text)
    hk, bk, tk = structure(ko_text)
    problems = []
    if he != hk:
        problems.append(f'headings {len(he)} vs {len(hk)}' if len(he) != len(hk)
                        else 'heading levels differ')
    if len(be) != len(bk):
        problems.append(f'code blocks {len(be)} vs {len(bk)}')
    else:
        for n, (a, b) in enumerate(zip(be, bk), 1):
            if a[0] != b[0]:
                problems.append(f'code block {n} is `{a[0]}` vs `{b[0]}`')
            elif a[1] != b[1]:
                problems.append(f'code block {n} differs')
    if te != tk:
        problems.append(f'tables {te} vs {tk}')
    return problems


def check(root=ROOT):
    found = {}
    for en in dl.markdown_files(root):
        if en.endswith('.ko.md') or en.startswith(dl.KO_PAGES):
            continue
        ko = dl.counterpart(en)[0]
        if not (root / ko).is_file():
            continue
        problems = compare((root / en).read_text(encoding='utf-8'),
                           (root / ko).read_text(encoding='utf-8'))
        if problems:
            found[en] = problems
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='report new differences; exit 1 if any')
    mode.add_argument('--report', action='store_true', help='list every difference')
    args = parser.parse_args(argv)
    found = check()
    bad = []
    for en, problems in sorted(found.items()):
        if args.report or en not in KNOWN:
            bad.append(f'{en} <-> {dl.counterpart(en)[0]}: ' + '; '.join(problems))
    if args.check:
        bad += [f'{en}: listed in KNOWN but now matches its Korean page; remove it'
                for en in sorted(set(KNOWN) - set(found))]
    for line in bad:
        print(line, file=sys.stderr)
    if args.check and not bad:
        print(f'English and Korean pairs match in structure ({len(KNOWN)} known differences).')
    return 1 if (bad and args.check) else 0


if __name__ == '__main__':
    sys.exit(main())
