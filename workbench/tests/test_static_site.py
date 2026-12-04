"""Static site layout: versioned app/engine paths, pins, CSP and Subresource Integrity."""
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'packaging'))
import static_site  # noqa: E402

PAGE = ('<!doctype html><html lang="en" data-runtime="browser"><head><meta charset="utf-8">'
        '<link rel="stylesheet" href="./shell.css"><script type="module" src="./shell.js"></script></head>'
        '<body><a href="./notices.txt">Notices</a></body></html>')


def staged(tmp_path, *, review='incomplete; internal validation only', page=PAGE):
    root = tmp_path / 'staged'
    files = {'runtime/pyodide.js': b'// runtime', 'runtime/pyodide.asm.wasm': b'\0asm', 'wheels/sipi-1-py3-none-any.whl': b'PK',
             'engine.py': b'def execute(r): pass\n', 'notices.txt': b'notices'}
    for name, data in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(data)
    for name, data in {'sipi.html': page.encode(), 'pair-preview.html': PAGE.encode(), 'shell.js': b'import "./jobs.js";',
                       'jobs.js': b'export {};', 'shell.css': b'body{}', 'worker.js': b'self.onmessage=()=>{};'}.items():
        (root / name).write_bytes(data)
    manifest = {'pyodide': '0.29.5', 'engine_commit': 'a' * 40, 'shared_commit': 'b' * 40, 'wheels': ['wheels/sipi-1-py3-none-any.whl'],
                'files': {n: {'sha256': hashlib.sha256(d).hexdigest(), 'bytes': len(d), 'source': 'test'} for n, d in files.items()},
                'redistribution_review': review, 'status': 'local validation candidate', 'packages': {}}
    (root / 'runtime-manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    return root


def build(tmp_path, **kwargs):
    out = tmp_path / 'site'
    static_site.main(['--staged', str(staged(tmp_path, **kwargs)), '--output', str(out)])
    return out, json.loads((out / 'build-report.json').read_text())


def test_layout_pins_csp_and_integrity(tmp_path):
    out, report = build(tmp_path)
    app, engine = out / 'app' / report['app_id'], out / 'engine' / report['engine_id']
    assert report['engine_id'] == 'aaaaaaaaaaaa-py0.29.5-' + report['manifest_sha256'][:16]
    manifest_bytes = (tmp_path / 'staged/runtime-manifest.json').read_bytes()
    assert (engine / 'runtime-manifest.json').read_bytes() == manifest_bytes
    assert report['manifest_sha256'] == hashlib.sha256(manifest_bytes).hexdigest()
    for name in json.loads(manifest_bytes)['files']:
        assert (engine / name).read_bytes() == (tmp_path / 'staged' / name).read_bytes()
    assert not (app / 'runtime').exists() and not (engine / 'sipi.html').exists()
    html = (app / 'sipi.html').read_text()
    assert f'<meta name="sipi-runtime-manifest" content="{report["manifest_sha256"]}">' in html
    assert f'<meta name="sipi-engine-base" content="../../engine/{report["engine_id"]}/">' in html
    for name in ('shell.js', 'shell.css'):
        expected = 'sha384-' + base64.b64encode(hashlib.sha384((app / name).read_bytes()).digest()).decode()
        assert re.search(rf'(?:src|href)="\./{re.escape(name)}"[^>]* integrity="{re.escape(expected)}"', html), name
    importmap = re.search(r'<script type="importmap">(.*?)</script>', html).group(1)
    assert set(json.loads(importmap)['integrity']) == {'./shell.js', './jobs.js'}, 'module integrity, not the Worker'
    digest = base64.b64encode(hashlib.sha256(importmap.encode()).digest()).decode()
    csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1)
    assert f"script-src 'self' 'sha256-{digest}' 'wasm-unsafe-eval'" in csp and "'unsafe-eval'" not in csp.replace('wasm-unsafe-eval', '')
    assert "'unsafe-inline'" not in csp and 'http' not in csp
    assert report['csp'] == csp and report['integrity_attributes'] == 4
    assert (app / 'notices.txt').read_bytes() == b'notices'


def test_entry_forwards_to_the_versioned_app_and_headers_mark_immutable_paths(tmp_path):
    out, report = build(tmp_path)
    entry = (out / 'index.html').read_text()
    start = (out / 'app' / report['app_id'] / 'start.js').read_bytes()
    assert f'app/{report["app_id"]}/sipi.html#/impedance/catalog' in entry
    assert 'sha384-' + base64.b64encode(hashlib.sha384(start).digest()).decode() in entry
    headers = json.loads((out / 'headers.json').read_text())['paths']
    assert headers['/index.html']['Cache-Control'] == 'no-cache'
    assert headers[f'/app/{report["app_id"]}/*']['Cache-Control'].endswith('immutable')
    assert headers[f'/engine/{report["engine_id"]}/*']['Cache-Control'].endswith('immutable')
    assert "blob:" in headers[f'/app/{report["app_id"]}/worker.js']['Content-Security-Policy']


def test_review_state_is_copied_never_approved(tmp_path):
    out, report = build(tmp_path)
    third = json.loads((out / 'THIRD-PARTY.json').read_text())
    assert third['redistribution_review'] == report['redistribution_review'] == 'incomplete; internal validation only'
    assert {row['path'].split('/', 2)[2] for row in third['files']} == {
        'runtime/pyodide.js', 'runtime/pyodide.asm.wasm', 'wheels/sipi-1-py3-none-any.whl', 'engine.py', 'notices.txt'}


def test_app_identity_changes_with_any_app_file(tmp_path):
    _, first = build(tmp_path / 'a')
    _, second = build(tmp_path / 'b', page=PAGE.replace('Notices', 'Third-party notices'))
    assert first['app_id'] != second['app_id'] and first['engine_id'] == second['engine_id']


def test_refusals(tmp_path):
    with pytest.raises(ValueError, match='inline scripts'):
        build(tmp_path / 'inline', page=PAGE.replace('</head>', '<script>alert(1)</script></head>'))
    with pytest.raises(ValueError, match='inline scripts'):
        build(tmp_path / 'inline-upper', page=PAGE.replace('</head>', '<SCRIPT>alert(1)</SCRIPT></head>'))
    with pytest.raises(ValueError, match='unknown local asset'):
        build(tmp_path / 'missing', page=PAGE.replace('./shell.css', './other.css'))
    root = staged(tmp_path / 'tampered')
    (root / 'engine.py').write_bytes(b'changed')
    with pytest.raises(SystemExit, match='does not match its manifest'):
        static_site.main(['--staged', str(root), '--output', str(tmp_path / 'tampered/site')])
    out = tmp_path / 'busy'; out.mkdir(); (out / 'old').write_text('x')
    with pytest.raises(SystemExit, match='new or empty'):
        static_site.main(['--staged', str(staged(tmp_path / 'busy-src')), '--output', str(out)])

def test_source_archive_is_downloadable_from_catalog_and_matches_the_wheel(tmp_path):
    page = PAGE.replace('</body>', '<!-- browser-distribution-links --></body>')
    root = staged(tmp_path, page=page)
    manifest_path = root / 'runtime-manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['packages']['shapely'] = {'sha256': 'a' * 64}
    manifest_path.write_text(json.dumps(manifest))
    bundle = tmp_path / 'sources.zip'
    with zipfile.ZipFile(bundle, 'w') as archive:
        archive.writestr('source-info.json', json.dumps({'shapely_wheel_sha256': 'a' * 64}))
    out = tmp_path / 'site'
    static_site.main(['--staged', str(root), '--output', str(out), '--geos-source-kit', str(bundle)])
    third = json.loads((out / 'THIRD-PARTY.json').read_text())
    kit = third['geos_source_kit']
    catalog = next((out / 'app').glob('*/sipi.html')).read_text()
    assert f'href="../../{kit["path"]}"' in catalog and 'Third-party notices</a>' in catalog
    assert (out / kit['path']).read_bytes() == bundle.read_bytes()
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == kit['sha256']
    assert third['redistribution_review'] == manifest['redistribution_review']
    manifest['packages']['shapely']['sha256'] = 'b' * 64
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(SystemExit, match='match the staged Shapely wheel'):
        static_site.main(['--staged', str(root), '--output', str(tmp_path / 'other'), '--geos-source-kit', str(bundle)])

def test_updated_notices_get_a_new_immutable_engine_path(tmp_path):
    root = staged(tmp_path / 'input')
    first, second = tmp_path / 'first', tmp_path / 'second'
    static_site.main(['--staged', str(root), '--output', str(first)])
    notice = b'Updated third-party attribution'
    (root / 'notices.txt').write_bytes(notice)
    manifest_path = root / 'runtime-manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['files']['notices.txt'].update(bytes=len(notice), sha256=hashlib.sha256(notice).hexdigest())
    manifest_path.write_text(json.dumps(manifest))
    static_site.main(['--staged', str(root), '--output', str(second)])
    old = json.loads((first / 'build-report.json').read_text())
    new = json.loads((second / 'build-report.json').read_text())
    assert old['engine_id'] != new['engine_id']
    assert (first / 'engine' / old['engine_id'] / 'notices.txt').read_bytes() == b'notices'
    assert (second / 'engine' / new['engine_id'] / 'notices.txt').read_bytes() == notice
