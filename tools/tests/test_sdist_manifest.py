"""Every file setup.py copies into sipi/_workbench is in the sdist.

The full Validate builds the wheel from the sdist; setup.py then copies listed
workbench files into sipi/_workbench, and a file MANIFEST.in leaves out stops
the build (run 52925116083: workbench/desktop/ami_local.py). Pull-request CI
builds from the source tree, so this reads MANIFEST.in with setuptools' own
template rules and checks the copy lists without building anything.
"""
import ast
from pathlib import Path

from setuptools.command.egg_info import FileList

ROOT = Path(__file__).resolve().parents[2]


def copied():
    """The workbench paths setup.py copies: the desktop tuple in _copies and UI_FILES."""
    tree = ast.parse((ROOT / 'setup.py').read_text(encoding='utf-8'))
    ui = desktop = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'UI_FILES' for t in node.targets):
            ui = ast.literal_eval(node.value)
        if isinstance(node, ast.Tuple) and all(isinstance(e, ast.Constant) for e in node.elts) and node.elts \
                and 'engine.py' in [e.value for e in node.elts]:
            desktop = ast.literal_eval(node)
    assert ui and desktop, 'setup.py copy lists not found'
    return [f'workbench/desktop/{name}' for name in desktop] + [f'workbench/ui/{name}' for name in ui]


def manifest(monkeypatch):
    monkeypatch.chdir(ROOT)
    files = FileList()
    files.findall()
    for line in (ROOT / 'MANIFEST.in').read_text(encoding='utf-8').splitlines():
        if line.strip() and not line.lstrip().startswith('#'):
            files.process_template_line(line)
    return {Path(name).as_posix() for name in files.files}


def test_every_copied_workbench_file_is_in_the_sdist(monkeypatch):
    included = manifest(monkeypatch)
    paths = copied()
    assert 'workbench/desktop/ami_local.py' in paths and 'workbench/ui/ami.js' in paths
    missing = [path for path in paths if path not in included]
    assert not missing, f'MANIFEST.in leaves out files setup.py copies into sipi/_workbench: {missing}'
