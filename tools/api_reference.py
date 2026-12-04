# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Generate the public API reference of ``sipi`` and report gaps in its docstrings.

Every name of ``sipi.__all__`` gets an entry with its signature, the first paragraph
of its own docstring, the units the docstring names and the documentation page that
mentions it most. The English page (``docs/packages/sipi/api.md``) carries the
docstring text; the Korean page keeps names and signatures and links each name to
the Korean page that describes it. Only the standard library (``inspect``) is used.

    python tools/api_reference.py --check     # exit 1 if a page is out of date
    python tools/api_reference.py --write     # regenerate both pages
    python tools/api_reference.py --gaps      # public names without a docstring or units

A class whose ``__doc__`` is the one a dataclass or named tuple generates from its
fields counts as having no docstring. A name needs units when a parameter name looks
like a physical quantity (width, frequency, resistance, ...) and its docstring names
no unit at all.
"""
import argparse
import inspect
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
EN_PAGE = 'docs/packages/sipi/api.md'
KO_PAGE = 'docs/locales/ko/pages/packages/sipi/api.md'
DOCS = 'docs/packages/sipi'
SKIP_PAGES = {'api.md', 'glossary.md'}
UNIT = re.compile(
    r'(?<![\w/])(?:mm|µm|um|nm|km|Hz|kHz|MHz|GHz|ns|ps|ohms?|Ω|ohm/m|F/m|pF|H/m|nH|S/m|'
    r'dB|rad|deg|degrees?|metres?|meters?|seconds?|hertz|farads?|henr(?:y|ies)|siemens|'
    r'volts?|amperes?|amps?|watts?|joules?|SI|dimensionless|unitless|per[- ]metre|per[- ]meter|'
    r'sqrt\(W\)|1/m)(?![\w])')
# A one-letter unit counts only after a number, "[", "in ", "is " or "are ", or alone in
# parentheses as in "(V)"; "(F, N, N)" is an array shape, not farads.
LETTER_UNIT = re.compile(r'(?:\d\s?|\[|\b(?:in|is|are)\s)(m|s|F|H|S|V|A|W|J)(?![\w])'
                         r'|\((m|s|F|H|S|V|A|W|J)\)')
QUANTITY = re.compile(
    r'(?:^|_)(?:width|height|thickness|gap|spacing|pitch|length|size|radius|offset|frequency|freq|'
    r'hz|conductivity|resistance|inductance|capacitance|conductance|voltage|current|impedance|'
    r'ohms?|time|period|dt|z_ref|eps|permittivity|permeability|roughness|x|y)(?:_|$)|_m$|^[RLGC]$')


def public_names(module):
    return list(module.__all__)


def own_doc(obj):
    """The object's own docstring, or '' when absent or generated from fields."""
    doc = obj.__dict__.get('__doc__') if inspect.isclass(obj) else getattr(obj, '__doc__', None)
    doc = inspect.cleandoc(doc) if isinstance(doc, str) else ''
    name = getattr(obj, '__name__', '')
    if name and re.match(re.escape(name) + r'\(', doc):
        return ''
    return doc


def first_paragraph(doc):
    return ' '.join(doc.split('\n\n', 1)[0].split()) if doc else ''


def signature(obj):
    try:
        text = str(inspect.signature(obj))
    except (TypeError, ValueError):
        return '(...)'
    return re.sub(r' at 0x[0-9a-fA-F]+', '', text)


def units(doc):
    seen = []
    matches = [(m.start(), m.group(0)) for m in UNIT.finditer(doc)]
    matches += [(m.start(), m.group(1) or m.group(2)) for m in LETTER_UNIT.finditer(doc)]
    for _, match in sorted(matches):
        if match not in seen:
            seen.append(match)
    return seen


def needs_units(obj):
    try:
        parameters = inspect.signature(obj).parameters
    except (TypeError, ValueError):
        return False
    return any(QUANTITY.search(name) for name in parameters)


def related_pages(root=ROOT):
    pages = {}
    for path in sorted((root / DOCS).glob('*.md')):
        if path.name not in SKIP_PAGES:
            pages[path.name] = path.read_text(encoding='utf-8')
    return pages


def related(name, pages):
    pattern = re.compile(r'(?<![\w.])' + re.escape(name) + r'(?!\w)')
    best, count = None, 0
    for page, text in pages.items():
        found = len(pattern.findall(text))
        if found > count:
            best, count = page, found
    return best


def entries(module, root=ROOT):
    pages = related_pages(root)
    found = []
    for name in public_names(module):
        obj = getattr(module, name)
        if callable(obj):
            kind = 'class' if inspect.isclass(obj) else 'function'
            doc = own_doc(obj)
            found.append(dict(
                name=name, kind=kind, module=obj.__module__, signature=name + signature(obj),
                summary=first_paragraph(doc), units=units(doc),
                missing_doc=not doc, missing_units=bool(doc) and needs_units(obj) and not units(doc),
                page=related(name, pages)))
        else:
            # The version string changes at every release; show its type only.
            shown = f'{name}: {type(obj).__name__}' if name == '__version__' else f'{name} = {obj!r}'
            found.append(dict(name=name, kind='constant', module=module.__name__,
                              signature=shown, summary='', units=[],
                              missing_doc=False, missing_units=False, page=related(name, pages)))
    return sorted(found, key=lambda e: (e['module'], e['name'].lower(), e['name']))


def _modules(found):
    order = []
    for entry in found:
        if entry['module'] not in order:
            order.append(entry['module'])
    return order


def render_en(found):
    lines = ['# Public API reference', '', '[한국어](../../locales/ko/pages/packages/sipi/api.md)', '',
             'Every name exported by `sipi` (`sipi.__all__`), grouped by the module that defines it,',
             'with its signature, the first paragraph of its docstring, the units the docstring',
             'names and the page that describes it. This page is generated by',
             '`python tools/api_reference.py --write` from the installed code; do not edit it by',
             'hand. Lengths are in metres and all quantities are SI unless a docstring says',
             'otherwise.', '',
             f'{len(found)} names in {len(_modules(found))} modules.', '']
    for module in _modules(found):
        lines += [f'## `{module}`', '']
        for e in (e for e in found if e['module'] == module):
            lines += [f'### `{e["name"]}`', '', '```text', e['signature'], '```', '']
            if e['summary']:
                lines += [e['summary'], '']
            elif e['kind'] != 'constant':
                lines += ['*No docstring.*', '']
            details = [f'{e["kind"].capitalize()}.']
            if e['units']:
                details.append('Units named: ' + ', '.join(e['units']) + '.')
            if e['page']:
                details.append(f'See [{e["page"][:-3]}]({e["page"]}).')
            lines += [' '.join(details), '']
    return '\n'.join(lines).rstrip('\n') + '\n'


def render_ko(found):
    kinds = {'class': '클래스', 'function': '함수', 'constant': '상수'}
    lines = ['# 공개 API 참조', '', '[English](../../../../../packages/sipi/api.md)', '',
             '`sipi`가 내보내는 모든 이름(`sipi.__all__`)을 정의한 모듈별로 모았습니다. 이름과',
             '시그니처는 코드 그대로이고, 설명은 각 이름을 다루는 한국어 문서로 연결합니다.',
             'docstring 원문은 [영문 페이지](../../../../../packages/sipi/api.md)에 있습니다.',
             '이 문서는 `python tools/api_reference.py --write`가 설치된 코드에서 만들므로 직접',
             '고치지 마세요. 개별 설명에서 별도 단위를 명시하지 않으면 길이는 미터이며',
             '모든 물리량은 SI 단위를 사용합니다.', '',
             f'모듈 {len(_modules(found))}개, 이름 {len(found)}개.', '']
    for module in _modules(found):
        lines += [f'## `{module}`', '']
        for e in (e for e in found if e['module'] == module):
            lines += [f'### `{e["name"]}`', '', '```text', e['signature'], '```', '']
            text = kinds[e['kind']] + '.'
            if e['page']:
                text += f' 설명: [{e["page"][:-3]}]({e["page"]}).'
            lines += [text, '']
    return '\n'.join(lines).rstrip('\n') + '\n'


def gaps(found):
    missing = [e['name'] for e in found if e['missing_doc']]
    unitless = [e['name'] for e in found if e['missing_units']]
    return missing, unitless


def _module():
    import sipi
    return sipi


def outdated(root=ROOT, module=None):
    found = entries(module or _module(), root)
    wrong = []
    for path, text in ((EN_PAGE, render_en(found)), (KO_PAGE, render_ko(found))):
        current = (root / path).read_text(encoding='utf-8') if (root / path).is_file() else None
        if current != text:
            wrong.append(path)
    return wrong


def write(root=ROOT, module=None):
    found = entries(module or _module(), root)
    (root / EN_PAGE).write_text(render_en(found), encoding='utf-8')
    (root / KO_PAGE).write_text(render_ko(found), encoding='utf-8')
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true', help='exit 1 if a generated page is out of date')
    group.add_argument('--write', action='store_true', help='regenerate the English and Korean pages')
    group.add_argument('--gaps', action='store_true', help='list names without a docstring or units')
    args = parser.parse_args(argv)
    if args.check:
        wrong = outdated()
        for path in wrong:
            print(f'{path} is out of date; run python tools/api_reference.py --write')
        return 1 if wrong else 0
    if args.write:
        found = write()
        print(f'{len(found)} names written to {EN_PAGE} and {KO_PAGE}')
        return 0
    missing, unitless = gaps(entries(_module()))
    print(f'No docstring ({len(missing)}):')
    print('\n'.join(f'  {name}' for name in missing))
    print(f'Docstring names no unit although a parameter is a physical quantity ({len(unitless)}):')
    print('\n'.join(f'  {name}' for name in unitless))
    return 0


if __name__ == '__main__':
    sys.exit(main())
