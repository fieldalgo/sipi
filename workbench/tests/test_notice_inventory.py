"""Browser notices: bundled-component lists stay complete and match the staged packages."""
import importlib.util
import io
from pathlib import Path
import sys
import zipfile

import pytest

PACKAGING = Path(__file__).resolve().parents[1] / 'packaging'
sys.path.insert(0, str(PACKAGING))
from notice_inventory import BUNDLED_LIST_PACKAGES, require_bundled_lists, supplemental_notices  # noqa: E402

spec = importlib.util.spec_from_file_location('browser_stager', PACKAGING / 'browser.py')
browser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(browser)

# Components each upstream list names; they were missing from notices.txt before.
EXPECTED = {'numpy': ('lapack-lite', 'dragon4', 'libdivide'),
            'scipy': ('SuperLU', 'ARPACK', 'Qhull', 'Cephes', 'HiGHS', 'Boost', 'ryu', 'UNU.RAN')}


def test_bundled_lists_are_hash_checked_and_complete():
    notices, components = supplemental_notices('browser')   # raises on any hash mismatch
    text = '\n'.join(notices)
    for package, names in EXPECTED.items():
        rows = [c for c in components if c.get('bundled_in') == package]
        assert len(rows) == 1, package
        assert rows[0]['source'].endswith(f'/v{rows[0]["version"]}/LICENSES_bundled.txt')
        for name in names:
            assert name in text, (package, name)
    assert set(BUNDLED_LIST_PACKAGES) == set(EXPECTED)


def test_browser_notice_includes_statically_linked_runtime_and_referenced_licenses():
    notices, components = supplemental_notices('browser')
    text = '\n'.join(notices)
    for phrase in ('1990 - 1997 by AT&T, Lucent Technologies and Bellcore',
                   'Copyright (c) 2014 Ryan Juckett', 'The Regents of the University of',
                   'Ulf Adams and contributors', 'src/id_dist/doc/doc.tex',
                   'SuperLU/License.txt', 'scipy/_lib/highs/LICENSE'):
        assert phrase in text
    hiwire = next(c for c in components if c['name'] == 'hiwire')
    assert f'Source code: https://github.com/pyodide/hiwire/tree/{hiwire["version"]}' in text


def test_staging_refuses_a_missing_or_stale_bundled_list():
    _, components = supplemental_notices('browser')
    versions = {c['bundled_in']: c['version'] for c in components if c.get('bundled_in')}
    packages = {name: {'version': version} for name, version in versions.items()}
    require_bundled_lists(components, packages)
    require_bundled_lists(components, {'shapely': {'version': '2.0.7'}})   # no list needed
    with pytest.raises(ValueError, match='scipy 9.9.9'):
        require_bundled_lists(components, {**packages, 'scipy': {'version': '9.9.9'}})
    with pytest.raises(ValueError, match='numpy'):
        require_bundled_lists([c for c in components if c.get('bundled_in') != 'numpy'], packages)


def test_every_license_file_inside_a_staged_wheel_reaches_the_notices():
    members = {'pkg/__init__.py': 'x = 1', 'pkg-1.0.dist-info/LICENSE.txt': 'main license',
               'pkg/spatial/qhull_src/COPYING.txt': 'qhull terms', 'pkg/_lib/NOTICE': 'notice text',
               'pkg/sparse/arpack/ARPACK/COPYING': 'arpack terms'}
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as wheel:
        for name, text in members.items():
            wheel.writestr(name, text)
    collected = '\n'.join(browser.notices_from_zip(data.getvalue(), 'pkg'))
    for name, text in members.items():
        if name.endswith('.py'):
            assert text not in collected
        else:
            assert name in collected and text in collected
