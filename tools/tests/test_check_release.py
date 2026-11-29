"""Release artifact rules: accept a consistent build, refuse each rule it breaks."""
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import zipfile

import pytest

spec = importlib.util.spec_from_file_location('check_release', Path(__file__).resolve().parents[1] / 'check_release.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)

VERSION = '1.2.3'
README = '# sipi\n\n[Docs](https://example.org/docs) and [top](#sipi).\n'


def metadata(version=VERSION, description=README, requires=None):
    requires = requires if requires is not None else [
        'numpy>=1.26', 'galerkin<0.2,>=0.1.0', 'meshine<0.2,>=0.1.0', 'pytest; extra == "test"']
    head = [f'Metadata-Version: 2.4', 'Name: sipi', f'Version: {version}', 'License-Expression: Apache-2.0',
            'License-File: LICENSE', 'License-File: NOTICE', *('Requires-Dist: ' + r for r in requires)]
    return ('\n'.join(head) + '\n\n' + description).encode()


@pytest.fixture
def project(tmp_path):
    root = tmp_path / 'root'
    (root / 'src/sipi').mkdir(parents=True)
    (root / 'pyproject.toml').write_text(f'[project]\nname = "sipi"\nversion = "{VERSION}"\n')
    (root / 'src/sipi/__init__.py').write_text(f'__version__ = "{VERSION}"\n')
    (root / 'LICENSE').write_text('license text\n')
    (root / 'NOTICE').write_text('notice text\n')
    (root / 'CHANGELOG.md').write_text('# Changelog\n\n## Unreleased\n\n- entry\n')
    (root / 'dependencies.json').write_text(json.dumps({'published_release_compatibility': 'not yet verified'}))
    return root


def build(root, dist, *, meta=None, wheel_extra=None, sdist_extra=None, version=VERSION):
    dist.mkdir(exist_ok=True)
    info = f'sipi-{version}.dist-info/'
    members = {'sipi/__init__.py': b'', 'sipi/_workbench/ui/notices.txt': b'notices',
               info + 'METADATA': meta or metadata(version), info + 'WHEEL': b'Root-Is-Purelib: true\n',
               info + 'licenses/LICENSE': (root / 'LICENSE').read_bytes(),
               info + 'licenses/NOTICE': (root / 'NOTICE').read_bytes(), **(wheel_extra or {})}
    with zipfile.ZipFile(dist / f'sipi-{version}-py3-none-any.whl', 'w') as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    prefix = f'sipi-{version}/'
    files = {'PKG-INFO': meta or metadata(version), 'pyproject.toml': b'', 'setup.py': b'', 'README.md': b'',
             'LICENSE': (root / 'LICENSE').read_bytes(), 'NOTICE': (root / 'NOTICE').read_bytes(),
             **(sdist_extra or {})}
    with tarfile.open(dist / f'sipi-{version}.tar.gz', 'w:gz') as archive:
        for name, data in files.items():
            item = tarfile.TarInfo(prefix + name)
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data))
    return dist


def run(project, dist, **options):
    return release.check(dist, root=project, **options)


def test_consistent_development_build_passes(project, tmp_path):
    result = run(project, build(project, tmp_path / 'dist'), tag='v' + VERSION)
    assert result['status'] == 'passed', result['errors']
    assert result['requires_dist']['galerkin'] == ['<0.2', '>=0.1.0']


def test_module_version_and_tag_must_match_pyproject(project, tmp_path):
    (project / 'src/sipi/__init__.py').write_text('__version__ = "1.2.4"\n')
    result = run(project, build(project, tmp_path / 'dist'), tag='1.2.3')
    assert any('sipi.__version__' in e for e in result['errors'])
    assert any('tag' in e for e in result['errors'])


def test_relative_description_links_are_refused(project, tmp_path):
    meta = metadata(description='[Local UI](docs/local_ui.md) [ok](https://example.org)\n')
    result = run(project, build(project, tmp_path / 'dist', meta=meta))
    assert result['status'] == 'failed'
    assert any('docs/local_ui.md' in e for e in result['errors'])


def test_wheel_members_outside_the_package_are_refused(project, tmp_path):
    dist = build(project, tmp_path / 'dist', wheel_extra={'tests/test_x.py': b'', 'sipi/__pycache__/a.pyc': b''})
    errors = run(project, dist)['errors']
    assert any('tests/test_x.py' in e for e in errors) and any('bytecode' in e for e in errors)


def test_changed_notice_and_development_paths_are_refused(project, tmp_path):
    dist = build(project, tmp_path / 'dist', sdist_extra={'.github/workflows/x.yml': b''})
    (project / 'NOTICE').write_text('changed\n')
    errors = run(project, dist)['errors']
    assert any('.github' in e for e in errors)
    assert any('NOTICE' in e for e in errors)


def test_direct_url_and_missing_engine_requirements_are_refused(project, tmp_path):
    meta = metadata(requires=['galerkin @ git+https://example.org/x.git'])
    errors = run(project, build(project, tmp_path / 'dist', meta=meta))['errors']
    assert any('direct URL' in e for e in errors)
    assert any('lacks meshine' in e for e in errors)


def test_extra_files_in_the_distribution_directory_are_refused(project, tmp_path):
    dist = build(project, tmp_path / 'dist')
    (dist / 'other-0.1.0-py3-none-any.whl').write_bytes(b'')
    assert run(project, dist)['status'] == 'failed'


def test_release_needs_changelog_heading_and_recorded_published_engine(project, tmp_path):
    dist = build(project, tmp_path / 'dist')
    errors = run(project, dist, release=True)['errors']
    assert any('## 1.2.3' in e for e in errors)
    assert any('not yet verified' in e for e in errors)
    (project / 'CHANGELOG.md').write_text('# Changelog\n\n## Unreleased\n\n## 1.2.3 - 2026-01-01\n\n- entry\n')
    published = {'galerkin': {'requirement': '>=0.1.0,<0.2', 'verified': '0.1.0'},
                 'meshine': {'requirement': '>=0.1.0, <0.3', 'verified': '0.1.0'}}
    (project / 'dependencies.json').write_text(json.dumps({'published_release_compatibility': published}))
    errors = run(project, dist, release=True)['errors']
    assert errors == ['Requires-Dist meshine <0.2,>=0.1.0 differs from the recorded published requirement >=0.1.0, <0.3']
    published['meshine']['requirement'] = '<0.2, >=0.1.0'
    (project / 'dependencies.json').write_text(json.dumps({'published_release_compatibility': published}))
    assert run(project, dist, release=True)['status'] == 'passed'


def test_release_refuses_development_versions(project, tmp_path):
    version = '1.2.3.dev4'
    (project / 'pyproject.toml').write_text(f'[project]\nname = "sipi"\nversion = "{version}"\n')
    (project / 'src/sipi/__init__.py').write_text(f'__version__ = "{version}"\n')
    dist = build(project, tmp_path / 'dist', version=version)
    assert run(project, dist)['status'] == 'passed'
    assert any('not a final' in e for e in run(project, dist, release=True)['errors'])


def test_checkout_versions_agree():
    name, version, module_version = release.source_versions(release.ROOT)
    assert name == 'sipi' and version == module_version
