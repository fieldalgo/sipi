# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Run the Python examples of README.md and docs/ (English and Korean) and examples/sipi.

Every fenced ``python``/``py`` block is run. The blocks of one page run in order in one
namespace, in a fresh temporary working directory, so a later block may use the names of an
earlier one. A block is left out only when the line just before its fence is the marker::

    <!-- example: not run, <reason> -->

which Markdown does not render. A Korean page whose runnable blocks are the same code as its
English page, in the same order, is not run again: the identical code is already run once
(``test_korean_pages_run_or_match_english`` checks the pairing). The installed-artifact
runner copies README.md, docs/ and examples/ beside the tests, so the examples run against the
installed wheels there; the source suite (``tests/sipi``) does not collect this directory.

Each script of examples/sipi runs as ``__main__`` in its own temporary working directory.
"""
import runpy
from pathlib import Path
import re
import pytest

ROOT = Path(__file__).resolve().parents[2]
FENCE = re.compile(r'^([ \t]*)```(python|py)[ \t]*$')
CLOSE = re.compile(r'^[ \t]*```[ \t]*$')
MARKER = re.compile(r'^[ \t]*<!-- example: not run, (\S.*\S) -->[ \t]*$')
KOREAN = 'docs/locales/ko/pages/'


def pages():
    found = [ROOT / 'README.md', *sorted((ROOT / 'docs').rglob('*.md'))]
    return [path.relative_to(ROOT).as_posix() for path in found if path.is_file()]


def blocks(page):
    """(line, code, reason or None) of every Python block of a page, in order."""
    lines = (ROOT / page).read_text(encoding='utf-8').splitlines()
    found, i = [], 0
    while i < len(lines):
        match = FENCE.match(lines[i])
        if match:
            indent, body, j = len(match.group(1)), [], i + 1
            while not CLOSE.match(lines[j]):
                body.append(lines[j][indent:])
                j += 1
            marker = MARKER.match(lines[i - 1]) if i else None
            found.append((i + 1, '\n'.join(body) + '\n', marker.group(1) if marker else None))
            i = j
        i += 1
    return found


def english(page):
    """The English page of a Korean one, or None for an English page."""
    if page.startswith(KOREAN):
        return 'docs/' + page[len(KOREAN):]
    if page.endswith('.ko.md'):
        return page[:-len('.ko.md')] + '.md'
    return None


def runnable(page):
    return [(line, code) for line, code, reason in blocks(page) if reason is None]


def collected():
    """The pages whose examples run: each English page, and each Korean page whose code differs."""
    result = []
    for page in pages():
        code = [code for _, code in runnable(page)]
        if not code:
            continue
        source = english(page)
        if source is not None and (ROOT / source).is_file() and \
                [c for _, c in runnable(source)] == code:
            continue
        result.append(page)
    return result


PAGES = collected()


@pytest.mark.parametrize('page', PAGES, ids=PAGES)
def test_examples_run(page, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    namespace = {'__name__': '__main__'}
    for line, code in runnable(page):
        exec(compile(code, f'{page}:{line}', 'exec'), namespace)


SCRIPTS = sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / 'examples/sipi').glob('*.py'))


@pytest.mark.parametrize('script', SCRIPTS, ids=SCRIPTS)
def test_example_scripts_run(script, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runpy.run_path(str(ROOT / script), run_name='__main__')


def test_the_pages_are_found_and_markers_are_well_formed():
    assert 'README.md' in PAGES and len(PAGES) > 300 and len(SCRIPTS) >= 16
    for page in pages():
        text = (ROOT / page).read_text(encoding='utf-8').splitlines()
        for number, line in enumerate(text):
            if line.lstrip().startswith('<!-- example'):
                # A marker names its reason and stands just before a Python block.
                assert MARKER.match(line) and number + 1 < len(text) and FENCE.match(text[number + 1]), \
                    f'{page}:{number + 1}'


def test_korean_pages_run_or_match_english():
    for page in pages():
        source = english(page)
        if source is None or not runnable(page):
            continue
        same = (ROOT / source).is_file() and runnable(source) and \
            [c for _, c in runnable(source)] == [c for _, c in runnable(page)]
        assert (page in PAGES) != bool(same), page
        # A block left out in Korean is left out in English too, and the other way round.
        if (ROOT / source).is_file():
            reasons = [reason is None for _, _, reason in blocks(source)]
            if len(reasons) == len(blocks(page)):
                assert reasons == [reason is None for _, _, reason in blocks(page)], page


def test_the_marker_and_fence_parser():
    assert FENCE.match('```python') and FENCE.match('  ```py ') and not FENCE.match('```pycon')
    assert MARKER.match('<!-- example: not run, needs a 3D solve of hours -->').group(1) == \
        'needs a 3D solve of hours'
    assert not MARKER.match('<!-- example: not run -->')
