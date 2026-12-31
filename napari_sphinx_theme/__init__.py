from __future__ import annotations

import json
import shutil
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from .napari_code_theme import NapariCodeTheme

# Sphinx and docutils are imported for type hints only, so importing this
# package needs only Pygments. Sites built without Sphinx (the hub,
# workshops) can then install it with --no-deps and use the napari Pygments
# style, e.g. `pygmentize -S napari`.
if TYPE_CHECKING:
    from docutils.nodes import Node
    from sphinx.application import Sphinx

try:
    from ._version import version as __version__
except ImportError:
    __version__ = "not-installed"

__all__ = ["NapariCodeTheme", "__version__", "get_html_theme_path", "setup"]

TEMPLATE_SECTIONS: list[str] = [
    "theme_navbar_start",
    "theme_navbar_center",
    "theme_navbar_end",
    "theme_footer_items",
    "theme_page_sidebar_items",
    "theme_left_sidebar_end",
    "sidebars",
]


BRAND = Path(__file__).parent / "static" / "brand"


@cache
def brand_links() -> dict[str, list[dict[str, str]]]:
    """The links napari sites share (brand/links.json), such as the footer's."""
    links = json.loads((BRAND / "links.json").read_text(encoding="utf-8"))
    return cast("dict[str, list[dict[str, str]]]", links)


def setup_html_template_context(
    app: Sphinx,
    pagename: str,
    templatename: str,
    context: dict[str, Any],
    doctree: Node,
) -> None:
    """Update template names for page build and setup html context."""
    context["napari_footer_links"] = brand_links()["footer"]
    context["napari_favicons"] = uses_napari_favicons(app)

    for section in TEMPLATE_SECTIONS:
        section_value = context.get(section)
        if section_value:
            # Break apart `,` separated strings so we can use , in the defaults
            if isinstance(section_value, str):
                context[section] = [ii.strip() for ii in section_value.split(",")]

            # Add `.html` to templates with no suffix
            section_value = context.get(section)
            if isinstance(section_value, list):
                for ii, template in enumerate(section_value):
                    if not Path(template).suffix:
                        context[section][ii] = template + ".html"


def builds_web_pages(app: Sphinx) -> bool:
    """Whether this build uses the theme. An epub is HTML too, with a theme of its own."""
    return bool(app.builder.format == "html" and app.builder.name != "epub")


def set_default_logo(app: Sphinx, theme: dict[str, Any]) -> None:
    """Show the napari logo, light and dark, unless the site sets a logo of its own."""
    logo = theme.get("logo") or {}
    if app.config.html_logo or "image_light" in logo or "image_dark" in logo:
        return

    from napari_resources import logo_path  # noqa: PLC0415

    # pydata-sphinx-theme copies both files and switches them with the page's
    # mode. It hides the site's name when there is a logo, so keep the name.
    theme["logo"] = {
        "text": app.config.html_title,
        **logo,
        "image_light": str(logo_path(mode="light")),
        "image_dark": str(logo_path(mode="dark")),
    }


def uses_napari_favicons(app: Sphinx) -> bool:
    """Whether the site sets no favicon, by Sphinx, sphinx-favicon or pydata's option."""
    return not (
        app.config.html_favicon
        or getattr(app.config, "favicons", None)
        or app.builder.theme_options.get("favicons")
    )


def copy_favicon(app: Sphinx, exception: Exception | None) -> None:
    """Put napari-resources' favicon beside the PNG ones, which it doesn't have."""
    if exception or not builds_web_pages(app) or not uses_napari_favicons(app):
        return

    from napari_resources import special_logo_path  # noqa: PLC0415

    favicons = Path(app.outdir) / "_static" / "brand" / "favicon"
    shutil.copyfile(
        special_logo_path("silhouette-theme-aware"),
        favicons / "silhouette-theme-aware.svg",
    )


def set_config_defaults(app: Sphinx) -> None:
    """Set default config values for theme."""
    try:
        theme: dict[str, Any] | None = app.builder.theme_options
    except AttributeError:
        theme = None
    if not theme:
        theme = {}

    if builds_web_pages(app):
        set_default_logo(app, theme)

    # Update the HTML theme config
    app.builder.theme_options = theme


def get_html_theme_path() -> list[str]:
    """Return list of HTML theme paths."""
    return [str(Path(__file__).parent.parent.resolve())]


# For more details, see:
# https://www.sphinx-doc.org/en/master/development/theming.html#distribute-your-theme-as-a-python-package
def setup(app: Sphinx) -> dict[str, Any]:
    """Setup the Sphinx theme extension."""
    here = Path(__file__).parent.resolve()

    # register theme with Sphinx
    app.add_html_theme("napari_sphinx_theme", str(here))

    # connect event handlers for configuration and template processing
    app.connect("builder-inited", set_config_defaults)
    app.connect("html-page-context", setup_html_template_context)
    app.connect("build-finished", copy_favicon)

    # add sidebar templates to the search path for templates
    app.config.templates_path.append(str(here / "_templates"))

    # The footer includes its icons by file name: the theme's from brand/icons/,
    # napari's silhouette from napari-resources. Imported here, not at the top,
    # so importing the package (the Pygments style) needs only Pygments.
    from napari_resources import special_logo_path  # noqa: PLC0415

    logos = special_logo_path("silhouette-current-color").parent
    app.config.templates_path.extend([str(BRAND / "icons"), str(logos)])

    return {"version": __version__, "parallel_read_safe": True}
