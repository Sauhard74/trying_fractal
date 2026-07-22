"""Slugify text line by line."""

import re

_NON_ALNUM_RUN = re.compile(r"[^a-z0-9]+")


def slugify_line(line):
    """Return the slug of a single line (without its trailing newline)."""
    return _NON_ALNUM_RUN.sub("-", line.lower()).strip("-")


def slugify_text(text):
    """Slugify every line of *text*.

    Each input line produces exactly one output line (the slug, possibly
    empty) terminated by ``\\n``. Empty input produces empty output.
    """
    if text == "":
        return ""
    return "".join(slugify_line(line) + "\n" for line in text.splitlines())
