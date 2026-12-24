"""Every UI file a served page can load is served by the offline workbench and packed in the wheel.

The native server (workbench/desktop/main.py STATIC) and the wheel (setup.py UI_FILES) each keep
an explicit list of UI files; the browser build copies the whole ui/ folder instead. A module
missing from the lists loads in the browser but fails in the installed and desktop app, and with
it every page that imports it (2026-12-24: materials.js, ibis.js and tables.js were missing, so
the module shell and Saved analysis did not open). Starting from the HTML pages the server
serves, this follows <script src>, <link href>, <img src> and every static and dynamic ES
module import to the files they reach, and requires each in both lists. No server is started.
"""
import ast
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / 'workbench' / 'ui'
sys.path.insert(0, str(ROOT / 'workbench' / 'desktop'))
from main import STATIC  # noqa: E402

ASSET = re.compile(r'''(?:src|href)\s*=\s*["']\./([\w./-]+\.(?:js|css|svg))["']''')
IMPORT = re.compile(r'''(?:\bfrom\s*|\bimport\s*\(\s*|^\s*import\s+)["']\./([\w./-]+\.js)["']''', re.M)


def ui_files():
    """setup.py's UI_FILES tuple, read without running setup()."""
    tree = ast.parse((ROOT / 'setup.py').read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'UI_FILES' for t in node.targets):
            return set(ast.literal_eval(node.value))
    raise AssertionError('setup.py has no UI_FILES')


def reachable():
    pages = sorted(name for name in STATIC.values() if name.endswith('.html'))
    seen, todo = set(pages), list(pages)
    while todo:
        name = todo.pop()
        text = (UI / name).read_text(encoding='utf-8')
        found = set(ASSET.findall(text)) if name.endswith('.html') else set()
        if name.endswith('.js') or name.endswith('.html'):
            found |= set(IMPORT.findall(text))
        for target in sorted(found - seen):
            assert (UI / target).is_file(), f'{name} refers to a missing file {target}'
            seen.add(target)
            todo.append(target)
    return seen


def test_the_walk_finds_the_module_graph():
    files = reachable()
    # The shell and Saved analysis reach their modules through imports, not only through tags.
    assert {'sipi.html', 'shell.js', 'channel.js', 'eye.js', 'saved.html', 'saved.js'} <= files
    assert all((UI / name).is_file() for name in files)


def test_every_reachable_ui_file_is_served_by_the_offline_workbench():
    missing = sorted(reachable() - set(STATIC.values()))
    assert missing == [], f'add to workbench/desktop/main.py STATIC: {missing}'


def test_every_reachable_ui_file_is_in_the_wheel():
    missing = sorted(reachable() - ui_files())
    assert missing == [], f'add to setup.py UI_FILES: {missing}'
