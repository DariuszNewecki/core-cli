"""Terminal output that shows every value exactly as CORE sent it.

Rich reads ``[bold]`` inside a string as formatting and drops it, so code such
as ``text[room]`` used to appear as ``text``. Here only the template, which is
ours, is markup. Values fill its ``{}`` places afterwards and are never parsed.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterator

from rich.console import Console, ConsoleOptions, RenderableType
from rich.segment import Segment
from rich.text import Text


# ID: 5d2f0c8e-71b4-4a3f-9e62-0b8c4d1a7f35
def literal(value: object) -> str:
    """The value as text, with characters a terminal would hide made visible.

    Control and invisible formatting characters (escape sequences, carriage
    returns, text-direction overrides) can make a terminal show something
    else than the text holds; they appear as escapes such as ``\\x1b``.
    """
    return "".join(
        ch.encode("unicode_escape").decode("ascii")
        if ch not in "\n\t" and unicodedata.category(ch) in ("Cc", "Cf")
        else ch
        for ch in str(value)
    )


# ID: c94b1e27-3a58-4d06-8f7b-2e6a9d0c5b18
def styled(value: object, style: str = "") -> Text:
    """A value as literal text in one style. Use it for table cells too."""
    return Text(literal(value), style=style)


# ID: 1e7a6d3b-9c05-4b82-a4d1-f0835c2b6e97
def render(template: str, *values: object) -> Text:
    """Parse the template as markup, then put the values in its ``{}`` places."""
    text = Text.from_markup(template, emoji=False)
    pieces = text.plain.split("{}")
    if len(pieces) != len(values) + 1:
        raise ValueError(f"{len(values)} value(s) for template {template!r}")
    result = Text()
    at = 0
    for piece, value in zip(pieces, [*values, None], strict=True):
        result.append_text(text[at : at + len(piece)])
        at += len(piece)
        if at < len(text):
            shown = value.copy() if isinstance(value, Text) else styled(value)
            for span in text[at : at + 2].spans:
                shown.stylize_before(span.style)
            result.append_text(shown)
            at += 2
    return result


class _Verbatim:
    """Text without Rich's line wrapping and tab expansion."""

    def __init__(self, text: Text, end: str) -> None:
        self._text = text
        self._end = end

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> Iterator[Segment]:
        yield from self._text.render(console, end=self._end)


# ID: 8b3c5f90-e61d-4c27-b5a8-64d7f21e0a9c
class Output:
    """What the commands print with."""

    def __init__(self) -> None:
        self._console = Console()

    # ID: 40e8d7a2-5b1f-4936-8c0e-9f3a72d6b154
    def print(self, template: str = "", *values: object, end: str = "\n") -> None:
        """Print a markup template with literal values in its ``{}`` places."""
        self._console.print(
            _Verbatim(render(template, *values), end), end="", soft_wrap=True
        )

    # ID: f7261b4c-08da-4e53-97b6-a1c50e8d3f42
    def show(self, renderable: RenderableType) -> None:
        """Print a table, panel or rule built from ``styled`` and ``render``."""
        self._console.print(renderable)


console = Output()
