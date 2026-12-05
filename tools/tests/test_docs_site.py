# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Publication routing works for real Sphinx output without installing SIPI."""
from html.parser import HTMLParser
import importlib.util
from pathlib import Path
import shutil
from urllib.parse import urlsplit, unquote

import pytest


ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("build_docs", ROOT / "tools/build_docs.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


@pytest.fixture
def document_repo(tmp_path):
    files = {
        "pyproject.toml": '[project]\nname = "sipi"\nversion = "0.1.0"\n',
        "src/sipi/example.py": '"""Example source, never copied to the site."""\n',
        "docs/index.md": '# SIPI\n\n[한국어](index.ko.md)\n\n```{toctree}\n:maxdepth: 2\n\npackages/sipi/api\nfallback\n```\n',
        "docs/index.ko.md": '# SIPI 문서\n\n[English](index.md)\n\n```{toctree}\n:maxdepth: 2\n\npackages/sipi/api\nfallback\n```\n',
        "docs/packages/sipi/api.md": '# API\n\n[한국어](../../locales/ko/pages/packages/sipi/api.md)\n\n[Code](../../../src/sipi/example.py#L1)\n\n[Home](../../index.md)\n',
        "docs/locales/ko/pages/packages/sipi/api.md": '# API 참조\n\n[English](../../../../../packages/sipi/api.md)\n\n[영문 설명](../../../../../packages/sipi/api.md)\n\n[홈](../../../../../index.ko.md)\n\n```python\ntext = "[example](not-a-real-link.md)"\n```\n',
        "docs/fallback.md": '# Terms\n\n[API](packages/sipi/api.md)\n',
        "docs/_static/sipi.css": 'body { line-height: 1.6; }\n',
    }
    for relative, text in files.items():
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8")
    shutil.copy2(ROOT / "docs/conf.py", tmp_path / "docs/conf.py")
    shutil.copytree(ROOT / "docs/_templates", tmp_path / "docs/_templates")
    for mark in (ROOT / "docs/_static").glob("fieldalgo-mark*.svg"):
        shutil.copy2(mark, tmp_path / "docs/_static" / mark.name)
    brand = tmp_path / "workbench/ui"
    brand.mkdir(parents=True)
    for image in (ROOT / "workbench/ui").glob("sipi-*.svg"):
        shutil.copy2(image, brand / image.name)
    return tmp_path


def test_staging_keeps_source_and_routes_overlays(document_repo):
    docs = document_repo / "docs"
    original = {path: path.read_bytes() for path in docs.rglob("*") if path.is_file()}
    manifest = builder.prepare_sources(document_repo, revision="a" * 40)
    stage = document_repo / "_build/docs-source"
    assert manifest["pages_per_language"] == 3
    assert manifest["korean_english_fallback"] == ["fallback.md"]
    assert all(path.read_bytes() == value for path, value in original.items())
    assert not list(stage.rglob("*.ko.md"))
    assert not (stage / "ko/locales").exists()
    en = (stage / "en/packages/sipi/api.md").read_text(encoding="utf-8")
    ko = (stage / "ko/packages/sipi/api.md").read_text(encoding="utf-8")
    assert "https://github.com/fieldalgo/sipi/blob/" + "a" * 40 + "/src/sipi/example.py#L1" in en
    assert "[영문 설명](../../../packages/sipi/api.html)" in ko
    assert "[홈](../../index.md)" in ko
    assert '[example](not-a-real-link.md)' in ko
    assert "[한국어]" not in en and "[English]" not in ko
    assert "아직 한국어로 번역되지 않아" in (stage / "ko/fallback.md").read_text(encoding="utf-8")


def test_missing_source_link_is_an_error(document_repo):
    page = document_repo / "docs/fallback.md"
    page.write_text("# Missing\n\n[Lost](../src/missing.py)\n")
    with pytest.raises(ValueError, match="Missing link target"):
        builder.prepare_sources(document_repo, revision="a" * 40)


def test_single_language_routes_translation_links_to_original_source(document_repo):
    builder.prepare_sources(document_repo, revision="a" * 40, languages=("ko",))
    page = (document_repo / "_build/docs-source/ko/packages/sipi/api.md").read_text(encoding="utf-8")
    assert f"[영문 설명](https://github.com/fieldalgo/sipi/blob/{'a' * 40}/docs/packages/sipi/api.md)" in page
    assert "[홈](../../index.md)" in page


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"])
        for key in ("href", "src"):
            if values.get(key):
                self.urls.append(values[key])


def test_bilingual_html_links_assets_and_clean_rebuild(document_repo, monkeypatch):
    pytest.importorskip("sphinx")
    pytest.importorskip("myst_parser")
    pytest.importorskip("pydata_sphinx_theme")
    monkeypatch.setattr(builder, "ROOT", document_repo)
    monkeypatch.setattr(builder.subprocess, "check_output", lambda *args, **kwargs: "a" * 40)
    output = document_repo / "_build/docs/html"
    output.mkdir(parents=True)
    (output / "removed-private-page.html").write_text("stale")
    assert builder.main([]) == 0
    assert not (output / "removed-private-page.html").exists()
    assert (output / "build-info.json").is_file()
    en = (output / "packages/sipi/api.html").read_text(encoding="utf-8")
    ko = (output / "ko/packages/sipi/api.html").read_text(encoding="utf-8")
    assert 'href="../../ko/packages/sipi/api.html"' in en
    assert 'href="../../../packages/sipi/api.html"' in ko
    assert "API 참조" in ko and "아직 한국어로 번역되지 않아" in (output / "ko/fallback.html").read_text(encoding="utf-8")
    assert not (output / "src").exists()
    for language in (output, output / "ko"):
        assert (language / "searchindex.js").is_file()
        assert (language / "_static/sipi.css").is_file()
        home = (language / "index.html").read_text(encoding="utf-8")
        for name in ("sipi-logo.svg", "sipi-logo-dark.svg", "sipi-mark.svg"):
            assert "_static/" + name in home
            assert (language / "_static" / name).read_bytes() == (ROOT / "workbench/ui" / name).read_bytes()
        assert (language / "_static/notices/pydata-sphinx-theme-LICENSE").is_file()
        assert (language / "_static/notices/sphinx-design-LICENSE").is_file()
    parsed = {}
    for page in output.rglob("*.html"):
        if "_static" in page.relative_to(output).parts:
            continue
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        parsed[page.resolve()] = parser
    for page, parser in parsed.items():
        for url in parser.urls:
            parts = urlsplit(url)
            if parts.scheme or parts.netloc:
                continue
            target = (page.parent / unquote(parts.path)).resolve() if parts.path else page
            assert target.exists(), (page, url)
            if parts.fragment and target in parsed:
                assert unquote(parts.fragment) in parsed[target].ids, (page, url)


def test_output_cannot_remove_source_tree(document_repo, monkeypatch):
    monkeypatch.setattr(builder, "ROOT", document_repo)
    with pytest.raises(SystemExit):
        builder.main(["--output-dir", str(document_repo / "docs")])
    assert (document_repo / "docs/index.md").is_file()
