"""Break a wheel down by top-level subpackage (investigation only).

    python workbench/bundle-study/wheel_sizes.py WHEEL [--depth 2] [--json]

Reports compressed (in the wheel) and uncompressed bytes per subpackage, and
how much of each is native code (.so) versus Python, tests and data.
"""
import argparse
import collections
import json
import zipfile


def breakdown(path, depth=2):
    rows = collections.defaultdict(lambda: {'compressed': 0, 'uncompressed': 0, 'native': 0, 'tests': 0, 'files': 0})
    with zipfile.ZipFile(path) as wheel:
        for info in wheel.infolist():
            if info.is_dir():
                continue
            parts = info.filename.split('/')
            key = '.'.join(parts[:min(depth, len(parts) - 1)]) or parts[0]
            row = rows[key]
            row['compressed'] += info.compress_size
            row['uncompressed'] += info.file_size
            row['files'] += 1
            if info.filename.endswith('.so'):
                row['native'] += info.compress_size
            if '/tests/' in info.filename:
                row['tests'] += info.compress_size
    return dict(sorted(rows.items(), key=lambda kv: -kv[1]['compressed']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('wheel')
    parser.add_argument('--depth', type=int, default=2)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    rows = breakdown(args.wheel, args.depth)
    if args.json:
        print(json.dumps(rows, indent=1))
    else:
        total = sum(r['compressed'] for r in rows.values())
        print(f'{"subpackage":32} {"zip MB":>7} {"raw MB":>7} {"native":>7} {"tests":>7}')
        for key, r in rows.items():
            print(f'{key:32} {r["compressed"]/1e6:7.2f} {r["uncompressed"]/1e6:7.2f} {r["native"]/1e6:7.2f} {r["tests"]/1e6:7.2f}')
        print(f'{"total":32} {total/1e6:7.2f}')
