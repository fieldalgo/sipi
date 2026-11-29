"""Prototype only: copy a package and defer its module-level scipy imports.

    python workbench/bundle-study/lazy_patch.py SRC_PACKAGE_DIR OUT_DIR [--modules signal,optimize,...]

Each single-line `from scipy.<module> import a, b` at module level is replaced by
small wrapper functions that import on first call. This changes when scipy
submodules load, not what they compute. The output is a measurement copy; the
project source is not modified. A real change would edit the modules directly
(and keep isinstance/attribute uses in mind; the wrapper only supports calls).
"""
import argparse
import re
import shutil
from pathlib import Path

LINE = re.compile(r'^from scipy\.(?P<module>[a-z_.]+) import (?P<names>[A-Za-z_][A-Za-z_0-9, ]*)\s*$')


def patch(text, modules):
    out, changed = [], 0
    for line in text.splitlines(keepends=True):
        match = LINE.match(line)
        if match and match['module'].split('.')[0] in modules:
            for name in (n.strip() for n in match['names'].split(',')):
                out.append(f'def {name}(*args, **kwargs):  # deferred import (bundle-size prototype)\n'
                           f'    from scipy.{match["module"]} import {name} as _deferred\n'
                           f'    return _deferred(*args, **kwargs)\n')
            changed += 1
        else:
            out.append(line)
    return ''.join(out), changed


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source')
    parser.add_argument('out')
    parser.add_argument('--modules', default='signal,optimize,integrate,special,spatial,interpolate,stats')
    args = parser.parse_args()
    modules = set(args.modules.split(','))
    source, out = Path(args.source), Path(args.out)
    shutil.copytree(source, out, dirs_exist_ok=False)
    total = 0
    for path in out.rglob('*.py'):
        text, changed = patch(path.read_text(encoding='utf-8'), modules)
        if changed:
            path.write_text(text, encoding='utf-8')
            total += changed
    print(f'{total} import lines deferred')
