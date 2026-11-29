"""Compare a receipt exported by the web app with the `sipi run` receipt of the same file.

    python workbench/packaging/compare_receipts.py BROWSER.json CLI.json [--rel 1e-9] [--abs 1e-12]

Optional real-engine check. Export the result in the web app (for example
sipi-eye-result.json), save the analysis it came from, run
`sipi run sipi-eye.json --output cli.json` (add the --max-input-bytes the app names for a
large input) and pass both receipts here.

The receipt's `request` must be byte-identical (same canonical JSON). The execution is
compared value by value: every key, string, boolean and list length must match and every
number must agree within max(rel x max(|a|, |b|), abs). Between the browser engine
(WebAssembly) and a native `sipi run` the numerical libraries differ in the last digits:
a 41-frequency model line through an eye measured a largest relative difference of
1.4e-11 and a largest absolute one of 6.1e-15 over 10,891 numbers; the default rel = 1e-9
and abs = 1e-12 leave about 70x and 160x of room. On the same platform the receipts are
byte-identical. Exit status 0 when the receipts agree, 1 otherwise.
"""
import argparse
import json
import math
from pathlib import Path
import sys

REL, ABS = 1e-9, 1e-12


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def compare_values(a, b, rel=REL, abs_=ABS, path='execution'):
    """Differences between two JSON values: (problems, numbers compared, largest rel, largest abs)."""
    problems, stats = [], dict(numbers=0, max_rel=0.0, max_abs=0.0)

    def walk(x, y, where):
        if isinstance(x, bool) or isinstance(y, bool) or x is None or y is None or isinstance(x, str) or isinstance(y, str):
            if x != y or type(x) is not type(y):
                problems.append(f'{where}: {x!r} != {y!r}')
            return
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            stats['numbers'] += 1
            if not (math.isfinite(x) and math.isfinite(y)):
                if x != y:
                    problems.append(f'{where}: {x!r} != {y!r}')
                return
            diff = abs(x - y)
            scale = max(abs(x), abs(y))
            stats['max_abs'] = max(stats['max_abs'], diff)
            if scale:
                stats['max_rel'] = max(stats['max_rel'], diff / scale)
            if diff > max(rel * scale, abs_):
                problems.append(f'{where}: {x!r} vs {y!r} (difference {diff:.3g})')
            return
        if isinstance(x, dict) and isinstance(y, dict):
            if set(x) != set(y):
                problems.append(f'{where}: keys differ: {sorted(set(x) ^ set(y))}')
            for key in sorted(set(x) & set(y)):
                walk(x[key], y[key], f'{where}.{key}')
            return
        if isinstance(x, list) and isinstance(y, list):
            if len(x) != len(y):
                problems.append(f'{where}: {len(x)} != {len(y)} items')
            for i, (u, v) in enumerate(zip(x, y)):
                walk(u, v, f'{where}[{i}]')
            return
        problems.append(f'{where}: {type(x).__name__} != {type(y).__name__}')

    walk(a, b, path)
    return problems, stats


def compare_receipts(browser, cli, rel=REL, abs_=ABS):
    problems = []
    for name, receipt in (('browser', browser), ('cli', cli)):
        if not isinstance(receipt, dict) or receipt.get('schema') != 'sipi.execution-receipt/1':
            problems.append(f'{name}: not a sipi.execution-receipt/1')
    if problems:
        return problems, {}
    if canonical(browser.get('request')) != canonical(cli.get('request')):
        problems.append('request: not byte-identical (different input, controls or identity)')
    found, stats = compare_values(browser.get('execution'), cli.get('execution'), rel, abs_)
    return problems + found, stats


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('browser'); parser.add_argument('cli')
    parser.add_argument('--rel', type=float, default=REL); parser.add_argument('--abs', type=float, default=ABS)
    args = parser.parse_args(argv)
    load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
    problems, stats = compare_receipts(load(args.browser), load(args.cli), args.rel, args.abs)
    for line in problems[:50]:
        print(line)
    if len(problems) > 50:
        print(f'... {len(problems) - 50} more')
    print(json.dumps(dict(agree=not problems, rel=args.rel, abs=args.abs, **stats)))
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
