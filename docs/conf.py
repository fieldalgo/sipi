"""SIPI documentation configuration, used by ``python tools/build_docs.py``."""
from datetime import date
from pathlib import Path
import posixpath
import tomllib


DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
project = "SIPI"
author = "FieldAlgo"
copyright = f"{date.today().year}, FieldAlgo"
release = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
version = release
language = "en"
extensions = ["myst_parser", "sphinx_design"]
source_suffix = {".md": "markdown"}
root_doc = "index"
exclude_patterns = []
myst_enable_extensions = ["colon_fence", "deflist", "dollarmath", "attrs_inline"]
myst_heading_anchors = 6
html_theme = "pydata_sphinx_theme"
html_title = "SIPI documentation"
html_short_title = "SIPI"
BRAND = ROOT / "workbench/ui"
html_favicon = str(BRAND / "sipi-mark.svg")
html_static_path = [str(DOCS / "_static")]
templates_path = [str(DOCS / "_templates")]
html_css_files = ["sipi.css"]
html_show_sourcelink = False
html_copy_source = False
html_theme_options = {
    "logo": {
        "image_light": str(BRAND / "sipi-logo.svg"),
        "image_dark": str(BRAND / "sipi-logo-dark.svg"),
        "alt_text": "SIPI",
        "link": "https://sipi.fieldalgo.com/",
    },
    "github_url": "https://github.com/fieldalgo/sipi",
    "show_prev_next": True,
    "navbar_align": "left",
    "header_links_before_dropdown": 6,
    "navbar_end": ["theme-switcher", "handbook-version.html", "navbar-icon-links", "company-link.html"],
    "navbar_persistent": ["search-button.html", "language-switcher.html"],
    "show_toc_level": 2,
    "navigation_depth": 3,
}


def language_links(app, pagename, templatename, context, doctree):
    """Keep corresponding pages reachable under any hosting prefix."""
    context["sipi_language_links"] = []
    if not app.config.sipi_bilingual or app.builder.name != "html":
        return
    page = app.builder.get_target_uri(pagename)
    current = posixpath.join("ko" if app.config.language == "ko" else "", page)
    directory = posixpath.dirname(current) or "."
    for code, label in (("en", "English"), ("ko", "한국어")):
        target = posixpath.join("ko" if code == "ko" else "", page)
        context["sipi_language_links"].append({
            "code": code, "label": label,
            "href": posixpath.relpath(target, directory),
            "active": code == app.config.language,
        })


def setup(app):
    from pygments.lexers import TextLexer
    # CSV examples are plain delimited text; Pygments has no built-in CSV lexer.
    app.add_lexer("csv", TextLexer)
    app.add_config_value("sipi_bilingual", False, "html", types=[bool])
    app.connect("html-page-context", language_links)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
