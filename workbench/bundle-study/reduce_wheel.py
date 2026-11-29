"""Write a reduced copy of a package wheel for measurement (investigation only).

    python workbench/bundle-study/reduce_wheel.py WHEEL OUT.whl --mode strip|imported [--trace trace.json] [--stored]

strip     drop tests/ and the subpackages that no browser action imports
          (decided from a trace: any top-level subpackage absent from its union).
imported  keep only the modules a trace saw imported, their packages' data files
          (non-code files outside tests/), the shared libraries (*.libs) and dist-info.
--stored  write the zip without compression (for HTTP brotli measurements).

The output keeps the original file name so Pyodide accepts it, but its RECORD is
not rewritten: it is a measurement artefact, not a distributable wheel.
"""
import argparse
import json
import zipfile

PREFIX = '/lib/python3.13/site-packages/'


def plan(names, mode, trace, package):
    union = set(trace['union']) if trace else set()
    used_top = {m.split('.')[1] for m in union if m.startswith(package + '.') and m.count('.') >= 1}
    imported = {f[len(PREFIX):] for f in trace['files']} if trace else set()
    imported_dirs = {n.rsplit('/', 1)[0] for n in imported}
    keep = []
    for name in names:
        parts = name.split('/')
        if '/tests/' in name or name.endswith('/tests'):
            continue
        if parts[0] != package:  # dist-info and package.libs
            keep.append(name)
            continue
        if len(parts) > 2 and parts[1] not in used_top:
            continue
        if mode == 'strip':
            keep.append(name)
        elif name in imported or len(parts) == 2:
            keep.append(name)
        elif not name.endswith(('.py', '.so', '.pyi', '.pxd', '.pyx', '.c', '.h')) and name.rsplit('/', 1)[0] in imported_dirs:
            keep.append(name)  # data next to an imported module
    return keep


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('wheel')
    parser.add_argument('out')
    parser.add_argument('--mode', choices=['strip', 'imported'], required=True)
    parser.add_argument('--trace')
    parser.add_argument('--package', default='scipy')
    parser.add_argument('--stored', action='store_true')
    args = parser.parse_args()
    trace = json.load(open(args.trace)) if args.trace else None
    with zipfile.ZipFile(args.wheel) as source:
        names = [i.filename for i in source.infolist() if not i.is_dir()]
        keep = plan(names, args.mode, trace, args.package)
        method = zipfile.ZIP_STORED if args.stored else zipfile.ZIP_DEFLATED
        with zipfile.ZipFile(args.out, 'w', method, compresslevel=None if args.stored else 9) as target:
            for name in keep:
                target.writestr(source.getinfo(name), source.read(name), compress_type=method)
    print(json.dumps({'kept_files': len(keep), 'dropped_files': len(names) - len(keep), 'out': args.out}))
