"""Word/heading/link statistics and heading outline for Markdown text."""

import re

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_INLINE_LINK = re.compile(r"(?<!!)\[[^\]]*\]\([^)]*\)")


def analyze(text):
    """Return ``(words, headings, links)`` for Markdown *text*.

    ``headings`` is a list of ``(level, heading_text)`` tuples in file order.
    """
    words = len(text.split())
    headings = []
    for line in text.splitlines():
        m = _HEADING.match(line)
        if m:
            headings.append((len(m.group(1)), m.group(2).strip()))
    links = len(_INLINE_LINK.findall(text))
    return words, headings, links


def format_stats(words, headings, links):
    """Render the exact mdstats output (ends with a trailing newline)."""
    lines = [
        f"words: {words}",
        f"headings: {len(headings)}",
        f"links: {links}",
    ]
    for level, text in headings:
        lines.append("  " * (level - 1) + text)
    return "\n".join(lines) + "\n"
