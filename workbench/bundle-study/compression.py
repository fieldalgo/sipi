"""Transfer size of staged files under gzip and brotli (investigation only).

    python workbench/bundle-study/compression.py FILE... [--json]

Wheels are already deflate-compressed zips; the script also reports a wheel
repacked without compression (ZIP_STORED) and then brotli-compressed, which is
what an HTTP layer could send if the files were not pre-zipped.
Requires the `brotli` package.
"""
import gzip
import io
import json
import sys
import zipfile
from pathlib import Path

import brotli


def stored(data):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as source, zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as target:
        for info in source.infolist():
            target.writestr(info.filename, source.read(info), compress_type=zipfile.ZIP_STORED)
    return out.getvalue()


def sizes(path):
    data = Path(path).read_bytes()
    row = {'file': Path(path).name, 'bytes': len(data),
           'gzip9': len(gzip.compress(data, 9)), 'brotli11': len(brotli.compress(data, quality=11))}
    if path.endswith('.whl') or path.endswith('.zip'):
        raw = stored(data)
        row['stored_bytes'] = len(raw)
        row['stored_brotli11'] = len(brotli.compress(raw, quality=11))
    return row


if __name__ == '__main__':
    rows = [sizes(p) for p in sys.argv[1:] if not p.startswith('--')]
    if '--json' in sys.argv:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            extra = f" stored {r['stored_bytes']/1e6:6.2f} stored+br {r['stored_brotli11']/1e6:6.2f}" if 'stored_bytes' in r else ''
            print(f"{r['file'][:44]:44} {r['bytes']/1e6:6.2f} gz {r['gzip9']/1e6:6.2f} br {r['brotli11']/1e6:6.2f}{extra}")
        for key in ('bytes', 'gzip9', 'brotli11'):
            print(key, round(sum(r[key] for r in rows) / 1e6, 2))
        print('best per file', round(sum(min(r['brotli11'], r.get('stored_brotli11', 1e18)) for r in rows) / 1e6, 2))
