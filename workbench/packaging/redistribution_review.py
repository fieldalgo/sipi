"""The browser bundle's redistribution review, tied to exactly what was reviewed.

``browser.py`` writes one ``redistribution_review`` text into every staged manifest. A fixed
text would go on claiming a review after a later pin or notice change that it never covered,
so the text is written only when the staged bundle has the reviewed digest: the SHA-256 of the
canonical JSON of

- the third-party files (``runtime/*`` and the array-api-compat wheel) with their SHA-256,
- the NumPy, SciPy and Shapely wheels: version, SHA-256 and native file list,
- the supplemental notices, each entry as recorded (license, source and SHA-256 included),
- each staged SIPI, galerkin and Meshine wheel: its native files (none when reviewed) and the
  SHA-256 of its NOTICE text (line endings normalized to ``\\n`` so a Windows checkout gives
  the same digest).

Wheel file names, engine and shared commits, the adapters and ``notices.txt`` are left out: they
change with every engine commit, and the first-party notices they collect are covered above.

Any other bundle gets ``incomplete; internal validation only``. To record a new review, stage
the bundle, compare it, and set ``REVIEWED_DIGEST`` and ``REVIEW_TEXT`` together.
"""
import hashlib
import json
from pathlib import Path
import zipfile

INCOMPLETE = 'incomplete; internal validation only'
FIRST_PARTY_WHEELS = ('sipi', 'galerkin', 'meshine')
NUMERICAL = ('numpy', 'scipy', 'shapely')
REVIEWED_DIGEST = '92b8e6b37274850f2af918ec7b28bbfd6c222503149209765983b12e0d681de3'
REVIEW_TEXT = (
    'Internal review, not a legal review (2027-01-01). The browser bundle staged from SIPI main '
    '7462ee10 with openphysics 51fa5e89 was compared file by file with the browser release reviewed '
    'on 2026-12-04 (runtime manifest 3d816eed): the Pyodide 0.29.5 runtime and its licenses, the '
    'NumPy 2.2.5, SciPy 1.14.1 and Shapely 2.0.7 wheels with their 132 native files, '
    'array-api-compat 1.16.0 and the 23 supplemental notices are identical, so the GEOS source '
    'archive reviewed for that Shapely wheel still applies. The SIPI, galerkin and Meshine wheels '
    'are pure Python with no native files; galerkin\'s NOTICE adds PyAMG (MIT; the optional amg '
    'extra, not bundled) and the FMI 3.0.2 function types (BSD-2-Clause). This covers the browser '
    'bundle only; the Windows executable\'s review is incomplete.')


NATIVE_SUFFIXES = ('.so', '.wasm', '.pyd', '.dll', '.dylib', '.a')


def _first_party_wheel(path):
    with zipfile.ZipFile(path) as wheel:
        members = wheel.namelist()
        names = [n for n in members if n.endswith('.dist-info/licenses/NOTICE')]
        if len(names) != 1:
            raise ValueError(f'{path.name}: expected one dist-info/licenses/NOTICE')
        text = wheel.read(names[0]).decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
    native = sorted(n for n in members if n.lower().endswith(NATIVE_SUFFIXES))
    return dict(native_files=native, notice_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())


def reviewed_inputs(manifest, output):
    """The parts of a staged bundle that the review covers, as plain JSON."""
    output = Path(output)
    files = {path: row['sha256'] for path, row in sorted(manifest['files'].items())
             if path.startswith('runtime/') or path.startswith('wheels/array_api_compat-')}
    packages = {name: {key: manifest['packages'][name][key] for key in ('version', 'sha256', 'native_files')}
                for name in NUMERICAL}
    components = manifest['supplemental_components']
    first_party = {}
    for name in FIRST_PARTY_WHEELS:
        matches = [p for p in manifest['wheels'] if Path(p).name.startswith(name + '-')]
        if len(matches) != 1:
            raise ValueError(f'expected one staged {name} wheel')
        first_party[name] = _first_party_wheel(output / matches[0])
    return dict(third_party_files=files, packages=packages, supplemental_components=components,
                first_party_wheels=first_party)


def reviewed_digest(manifest, output):
    canonical = json.dumps(reviewed_inputs(manifest, output), ensure_ascii=True, sort_keys=True,
                           separators=(',', ':'))
    return hashlib.sha256(canonical.encode('ascii')).hexdigest()


def review_for(manifest, output, reviewed=None, text=None):
    """(review text, digest) for a staged bundle: the review only for the reviewed digest."""
    found = reviewed_digest(manifest, output)
    expected = REVIEWED_DIGEST if reviewed is None else reviewed
    return (REVIEW_TEXT if text is None else text) if found == expected else INCOMPLETE, found
