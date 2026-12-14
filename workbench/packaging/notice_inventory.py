"""Read reviewed supplemental notices omitted from some upstream wheels."""

import hashlib
import json
from pathlib import Path


def supplemental_notices(scope):
    root = Path(__file__).resolve().parent / 'notices'
    inventory = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    notices, components = [], []
    for item in inventory['components']:
        if item['scope'] not in (scope, 'both'):
            continue
        data = (root / item['file']).read_bytes()
        if hashlib.sha256(data).hexdigest() != item['sha256']:
            raise ValueError('Supplemental notice hash mismatch: ' + item['name'])
        source_code = f'Source code: {item["source_code"]}\n' if 'source_code' in item else ''
        notices.append(f'\n--- {item["name"]} {item["version"]} ---\n'
                       f'Source: {item["source"]}\n{source_code}{data.decode("utf-8")}\n')
        components.append(item)
    return notices, components


# Staged packages whose wheels omit the upstream list of bundled third-party code.
# Each needs a supplemental notice for exactly the staged version.
BUNDLED_LIST_PACKAGES = ('numpy', 'scipy')


def require_bundled_lists(components, packages):
    """Refuse staging when a staged package's bundled-component notice is missing or stale."""
    for name in BUNDLED_LIST_PACKAGES:
        if name not in packages:
            continue
        version = packages[name]['version']
        rows = [c for c in components if c.get('bundled_in') == name]
        if [c['version'] for c in rows] != [version]:
            raise ValueError(f'Supplemental notices need the bundled-component list of {name} {version}; '
                             f'found {[c["version"] for c in rows]}')
