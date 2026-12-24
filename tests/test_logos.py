"""Sites get napari's logo and favicon from the theme, unless they set their own."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from napari_resources import logo_path, special_logo_path
from sphinx.application import Sphinx
from sphinx.util.docutils import docutils_namespace

if TYPE_CHECKING:
    from pathlib import Path

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>'


def build(root: Path, conf: str = "", builder: str = "html") -> Path:
    """Build a two-page site with this conf.py, warnings as errors."""
    src, out = root / "src", root / "out"
    (src / "sub").mkdir(parents=True)
    (src / "own.svg").write_text(SVG)
    (src / "conf.py").write_text(
        f'html_theme = "napari_sphinx_theme"\nhtml_title = "my plugin"\n{conf}\n'
    )
    (src / "index.rst").write_text("Home\n====\n\n.. toctree::\n\n   sub/page\n")
    (src / "sub" / "page.rst").write_text("Page\n====\n")
    with docutils_namespace():  # several builds in one process
        app = Sphinx(
            src, src, out, root / "tree", builder, status=None, warningiserror=True
        )
        app.build()
    assert app.statuscode == 0
    return out


def logos(page: Path) -> list[str]:
    return re.findall(r'<img src="([^"]+)" class="logo__image', page.read_text("utf-8"))


def favicons(page: Path) -> list[str]:
    links = re.findall(
        r'<link[^>]*rel="(?:icon|apple-touch-icon)"[^>]*>', page.read_text("utf-8")
    )
    return [re.findall(r'href="([^"]+)"', link)[0] for link in links]


def has_name(page: Path) -> bool:
    return bool(re.search(r'logo__title">my plugin<', page.read_text("utf-8")))


@pytest.mark.parametrize(
    ("builder", "page"), [("html", "sub/page.html"), ("dirhtml", "sub/page/index.html")]
)
def test_a_site_gets_the_napari_logo_and_favicons(
    tmp_path: Path, builder: str, page: str
) -> None:
    subpage = build(tmp_path, builder=builder) / page
    light, dark = logos(subpage)
    assert (subpage.parent / light).read_bytes() == logo_path(mode="light").read_bytes()
    assert (subpage.parent / dark).read_bytes() == logo_path(mode="dark").read_bytes()
    assert has_name(subpage)

    svg, *pngs = (subpage.parent / href for href in favicons(subpage))
    assert svg.read_bytes() == special_logo_path("silhouette-theme-aware").read_bytes()
    assert len(pngs) == 2
    assert all(png.is_file() for png in pngs)


@pytest.mark.parametrize(
    "conf",
    [
        'html_logo = "own.svg"',
        'html_theme_options = {"logo": {"image_light": "own.svg", "image_dark": "own.svg"}}',
    ],
)
def test_a_sites_own_logo_wins(tmp_path: Path, conf: str) -> None:
    out = build(tmp_path, conf)
    assert logos(out / "index.html") == ["_static/own.svg"] * 2
    assert not has_name(out / "index.html")
    assert not list((out / "_static").glob("gradient-*"))


def test_other_logo_options_are_kept(tmp_path: Path) -> None:
    options = '{"logo": {"text": "", "link": "https://napari.org"}}'
    out = build(tmp_path, f"html_theme_options = {options}")
    page = (out / "index.html").read_text("utf-8")
    assert len(logos(out / "index.html")) == 2
    assert '<a class="navbar-brand logo" href="https://napari.org">' in page
    assert not has_name(out / "index.html")


def test_a_sites_own_favicon_wins(tmp_path: Path) -> None:
    out = build(tmp_path, 'html_favicon = "own.svg"')
    assert favicons(out / "index.html") == ["_static/own.svg"]


def test_sphinx_favicon_wins(tmp_path: Path) -> None:
    """Most napari sites set theirs with the sphinx-favicon extension."""
    pytest.importorskip("sphinx_favicon")
    conf = 'extensions = ["sphinx_favicon"]\nhtml_static_path = ["own.svg"]\nfavicons = ["own.svg"]'
    out = build(tmp_path, conf)
    assert [href.split("/")[-1] for href in favicons(out / "index.html")] == ["own.svg"]


def test_an_epub_build_is_left_alone(tmp_path: Path) -> None:
    """A site can list the theme in ``extensions``; an epub has none of its files."""
    conf = 'extensions = ["napari_sphinx_theme"]\nversion = "1"\ncopyright = "napari"'
    build(tmp_path, conf, builder="epub")
