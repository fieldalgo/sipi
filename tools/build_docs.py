#!/usr/bin/env python3
# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Build a strict bilingual documentation site without importing SIPI.

The Markdown remains readable at its original GitHub paths. Generated staging
trees resolve Korean overlays to the same document names as English, normalize
their relative links, and link source files outside docs/ to the exact commit.
Only generated files under _build/ are written or removed.
"""
from __future__ import annotations

import argparse
from importlib.metadata import distribution
from pathlib import Path
import json
import posixpath
import re
import shutil
import subprocess
import sys
from urllib.parse import quote, unquote, urlsplit, urlunsplit


ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("en", "ko")
REPOSITORY = "https://github.com/fieldalgo/sipi"
LINK = re.compile(r"(?P<start>!?\[[^\]\n]*\]\()(?P<url><[^>\n]+>|[^\s)]+)(?P<end>(?:\s+\"[^\"\n]*\")?\))")
LANGUAGE_LINE = re.compile(r"^\[(?:English|한국어)\]\([^\n]+\)\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")


def document_sources(root: Path) -> dict[Path, dict[str, Path]]:
    """Map canonical relative Markdown names to original language sources."""
    docs = root / "docs"
    result = {}
    for path in sorted(docs.rglob("*.md")):
        relative = path.relative_to(docs)
        if relative.parts[0].startswith("_") or "locales" in relative.parts or path.name.endswith(".ko.md"):
            continue
        sources = {"en": path}
        sibling = path.with_name(path.stem + ".ko.md")
        overlay = docs / "locales/ko/pages" / relative
        if sibling.is_file() and overlay.is_file():
            raise ValueError(f"Two Korean translations for {relative}")
        if sibling.is_file() or overlay.is_file():
            sources["ko"] = sibling if sibling.is_file() else overlay
        result[relative] = sources
    return result


def source_aliases(documents):
    return {
        source.resolve(): (canonical, language)
        for canonical, sources in documents.items()
        for language, source in sources.items()
    }


def rewrite_url(url, *, source, canonical, language, aliases, root, revision, bilingual):
    """Resolve the original file first, then choose its generated site address."""
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc or not parsed.path:
        return url
    path = (source.parent / unquote(parsed.path)).resolve()
    if path in aliases:
        target, target_language = aliases[path]
        # An untranslated fallback page still navigates within the Korean site.
        if language == "ko" and aliases[source.resolve()][1] == "en":
            target_language = "ko"
        if target_language == language:
            destination = posixpath.relpath(target.as_posix(), canonical.parent.as_posix())
        elif not bilingual:
            destination = f"{REPOSITORY}/blob/{revision}/{quote(path.relative_to(root).as_posix(), safe='/')}"
            return urlunsplit((*urlsplit(destination)[:3], parsed.query, parsed.fragment))
        else:
            current = posixpath.join("ko" if language == "ko" else "", canonical.as_posix())
            destination = posixpath.relpath(
                posixpath.join("ko" if target_language == "ko" else "", target.with_suffix(".html").as_posix()),
                posixpath.dirname(current) or ".",
            )
        return urlunsplit(("", "", destination, parsed.query, parsed.fragment))
    if not path.exists():
        raise ValueError(f"Missing link target in {source.relative_to(root)}: {url}")
    try:
        relative = path.relative_to(root)
    except ValueError as error:
        raise ValueError(f"Link leaves the repository in {source.relative_to(root)}: {url}") from error
    if relative.parts[0] == "docs":
        # Documentation images remain site assets; source files elsewhere are
        # linked rather than copied into the publicly served artifact.
        destination = posixpath.relpath(relative.relative_to("docs").as_posix(), canonical.parent.as_posix())
        return urlunsplit(("", "", destination, parsed.query, parsed.fragment))
    kind = "tree" if path.is_dir() else "blob"
    destination = f"{REPOSITORY}/{kind}/{revision}/{quote(relative.as_posix(), safe='/')}"
    return urlunsplit((*urlsplit(destination)[:3], parsed.query, parsed.fragment))


def stage_document(text, *, source, canonical, language, aliases, root, revision, bilingual):
    """Normalize Markdown links outside code fences; retain prose and examples."""
    lines = []
    fence = None
    for line in text.splitlines(keepends=True):
        marker = FENCE.match(line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            lines.append(line)
            continue
        if fence is not None:
            lines.append(line)
            continue
        if LANGUAGE_LINE.fullmatch(line.strip()):
            continue
        def replace(match):
            original = match.group("url")
            bare = original.removeprefix("<").removesuffix(">")
            rewritten = rewrite_url(bare, source=source, canonical=canonical,
                                    language=language, aliases=aliases, root=root,
                                    revision=revision, bilingual=bilingual)
            destination = urlsplit(rewritten)
            generated_link = not destination.scheme and (destination.path.endswith(".html") or "_static" in Path(destination.path).parts)
            if original.startswith("<"):
                rewritten = f"<{rewritten}>"
            return match.group("start") + rewritten + match.group("end") + ("{.external}" if generated_link else "")
        lines.append(LINK.sub(replace, line))
    if language == "ko" and aliases[source.resolve()][1] == "en":
        for index, line in enumerate(lines):
            if line.startswith("# "):
                lines.insert(index + 1, "\n:::{note}\n이 페이지는 아직 한국어로 번역되지 않아 영어 원문을 표시합니다.\n:::\n")
                break
    return "".join(lines)


def prepare_sources(root: Path, *, revision: str, languages=LANGUAGES):
    """Create fresh staging trees and return their manifest."""
    documents = document_sources(root)
    aliases = source_aliases(documents)
    staging = root / "_build/docs-source"
    if staging.exists():
        shutil.rmtree(staging)
    fallback = []
    for language in languages:
        destination = staging / language
        destination.mkdir(parents=True)
        for canonical, sources in documents.items():
            source = sources.get(language, sources["en"])
            if language not in sources:
                fallback.append(canonical.as_posix())
            content = stage_document(source.read_text(encoding="utf-8"), source=source,
                                     canonical=canonical, language=language, aliases=aliases,
                                     root=root, revision=revision, bilingual=len(languages) > 1)
            output = destination / canonical
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(content, encoding="utf-8")
        for asset in (root / "docs").rglob("*"):
            relative = asset.relative_to(root / "docs")
            if not asset.is_file() or asset.suffix in (".md", ".py", ".pyc") or relative.parts[0] in ("_static", "_templates", "_ext", "locales"):
                continue
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(asset, target)
    return {"source_revision": revision, "languages": list(languages),
            "pages_per_language": len(documents), "korean_english_fallback": fallback}


def copy_notices(output: Path):
    """Retain the installed documentation tools' exact license notices."""
    notices = output / "_static/notices"
    notices.mkdir(parents=True, exist_ok=True)
    for name in ("sphinx", "myst-parser", "pydata-sphinx-theme", "sphinx-design"):
        installed = distribution(name)
        licenses = [path for path in installed.files or ()
                    if ".dist-info/licenses/" in str(path) and path.name.lower().startswith("license")]
        if not licenses:
            raise RuntimeError(f"Installed {name} {installed.version} has no license notice")
        for license_file in licenses:
            shutil.copy2(installed.locate_file(license_file), notices / f"{name}-{license_file.name}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=("all", "en", "ko"), default="all")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "_build/docs/html",
                        help="Generated output directory, under this checkout's _build directory")
    args = parser.parse_args(argv)
    output = args.output_dir.resolve()
    build_root = ROOT / "_build"
    private_roots = (build_root / "docs-source", build_root / "docs-doctrees")
    if not output.is_relative_to(build_root) or output == build_root or any(
        output.is_relative_to(private) or private.is_relative_to(output) for private in private_roots
    ):
        parser.error("--output-dir must be under _build/, separate from docs-source/ and docs-doctrees/")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    languages = LANGUAGES if args.language == "all" else (args.language,)
    if output.exists():
        shutil.rmtree(output)
    manifest = prepare_sources(ROOT, revision=revision, languages=languages)
    for language in languages:
        destination = output / "ko" if language == "ko" and len(languages) > 1 else output
        command = [sys.executable, "-m", "sphinx", "-W", "--keep-going", "-b", "html",
                   "-c", str(ROOT / "docs"), "-d", str(build_root / "docs-doctrees" / language),
                   "-E", "-a", "-D", f"language={language}", "-D", f"sipi_bilingual={int(len(languages) > 1)}",
                   str(build_root / "docs-source" / language), str(destination)]
        subprocess.run(command, cwd=ROOT, check=True)
        copy_notices(destination)
    (output / "build-info.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Built {manifest['pages_per_language']} pages per language in {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
