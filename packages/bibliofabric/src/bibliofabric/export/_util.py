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


def _alpha_suffix(index: int) -> str:
    """Return a bijective base-26 suffix: ``0 -> 'a'``, ``25 -> 'z'``, ``26 -> 'aa'``."""
    chars: list[str] = []
    n = index
    while True:
        n, remainder = divmod(n, 26)
        chars.append(chr(ord("a") + remainder))
        if n == 0:
            break
        n -= 1
    return "".join(reversed(chars))


def dedupe_key(
    key: str,
    used: set[str],
    *,
    separator: str = "",
    next_suffix: dict[str, int] | None = None,
) -> str:
    """Return ``key``, or ``key`` with ``a``, ``b``, ..., ``aa`` suffixes when taken."""
    if key not in used:
        used.add(key)
        return key
    suffix = next_suffix.get(key, 0) if next_suffix is not None else 0
    while True:
        candidate = f"{key}{separator}{_alpha_suffix(suffix)}"
        suffix += 1
        if candidate not in used:
            break
    if next_suffix is not None:
        next_suffix[key] = suffix
    used.add(candidate)
    return candidate
