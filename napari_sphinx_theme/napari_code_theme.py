from __future__ import annotations

from typing import ClassVar

from pygments.style import Style  # type: ignore[import-untyped]
from pygments.styles.dracula import DraculaStyle  # type: ignore[import-untyped]
from pygments.token import (  # type: ignore[import-untyped]
    Comment,
    Error,
    Generic,
    Keyword,
    Literal,
    Name,
    Operator,
    Punctuation,
    String,
)


# Pygments style class based on GitHub code style:
# https://git.io/Jz85x
class NapariCodeTheme(Style):  # type: ignore[misc]
    background_color = "#f7f7f7"

    styles: ClassVar[dict[object, str]] = {
        Comment: "italic #6f6f6f",
        Comment.Multiline: "italic #6f6f6f",
        Comment.Preproc: "bold #6f6f6f",
        Comment.Single: "italic #6f6f6f",
        Comment.Special: "bold italic #6f6f6f",
        Error: "bg:#e3d2d2 #a61717",
        Generic.Deleted: "bg:#ffdddd #000000",
        Generic.Emph: "italic #000000",
        Generic.Error: "#990000",
        Generic.Heading: "#6f6f6f",
        Generic.Inserted: "bg:#ddffdd #000000",
        Generic.Output: "#6f6f6f",
        Generic.Prompt: "#555555",
        Generic.Strong: "bold",
        Generic.Subheading: "#6f6f6f",
        Generic.Traceback: "#aa0000",
        Keyword: "bold #7518a1",
        Literal.Number: "#227b81",
        Literal.String: "#0074b8",
        Name: "#000",
        Name.Attribute: "#7518a1",
        Name.Builtin: "bold #7518a1",
        Name.Class: "bold #526f9d",  # was #5471a0: 4.49:1 on #f3f4f5
        Name.Constant: "#7518a1",
        Name.Decorator: "bold #3c5d5d",
        Name.Entity: "#800080",
        Name.Exception: "bold #990000",
        Name.Function: "bold #004166",
        Name.Label: "bold #990000",
        Name.Namespace: "#555555",
        Name.Tag: "#000080",
        Name.Variable: "#7518a1",
        Operator: "#956441",
        Punctuation: "#000",
        String: "#0074b8",
    }


# Dracula, the dark style napari.org uses, with the colours that fall under
# WCAG AA's 4.5:1 lightened just enough, keeping their hue: comments
# (2.8:1), console output (1.4:1) and deleted lines in diffs (1.3:1), on
# the code-block background pydata-sphinx-theme paints (#29313d).
# tests/test_code_contrast.py checks every colour.
DARK_FIXES = {"#6272a4": "#8e99bd", "#44475a": "#9598af", "#8b080b": "#f76d71"}


def _fix(style: str) -> str:
    for old, new in DARK_FIXES.items():
        style = style.replace(old, new)
    return style


class NapariDarkCodeTheme(DraculaStyle):  # type: ignore[misc]
    styles: ClassVar[dict[object, str]] = {
        token: _fix(style) for token, style in DraculaStyle.styles.items()
    }
