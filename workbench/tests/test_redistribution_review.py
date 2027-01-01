"""The browser review text is written only for the bundle that was reviewed."""
import copy
from pathlib import Path
import sys
import zipfile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'packaging'))
import redistribution_review as review  # noqa: E402

NOTICE = 'SIPI\r\nCopyright line\r\n'


def bundle(tmp_path, notice=NOTICE, extra_member=None):
    wheels = []
    for name in review.FIRST_PARTY_WHEELS:
        relative = f'wheels/{name}-0.0.3-py3-none-any.whl'
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, 'w') as wheel:
            wheel.writestr(f'{name}-0.0.3.dist-info/licenses/NOTICE', notice + name)
            wheel.writestr(f'{name}/__init__.py', '')
            if extra_member:
                wheel.writestr(f'{name}/{extra_member}', b'\0')
        wheels.append(relative)
    manifest = dict(
        files={'runtime/pyodide.js': dict(sha256='a' * 64, source='x'),
               'wheels/array_api_compat-1.16.0-py3-none-any.whl': dict(sha256='b' * 64, source='x'),
               'engine.py': dict(sha256='c' * 64, source='first-party adapter')},
        packages={name: dict(version='1', sha256=name * 4, file_name=name + '.whl', native_files=[name + '.so'])
                  for name in review.NUMERICAL},
        supplemental_components=[dict(name='libffi', version='1', license='MIT', file='ffi.txt',
                                      source='https://example.invalid/LICENSE', scope='browser', sha256='d' * 64)],
        wheels=wheels)
    return manifest, tmp_path


def test_the_reviewed_bundle_gets_the_review_text(tmp_path):
    manifest, output = bundle(tmp_path)
    digest = review.reviewed_digest(manifest, output)
    text, found = review.review_for(manifest, output, reviewed=digest, text='reviewed')
    assert (text, found) == ('reviewed', digest)
    # Only what was reviewed counts: adapters, wheel names and line endings do not change it.
    moved = copy.deepcopy(manifest)
    moved['files']['engine.py']['sha256'] = 'e' * 64
    assert review.reviewed_digest(moved, output) == digest
    assert review.reviewed_digest(*bundle(tmp_path / 'lf', notice=NOTICE.replace('\r\n', '\n'))) == digest


@pytest.mark.parametrize('change', ['runtime', 'native', 'component', 'notice', 'first-party native'])
def test_any_other_bundle_stays_incomplete(tmp_path, change):
    manifest, output = bundle(tmp_path)
    digest = review.reviewed_digest(manifest, output)
    if change == 'runtime':
        manifest['files']['runtime/pyodide.js']['sha256'] = 'f' * 64
    elif change == 'native':
        manifest['packages']['scipy']['native_files'].append('extra.so')
    elif change == 'component':
        manifest['supplemental_components'][0]['license'] = 'BSD-3-Clause'
    else:
        manifest, output = bundle(tmp_path / 'changed', notice=NOTICE + 'Added component\n' if change == 'notice' else NOTICE,
                                  extra_member='_ext.so' if change == 'first-party native' else None)
    text, found = review.review_for(manifest, output, reviewed=digest, text='reviewed')
    assert text == review.INCOMPLETE == 'incomplete; internal validation only' and found != digest


def test_the_recorded_review_names_its_scope():
    assert len(review.REVIEWED_DIGEST) == 64 and int(review.REVIEWED_DIGEST, 16) >= 0
    assert review.REVIEW_TEXT.startswith('Internal review, not a legal review')
    assert 'Windows executable\'s review is incomplete' in review.REVIEW_TEXT
