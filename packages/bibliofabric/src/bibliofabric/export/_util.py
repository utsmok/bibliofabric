"""Helpers shared by the export writers."""

from .record import ExportAuthor


def author_name(author: ExportAuthor) -> str:
    """Return ``Family, Given`` when the source splits the name, else the name."""
    if author.family:
        given = f", {author.given}" if author.given else ""
        return f"{author.family}{given}"
    return author.name


def initials(given: str | None) -> str:
    """Return the initials of a given name: ``John A.`` becomes ``J. A.``."""
    if not given:
        return ""
    return " ".join(f"{part[0]}." for part in given.split() if part)


def split_pages(pages: str | None) -> tuple[str | None, str | None]:
    """Split a page range on the first ``-``; ``54-58`` becomes ``54, 58``."""
    if not pages:
        return None, None
    first, separator, last = pages.strip().partition("-")
    if not separator:
        return first.strip() or None, None
    return first.strip() or None, last.strip() or None


def flatten_lines(value: str) -> str:
    """Replace every line separator with one space so a tag stays one line."""
    return " ".join(value.splitlines())


def dedupe_key(key: str, used: set[str]) -> str:
    """Return ``key``, or ``key`` with an ``a``, ``b``, ... suffix when taken."""
    if key not in used:
        used.add(key)
        return key
    suffix = 0
    while f"{key}{chr(ord('a') + suffix)}" in used:
        suffix += 1
    unique = f"{key}{chr(ord('a') + suffix)}"
    used.add(unique)
    return unique
