"""Lay out a staged browser workspace as a versioned static site. No upload or deployment.

    python workbench/packaging/static_site.py --staged .validation/web --output .validation/site

Input is the output of browser.py. The site is:

    index.html                      entry; serve with Cache-Control: no-cache
    app/<app-id>/...                pages, scripts, styles, worker.js (immutable)
    engine/<engine-id>/...          runtime-manifest.json and every file it lists (immutable)
    headers.json                    intended response headers per path (for the host)
    THIRD-PARTY.json                bundled third-party files, sources, hashes, review state
    build-report.json               identities, sizes, CSP and integrity counts
    docs/                           optional bilingual Sphinx HTML, with --docs

Pages pin the manifest SHA-256 and the engine directory, carry a Content-Security-Policy
meta tag and Subresource Integrity for their scripts and styles (an import map adds module
integrity where the browser supports it). The redistribution review recorded by browser.py
is copied unchanged: this script never marks third-party files as approved.
"""
import argparse
import base64
import hashlib
from html.parser import HTMLParser
import json
import zipfile
from pathlib import Path
import posixpath
import re
import shutil
from urllib.parse import unquote, urlsplit

APP_SUFFIXES = {'.html', '.js', '.css', '.svg'}
# Chromium-verified minimum for the Pyodide Worker (see WEB_BASELINE.md). blob: in
# connect-src lets the page read files it created itself (downloads); no remote origin.
CSP = ("default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; "
       "img-src 'self' data: blob:; connect-src 'self' blob:; worker-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'none'")
# The Worker runs the checked runtime scripts from blob: URLs (no second request).
WORKER_CSP = "default-src 'self'; script-src 'self' blob: 'wasm-unsafe-eval'; connect-src 'self'"
DOC_CACHES = {'.buildinfo', '.doctrees', '_sources', '__pycache__'}


class DocumentationLinks(HTMLParser):
    """Inspect generated document links without changing the rendered HTML."""
    def __init__(self):
        super().__init__()
        self.language = None
        self.urls = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'html':
            self.language = values.get('lang')
        if values.get('id'):
            self.ids.add(values['id'])
        if tag == 'a' and values.get('name'):
            self.ids.add(values['name'])
        for attribute in ('href', 'src'):
            if values.get(attribute):
                self.urls.append(values[attribute])


def documentation_input(root):
    """Validate and snapshot a complete build before writing any site files.

    The documentation stays separate from the app's immutable assets and CSP.
    Its build receipt is provenance, not approval of the browser runtime.
    """
    if not root.is_dir():
        raise SystemExit('Documentation input must be a built HTML directory.')
    try:
        receipt = json.loads((root / 'build-info.json').read_bytes())
    except (OSError, ValueError) as error:
        raise SystemExit('Documentation needs build-info.json from tools/build_docs.py.') from error
    if (not isinstance(receipt, dict) or receipt.get('languages') != ['en', 'ko']
            or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', str(receipt.get('source_revision', '')))
            or type(receipt.get('pages_per_language')) is not int or receipt['pages_per_language'] <= 0):
        raise SystemExit('Documentation receipt needs a full source revision, both en/ko languages and a positive page count.')
    files = {}
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if path.is_symlink():
            raise SystemExit('Documentation must not contain symlinks: ' + relative.as_posix())
        if any(part in DOC_CACHES or part.startswith('.') for part in relative.parts):
            continue
        if path.is_file():
            files[relative.as_posix()] = path.read_bytes()
    for prefix, language in (('', 'en'), ('ko/', 'ko')):
        for filename in ('index.html', 'search.html', 'searchindex.js'):
            if prefix + filename not in files:
                raise SystemExit('Documentation is missing required file: ' + prefix + filename)
        if not any(name.startswith(prefix + '_static/') for name in files):
            raise SystemExit('Documentation is missing local assets: ' + prefix + '_static/')
    pages = {}
    for name, data in files.items():
        if not name.endswith('.html') or '_static' in Path(name).parts:
            continue  # A theme may ship unrendered HTML macros among its static files.
        page = DocumentationLinks()
        page.feed(data.decode('utf-8'))
        pages[name] = page
    for prefix, language in (('', 'en'), ('ko/', 'ko')):
        if pages[prefix + 'index.html'].language != language:
            raise SystemExit('Documentation entry has the wrong HTML language: ' + prefix + 'index.html')
        content_pages = [name for name in pages if name.startswith('ko/') == (language == 'ko')
                         and name.removeprefix(prefix) not in ('search.html', 'genindex.html')]
        if len(content_pages) != receipt['pages_per_language']:
            raise SystemExit('Documentation page count does not match build-info.json: ' + language)
    for name, page in pages.items():
        for url in page.urls:
            parts = urlsplit(url)
            if parts.scheme or parts.netloc:
                continue
            target = unquote(parts.path)
            if target.startswith('/'):
                if target == '/docs':
                    target = 'index.html'
                elif target.startswith('/docs/'):
                    target = target.removeprefix('/docs/')
                else:
                    raise SystemExit(f'Documentation link leaves /docs/: {name}: {url}')
            elif target:
                target = posixpath.join(posixpath.dirname(name), target)
            else:
                target = name
            if target.endswith('/') or not target:
                target += 'index.html'
            target = posixpath.normpath(target)
            if target not in files:
                raise SystemExit(f'Documentation link target is missing: {name}: {url}')
            if parts.fragment and target in pages and unquote(parts.fragment) not in pages[target].ids:
                raise SystemExit(f'Documentation heading target is missing: {name}: {url}')
    file_hashes = {name: sha256(data) for name, data in sorted(files.items())}
    summary = dict(path='docs/', source_revision=receipt['source_revision'],
                   build_info_sha256=sha256(files['build-info.json']),
                   tree_sha256=sha256(json.dumps(file_hashes, sort_keys=True).encode()),
                   pages_per_language=receipt['pages_per_language'], files=len(files),
                   bytes=sum(len(data) for data in files.values()),
                   languages=receipt['languages'])
    return files, summary


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def sri(data):
    return 'sha384-' + base64.b64encode(hashlib.sha384(data).digest()).decode()


def import_map(integrity, modules):
    """The pages' only inline script and the CSP that allows exactly it."""
    text = json.dumps({'imports': {}, 'integrity': {f'./{name}': integrity[name] for name in sorted(modules)}},
                      separators=(',', ':'))
    digest = base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()
    return text, CSP.replace("script-src 'self'", f"script-src 'self' 'sha256-{digest}'", 1)


def page(html, *, integrity, manifest_sha256, engine_base, importmap, csp):
    """Add the pins, CSP, import-map integrity and SRI attributes to one page."""
    # Tag names in any case ('<SCRIPT>'); only the page's own sources reach this check.
    if '<head>' not in html or re.search(r'<script\b(?![^>]*\bsrc=)[^>]*>', html, re.IGNORECASE):
        raise ValueError('Pages need a <head> and no inline scripts (the CSP forbids them).')
    html = html.replace('data-runtime="local"', 'data-runtime="browser"')
    def add_integrity(match):
        url = match.group(1)
        name = url[2:] if url.startswith('./') else url
        if name not in integrity:
            raise ValueError('Page references an unknown local asset: ' + url)
        return match.group(0)[:-1] + f' integrity="{integrity[name]}">'
    html = re.sub(r'<(?:script|link)\b[^>]*\b(?:src|href)="((?:\./)?[^"#?:/]+\.(?:js|css))"[^>]*>', add_integrity, html)
    head = ('<head>'
            f'<meta http-equiv="Content-Security-Policy" content="{csp}">'
            f'<meta name="sipi-runtime-manifest" content="{manifest_sha256}">'
            f'<meta name="sipi-engine-base" content="{engine_base}">'
            f'<script type="importmap">{importmap}</script>')
    return html.replace('<head>', head, 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--staged', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--geos-source-kit', type=Path, metavar='ZIP',
                        help='Include a corresponding source archive for the staged Shapely wheel.')

    parser.add_argument('--docs', type=Path, help='Optional complete bilingual output from tools/build_docs.py, copied to /docs/')
    args = parser.parse_args(argv)
    staged, output = args.staged.resolve(), args.output.resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit('Use a new or empty output directory; merge versions when deploying.')
    docs_files, docs_report = documentation_input(args.docs.resolve()) if args.docs else ({}, None)
    manifest_bytes = (staged / 'runtime-manifest.json').read_bytes()
    manifest = json.loads(manifest_bytes)
    manifest_sha256 = sha256(manifest_bytes)
    commit = str(manifest.get('engine_commit') or '')
    if not re.fullmatch(r'[0-9a-z]{7,64}', commit) or not manifest.get('pyodide'):
        raise SystemExit('The staged manifest needs an engine commit and a Pyodide version.')
    engine_id = f'{commit[:12]}-py{manifest["pyodide"]}-{manifest_sha256[:16]}'

    if docs_report is not None and docs_report['source_revision'] != commit:
        raise SystemExit('Documentation source revision must match the staged SIPI engine commit.')
    listed = set(manifest['files'])
    kit = None
    if args.geos_source_kit:
        with zipfile.ZipFile(args.geos_source_kit) as archive:
            info = json.loads(archive.read('source-info.json'))
        wheel_hash = manifest.get('packages', {}).get('shapely', {}).get('sha256')
        if not wheel_hash or info.get('shapely_wheel_sha256') != wheel_hash:
            raise SystemExit('The GEOS source archive must match the staged Shapely wheel.')
        data = args.geos_source_kit.read_bytes()
        checksum = sha256(data)
        kit = {'path': f'sources/{checksum}/geos-source.zip', 'sha256': checksum, 'bytes': len(data)}
        dest = output / kit['path']
        dest.parent.mkdir(parents=True)
        dest.write_bytes(data)


    # Engine: the manifest and exactly the files it lists, checked against it.
    engine_dir = output / 'engine' / engine_id
    for name in sorted(listed):
        data = (staged / name).read_bytes()
        row = manifest['files'][name]
        if sha256(data) != row['sha256'] or len(data) != row['bytes']:
            raise SystemExit('Staged file does not match its manifest: ' + name)
        target = engine_dir / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (engine_dir / 'runtime-manifest.json').write_bytes(manifest_bytes)

    # App: the pages, scripts and styles beside the manifest that it does not list.
    sources = {p.name: p.read_bytes() for p in staged.iterdir()
               if p.is_file() and p.suffix in APP_SUFFIXES and p.name not in listed}
    if 'sipi.html' not in sources or 'worker.js' not in sources:
        raise SystemExit('The staged workspace has no sipi.html or worker.js.')
    if 'notices.txt' in listed:
        sources['notices.txt'] = (staged / 'notices.txt').read_bytes()
    links = []
    if 'notices.txt' in listed:
        links.append('<a href="./notices.txt">Third-party notices</a>')
    if kit:
        links.append(f'<a href="../../{kit["path"]}" download>GEOS source and build files</a>')
    sources['sipi.html'] = sources['sipi.html'].replace(b'<!-- browser-distribution-links -->',
                                                        ' '.join(links).encode())
    assets = {n: d for n, d in sources.items() if not n.endswith('.html')}
    integrity = {n: sri(d) for n, d in assets.items()}
    modules = [n for n in assets if n.endswith('.js') and n != 'worker.js']
    engine_base = f'../../engine/{engine_id}/'
    importmap, page_csp = import_map(integrity, modules)
    pages = {n: page(d.decode('utf-8'), integrity=integrity, manifest_sha256=manifest_sha256,
                     engine_base=engine_base, importmap=importmap, csp=page_csp).encode('utf-8')
             for n, d in sources.items() if n.endswith('.html')}
    # Resolve from the entry script so this also works when mounted under /calculator/.
    start = (b"const target = new URL('sipi.html', document.currentScript.src);\n"
             b"const lang = new URLSearchParams(location.search).get('lang');\n"
             b"if (['en', 'ko'].includes(lang)) target.searchParams.set('lang', lang);\n"
             b"target.hash = location.hash || '#/impedance/catalog';\n"
             b"location.replace(target.href);\n")
    files = {**assets, **pages, 'start.js': start}
    app_id = sha256(json.dumps({n: sha256(d) for n, d in sorted(files.items())}, sort_keys=True).encode())[:16]
    app_dir = output / 'app' / app_id
    app_dir.mkdir(parents=True)
    for name, data in files.items():
        (app_dir / name).write_bytes(data)
    favicon = f'app/{app_id}/sipi-mark.svg' if 'sipi-mark.svg' in assets else 'data:,'
    (output / 'index.html').write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="{favicon}"><title>SIPI · FieldAlgo</title>'
        f'<script src="app/{app_id}/start.js" integrity="{sri(start)}"></script></head>'
        f'<body><p><a href="app/{app_id}/sipi.html#/impedance/catalog">Open SIPI</a></p></body></html>\n', encoding='utf-8')

    immutable = 'public, max-age=31536000, immutable'
    headers = {'note': 'Intended response headers; this build does not configure or contact a host.', 'paths': {
        '/index.html': {'Cache-Control': 'no-cache', 'Content-Security-Policy': CSP + "; frame-ancestors 'none'"},
        f'/app/{app_id}/*': {'Cache-Control': immutable, 'Content-Security-Policy': page_csp + "; frame-ancestors 'none'",
                             'X-Content-Type-Options': 'nosniff'},
        f'/app/{app_id}/worker.js': {'Cache-Control': immutable, 'Content-Security-Policy': WORKER_CSP,
                                     'Content-Type': 'text/javascript'},
        f'/engine/{engine_id}/*': {'Cache-Control': immutable, 'X-Content-Type-Options': 'nosniff'},
        f'/engine/{engine_id}/runtime/*.wasm': {'Content-Type': 'application/wasm'}}}
    if docs_report is not None:
        headers['paths']['/docs/*'] = {'Cache-Control': 'no-cache', 'X-Content-Type-Options': 'nosniff'}
        for name, data in docs_files.items():
            target = output / 'docs' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    (output / 'headers.json').write_text(json.dumps(headers, indent=2), encoding='utf-8')
    third_party = {
        'redistribution_review': manifest.get('redistribution_review', 'not recorded'),
        'status': manifest.get('status'),
        'notices': f'engine/{engine_id}/notices.txt' if 'notices.txt' in listed else None,
        'packages': manifest.get('packages', {}),
        'supplemental_components': manifest.get('supplemental_components', []),
        'files': [dict(path=f'engine/{engine_id}/{n}', sha256=manifest['files'][n]['sha256'],
                       bytes=manifest['files'][n]['bytes'], source=manifest['files'][n].get('source'))
                  for n in sorted(listed)]}
    if kit:
        third_party['geos_source_kit'] = kit
    (output / 'THIRD-PARTY.json').write_text(json.dumps(third_party, indent=2), encoding='utf-8')
    report = dict(app_id=app_id, engine_id=engine_id, manifest_sha256=manifest_sha256,
                  engine_commit=commit, pyodide=manifest['pyodide'], csp=page_csp, worker_csp=WORKER_CSP,
                  pages=sorted(pages), integrity_attributes=sum(p.count(b' integrity="') for p in pages.values()),
                  app_bytes=sum(len(d) for d in files.values()),
                  engine_bytes=sum(manifest['files'][n]['bytes'] for n in listed) + len(manifest_bytes),
                  redistribution_review=third_party['redistribution_review'])
    if docs_report is not None:
        report['docs'] = docs_report
    (output / 'build-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
