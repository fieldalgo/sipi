# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Starting values of the catalog view, read from workbench/ui/catalog.js itself.

The web app fills a new catalog design with starter() of workbench/ui/catalog.js
(STARTERS, TEMPLATE_STARTERS and its order) and sends it through catalogRequest()
(lengths entered in mm, sent in metres). The measurement tools build their
sections the same way from here, so no tool keeps a copy of the values.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_JS = os.path.join(ROOT, 'workbench', 'ui', 'catalog.js')
LENGTH_KINDS = ('length', 'signed_length')

__all__ = ['CATALOG_JS', 'LENGTH_KINDS', 'catalog_starters', 'starter', 'catalog_parameters']


def _object_literal(source, name):
    """The JavaScript object literal assigned to ``const <name> =`` (nested objects, quoted
    string values, bare keys), as a dict. Fails loudly when the declaration is missing."""
    match = re.search(r'\bconst\s+' + name + r'\s*=\s*\{', source)
    if not match:
        raise ValueError(f'{name} not found in the catalog source')
    start = match.end() - 1
    depth = 0
    for end in range(start, len(source)):
        depth += {'{': 1, '}': -1}.get(source[end], 0)
        if depth == 0:
            break
    text = source[start:end + 1]
    text = re.sub(r"'([^'\\]*)'", lambda m: json.dumps(m.group(1)), text)       # 'x' -> "x"
    text = re.sub(r'([{,]\s*)([A-Za-z_]\w*)\s*:', r'\1"\2":', text)             # bare keys
    return json.loads(text)


def catalog_starters(path=CATALOG_JS):
    """(STARTERS, TEMPLATE_STARTERS) of the catalog view, values as its text (mm for lengths)."""
    with open(path, encoding='utf-8') as fh:
        source = fh.read()
    return _object_literal(source, 'STARTERS'), _object_literal(source, 'TEMPLATE_STARTERS')


def starter(parameter, template, starters, template_starters):
    """The SI value the catalog view sends for a new design: starter() of catalog.js, then
    catalogRequest()'s conversion (lengths are entered in mm and sent in metres)."""
    length = parameter['kind'] in LENGTH_KINDS
    own = template_starters.get(template, {})
    if parameter['name'] in own:
        text = own[parameter['name']]
    elif parameter['nullable']:
        return None
    elif parameter['default'] is not None:
        default = parameter['default']
        text = f'{default * 1e3:.12g}' if length else str(default)
    elif parameter['name'] in starters:
        text = starters[parameter['name']]
    elif parameter['kind'] == 'relative_permittivity':
        text = '3.5' if parameter['name'].startswith('coating') else '4'
    elif parameter['kind'] == 'loss_tangent':
        text = '0'
    else:
        text = '0.1' if length else '1'
    number = float(text)
    return number * 1e-3 if length else number


def catalog_parameters(row, starters=None, template_starters=None):
    """Every parameter of a catalog row with its catalog starting value."""
    if starters is None:
        starters, template_starters = catalog_starters()
    return {p['name']: starter(p, row['template'], starters, template_starters) for p in row['parameters']}
