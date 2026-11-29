# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Check a built SIPI sdist and wheel against the release rules before anything is published.

Usage (from the repository root, after building into one fresh directory)::

    python tools/check_release.py --dist DIST_DIRECTORY [--tag vX.Y.Z] [--release] [--report PATH]

Without ``--release`` the checks that a development build can meet run: one sdist and
one pure wheel, identical names and versions in pyproject, ``sipi.__version__`` and
both artifacts, Apache-2.0 metadata, LICENSE/NOTICE bytes, the wheel and sdist
contents, absolute links in the PyPI description and index-installable requirements.
``--release`` adds what only a release can meet: a final version, its CHANGELOG
heading and engine requirements equal to the published versions recorded in
``dependencies.json``. Nothing is uploaded, tagged or installed.
"""
import argparse
from email.parser import BytesParser
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ('galerkin', 'meshine')
FINAL_VERSION = re.compile(r'^\d+\.\d+\.\d+(?:(?:a|b|rc)\d+)?$')
LINK = re.compile(r'\]\(([^)\s]+)\)')
REQUIREMENT = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(.*?)\s*(?:;.*)?$')


def requirement_key(text):
    """Return (normalized name, sorted specifier tuple) for a simple Requires-Dist value."""
    match = REQUIREMENT.match(text)
    if not match:
        raise ValueError('unreadable requirement: ' + text)
    name = re.sub(r'[-_.]+', '-', match.group(1)).lower()
    specifiers = tuple(sorted(part.replace(' ', '') for part in match.group(2).split(',') if part.strip()))
    return name, specifiers


def source_versions(root):
    pyproject = tomllib.loads((root / 'pyproject.toml').read_text(encoding='utf-8'))['project']
    init = (root / 'src/sipi/__init__.py').read_text(encoding='utf-8')
    match = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', init, re.M)
    return pyproject['name'], pyproject['version'], match.group(1) if match else None


def check(dist, *, root=ROOT, tag=None, release=False):
    errors = []
    name, version, module_version = source_versions(root)
    if module_version != version:
        errors.append(f'sipi.__version__ {module_version!r} differs from pyproject version {version!r}')
    if tag is not None and tag != 'v' + version:
        errors.append(f'tag {tag!r} must be exactly v{version}')
    files = sorted(p for p in Path(dist).iterdir() if p.is_file())
    wheels = [p for p in files if p.name.endswith('.whl')]
    sdists = [p for p in files if p.name.endswith('.tar.gz')]
    if len(wheels) != 1 or len(sdists) != 1 or len(files) != 2:
        errors.append('the distribution directory must hold exactly one sdist and one wheel: '
                      + ', '.join(p.name for p in files))
        return dict(status='failed', errors=errors, version=version)
    wheel, sdist = wheels[0], sdists[0]
    if wheel.name != f'{name}-{version}-py3-none-any.whl':
        errors.append(f'wheel file name {wheel.name} is not {name}-{version}-py3-none-any.whl')
    if sdist.name != f'{name}-{version}.tar.gz':
        errors.append(f'sdist file name {sdist.name} is not {name}-{version}.tar.gz')
    license_bytes = {item: (root / item).read_bytes() for item in ('LICENSE', 'NOTICE')}

    info = f'{name}-{version}.dist-info/'
    with zipfile.ZipFile(wheel) as archive:
        members = archive.namelist()
        if len(members) != len(set(members)):
            errors.append('wheel has duplicate members')
        for member in members:
            parts = PurePosixPath(member).parts
            if parts[0] not in (name, info.rstrip('/')) or '..' in parts:
                errors.append('wheel member outside the package and its metadata: ' + member)
            elif '__pycache__' in parts or member.endswith('.pyc'):
                errors.append('wheel contains compiled bytecode: ' + member)
        metadata = BytesParser().parsebytes(archive.read(info + 'METADATA')) if info + 'METADATA' in members else None
        for item, data in license_bytes.items():
            entry = info + 'licenses/' + item
            if entry not in members or archive.read(entry) != data:
                errors.append(f'wheel {entry} is missing or differs from the checkout')
        if f'{name}/_workbench/ui/notices.txt' not in members:
            errors.append('wheel lacks the workbench notices (sipi/_workbench/ui/notices.txt)')
        wheel_tag = BytesParser().parsebytes(archive.read(info + 'WHEEL')) if info + 'WHEEL' in members else {}
        if wheel_tag.get('Root-Is-Purelib') != 'true':
            errors.append('wheel is not a pure root-layout wheel')
    if metadata is None:
        return dict(status='failed', errors=errors + ['wheel METADATA is missing'], version=version)

    with tarfile.open(sdist) as archive:
        names = archive.getnames()
        prefix = f'{name}-{version}/'
        for member in names:
            parts = PurePosixPath(member).parts
            if member != prefix.rstrip('/') and not member.startswith(prefix):
                errors.append('sdist member outside its top directory: ' + member)
            elif any(part in ('.git', '.github', '.validation', '__pycache__') for part in parts):
                errors.append('sdist contains a development-only path: ' + member)
        for item, data in license_bytes.items():
            try:
                stored = archive.extractfile(prefix + item).read()
            except (KeyError, AttributeError):
                stored = None
            if stored != data:
                errors.append(f'sdist {item} is missing or differs from the checkout')
        for item in ('pyproject.toml', 'setup.py', 'README.md', 'PKG-INFO'):
            if prefix + item not in names:
                errors.append('sdist lacks ' + item)
        pkg_info = BytesParser().parsebytes(archive.extractfile(prefix + 'PKG-INFO').read()) \
            if prefix + 'PKG-INFO' in names else {}

    for label, meta in (('wheel', metadata), ('sdist', pkg_info)):
        if meta.get('Name') != name or meta.get('Version') != version:
            errors.append(f'{label} metadata names {meta.get("Name")} {meta.get("Version")}, not {name} {version}')
    if metadata.get('License-Expression') != 'Apache-2.0':
        errors.append('wheel License-Expression is not Apache-2.0')
    if sorted(metadata.get_all('License-File') or []) != ['LICENSE', 'NOTICE']:
        errors.append('wheel License-File entries are not exactly LICENSE and NOTICE')
    description = metadata.get_payload() or ''
    relative = sorted({target for target in LINK.findall(description)
                       if not re.match(r'^(?:https?://|mailto:|#)', target)})
    if relative:
        errors.append('PyPI description has relative links that do not resolve on PyPI: ' + ', '.join(relative))

    requirements = {}
    for value in metadata.get_all('Requires-Dist') or []:
        if '@' in value.split(';')[0]:
            errors.append('direct URL requirements are not installable from PyPI: ' + value)
            continue
        if 'extra ==' in value:
            continue
        key = requirement_key(value)
        requirements[key[0]] = key[1]
    for engine in ENGINE:
        if engine not in requirements:
            errors.append(f'Requires-Dist lacks {engine}')

    if release:
        if not FINAL_VERSION.match(version):
            errors.append(f'release version {version!r} is not a final or pre-release version')
        changelog = (root / 'CHANGELOG.md').read_text(encoding='utf-8')
        if not re.search(r'^## ' + re.escape(version) + r'(?:\s|$)', changelog, re.M):
            errors.append(f'CHANGELOG.md has no "## {version}" heading')
        published = json.loads((root / 'dependencies.json').read_text(encoding='utf-8')).get(
            'published_release_compatibility')
        if not isinstance(published, dict):
            errors.append('dependencies.json published_release_compatibility records no verified published '
                          f'engine releases ({published!r})')
        else:
            for engine in ENGINE:
                row = published.get(engine)
                if not isinstance(row, dict) or not row.get('requirement') or not row.get('verified'):
                    errors.append(f'published_release_compatibility.{engine} needs "requirement" and "verified"')
                    continue
                expected = requirement_key(engine + row['requirement'])[1]
                if requirements.get(engine) != expected:
                    errors.append(f'Requires-Dist {engine} {",".join(requirements.get(engine, ()))} differs from '
                                  f'the recorded published requirement {row["requirement"]}')
                if not re.match(r'^\d+\.\d+\.\d+$', str(row['verified'])):
                    errors.append(f'published_release_compatibility.{engine}.verified is not a version')

    return dict(status='failed' if errors else 'passed', errors=errors, version=version, release=release,
                wheel=wheel.name, sdist=sdist.name, requires_dist={k: list(v) for k, v in requirements.items()})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--dist', type=Path, required=True)
    parser.add_argument('--tag')
    parser.add_argument('--release', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(argv)
    result = check(args.dist, tag=args.tag, release=args.release)
    text = json.dumps(result, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text + '\n', encoding='utf-8')
    print(text)
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
