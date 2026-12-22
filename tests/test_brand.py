"""The brand folder stays in step with the theme and works without Sphinx."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from napari_resources import special_logo_path

from napari_sphinx_theme import setup_html_template_context

ROOT = Path(__file__).parent.parent
BRAND = ROOT / "napari_sphinx_theme" / "static" / "brand"
THEME_CSS = ROOT / "napari_sphinx_theme" / "static" / "css" / "napari-sphinx-theme.css"

sys.path.insert(0, str(ROOT / "scripts"))
from build_brand import pygments_css  # noqa: E402


def test_pygments_css_is_up_to_date() -> None:
    committed = (BRAND / "pygments.css").read_text(encoding="utf-8")
    assert committed == pygments_css(), (
        "Regenerate it: uv run --no-project --with pygments python scripts/build_brand.py"
    )


def test_theme_css_imports_the_tokens() -> None:
    assert "@import url('../brand/napari-tokens.css');" in THEME_CSS.read_text("utf-8")


def test_every_napari_variable_the_theme_uses_is_defined() -> None:
    """A variable used but defined nowhere is a colour that silently vanishes."""
    tokens = (BRAND / "napari-tokens.css").read_text("utf-8")
    theme = THEME_CSS.read_text("utf-8")
    defined = set(re.findall(r"(--napari-[\w-]+)\s*:", tokens + theme))
    used = set(re.findall(r"var\((--napari-[\w-]+)", tokens + theme))
    assert used <= defined, f"used but not defined: {sorted(used - defined)}"


def _light_dark_pairs(css: str) -> dict[str, tuple[str, str]]:
    """Each role written as light-dark(a, b): {role: (a, b)}. var() may nest."""
    pairs = {}
    found = re.findall(r"(--napari-[\w-]+):\s*light-dark\((.*?)\);", css, re.DOTALL)
    for name, value in found:
        light, dark = re.split(r",\s*(?![^()]*\))", value.strip())
        pairs[name] = (light.strip(), dark.strip())
    return pairs


def test_fallback_for_old_browsers_matches_the_light_dark_pairs() -> None:
    """Browsers without light-dark() get the same values, light and dark."""
    tokens = (BRAND / "napari-tokens.css").read_text("utf-8")
    main, fallback = tokens.split("@supports not (color: light-dark(#000, #fff))", 1)
    pairs = _light_dark_pairs(main)
    assert pairs, "no light-dark() roles"
    light_block, dark_block = fallback.split("html.dark {", 1)
    declarations = re.compile(r"(--napari-[\w-]+):\s*([^;]+);")
    assert dict(declarations.findall(light_block)) == {
        name: light for name, (light, _) in pairs.items()
    }
    assert dict(declarations.findall(dark_block)) == {
        name: dark for name, (_, dark) in pairs.items()
    }


def test_a_chosen_mode_sets_the_color_scheme() -> None:
    """light-dark() follows color-scheme, so each way of choosing a mode sets it."""
    tokens = (BRAND / "napari-tokens.css").read_text("utf-8")
    for mode in ("light", "dark"):
        assert re.search(
            rf"html\[data-theme='{mode}'\],\s*html\.{mode} \{{\s*color-scheme: {mode};",
            tokens,
        ), f"no color-scheme: {mode} for a page that chose it"


@pytest.mark.parametrize(
    "icon", sorted(BRAND.glob("icons/*.svg")), ids=lambda p: p.name
)
def test_icons_take_the_text_colour(icon: Path) -> None:
    svg = icon.read_text("utf-8")
    assert "currentColor" in svg
    assert not re.search(
        r"(fill|stroke)[=:]\s*\"?(white|#fff\b|#ffffff)", svg, re.IGNORECASE
    )
    assert 'viewBox="' in svg


# Sites paste these SVGs straight into their pages, so an icon is code: it
# runs with the page's permissions. Each pattern is something an SVG can use
# to run script, embed HTML, or load from elsewhere.
UNSAFE_IN_SVG = {
    "script": r"<script\b",
    "event handler": r"\son[a-z]+\s*=",
    "embedded HTML": r"<foreignObject\b",
    "external reference": r"(?:xlink:)?href\s*=\s*[\"'](?!#)",
    "javascript: URL": r"javascript:",
    "CSS that loads something": r"url\(\s*[\"']?(?!#)|@import",
    "animation that sets attributes": r"<(?:set|animate)\b[^>]*attributeName\s*=\s*[\"'](?:href|on)",
}


@pytest.mark.parametrize(
    "icon", sorted(BRAND.glob("icons/*.svg")), ids=lambda p: p.name
)
def test_icons_cannot_run_code_or_load_anything(icon: Path) -> None:
    svg = icon.read_text("utf-8")
    found = [
        what
        for what, pattern in UNSAFE_IN_SVG.items()
        if re.search(pattern, svg, re.IGNORECASE)
    ]
    assert not found, f"{icon.name} contains: {', '.join(found)}"


@pytest.mark.parametrize(
    "icon", sorted(BRAND.glob("icons/*.svg")), ids=lambda p: p.name
)
def test_icons_define_no_ids(icon: Path) -> None:
    """Icons are pasted inline, often more than once a page, and ids must be unique.

    A clashing id makes url(#id) references (clip paths, gradients) point at
    another icon's element.
    """
    assert not re.search(r"\sid\s*=", icon.read_text("utf-8")), (
        f"{icon.name} defines an id"
    )


@pytest.mark.parametrize("name", ["napari-tokens.css", "pygments.css"])
def test_brand_css_loads_nothing(name: str) -> None:
    """Copied CSS must not fetch from elsewhere (tracking, or swapping content)."""
    css = (BRAND / name).read_text("utf-8")
    assert not re.search(r"url\(|@import|expression\(", css, re.IGNORECASE)


def test_pygments_style_needs_no_sphinx() -> None:
    """Importing the package (the Pygments entry point does) must not import Sphinx."""
    code = (
        "import sys, napari_sphinx_theme; "
        "bad = [m for m in ('sphinx', 'docutils') if m in sys.modules]; "
        "sys.exit(f'imported {bad}' if bad else 0)"
    )
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)


FOOTER_TEMPLATE = ROOT / "napari_sphinx_theme" / "napari-footer-links.html"


def _footer_links() -> list[dict[str, str]]:
    links = json.loads((BRAND / "links.json").read_text("utf-8"))
    return cast("list[dict[str, str]]", links["footer"])


def test_footer_links_are_complete() -> None:
    """Every link has the four fields, goes over https and has an icon the footer can include."""
    links = _footer_links()
    assert links
    for link in links:
        assert set(link) == {"label", "title", "url", "icon"}, link
        assert link["url"].startswith("https://"), link
        if link["icon"] == "napari":  # from napari-resources
            assert special_logo_path("silhouette-current-color").is_file()
        else:
            assert (BRAND / "icons" / f"{link['icon']}.svg").is_file(), link


def test_footer_template_takes_its_links_from_the_brand_folder() -> None:
    """The theme's footer and other sites draw from one list: no links written in the template."""
    template = FOOTER_TEMPLATE.read_text("utf-8")
    assert "for link in napari_footer_links" in template
    assert "https://" not in template
    assert "link.icon" in template


def test_pages_get_the_footer_links() -> None:
    context: dict[str, Any] = {}
    app = SimpleNamespace(
        config=SimpleNamespace(html_favicon=None),
        builder=SimpleNamespace(theme_options={}),
    )
    setup_html_template_context(app, "index", "page.html", context, None)  # type: ignore[arg-type]
    assert context["napari_footer_links"] == _footer_links()
