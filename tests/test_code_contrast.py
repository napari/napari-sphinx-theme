"""Every colour in the code styles is readable where it's drawn (WCAG AA, 4.5:1).

A code block's background is the style's own, or, on pages built with
pydata-sphinx-theme, its surface colour (--pst-color-surface), which it
paints behind <pre>. Colours must pass on both.
"""

from __future__ import annotations

from pygments.style import Style  # type: ignore[import-untyped]
from pygments.styles.dracula import DraculaStyle  # type: ignore[import-untyped]

from napari_sphinx_theme import NapariCodeTheme, NapariDarkCodeTheme

WCAG_AA = 4.5
PYDATA_SURFACE = {"light": "#f3f4f5", "dark": "#29313d"}


def _luminance(colour: str) -> float:
    colour = colour.lstrip("#")
    if len(colour) == 3:
        colour = "".join(c * 2 for c in colour)
    channels = [int(colour[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = (
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    )
    return float(0.2126 * r + 0.7152 * g + 0.0722 * b)


def contrast(a: str, b: str) -> float:
    light, dark = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def failing_colours(style: type[Style], surface: str) -> list[str]:
    failing = []
    for token, rules in style:
        if not rules["color"]:
            continue
        backgrounds = (
            [rules["bgcolor"]]
            if rules["bgcolor"]
            else [style.background_color, surface]
        )
        for background in backgrounds:
            ratio = contrast(rules["color"], background)
            if ratio < WCAG_AA:
                colour = rules["color"]
                failing.append(f"{token}: #{colour} on {background} is {ratio:.2f}:1")
    return failing


def test_contrast_matches_known_values() -> None:
    assert round(contrast("#000000", "#ffffff"), 1) == 21.0
    assert round(contrast("#6272a4", "#282a36"), 2) == 3.03  # Dracula's comments


def test_napari_light_meets_wcag_aa() -> None:
    assert not failing_colours(NapariCodeTheme, PYDATA_SURFACE["light"])


def test_napari_dark_meets_wcag_aa() -> None:
    assert not failing_colours(NapariDarkCodeTheme, PYDATA_SURFACE["dark"])


def test_the_check_catches_dracula() -> None:
    """Plain Dracula fails, so the test above can fail."""
    assert failing_colours(DraculaStyle, PYDATA_SURFACE["dark"])
