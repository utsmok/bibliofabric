"""BibTeX writer.

The writer is lossy: it drops ``ExportRecord`` fields that BibTeX has no
standard key for (PMID, arXiv id, cited-by count, funders, license,
references, and the source identifiers). It keeps ``doi``, ``url``,
``issn``, ``isbn``, ``abstract``, and ``keywords`` as non-standard keys,
which Zotero, JabRef, and biblatex all read. An entry type that has no
BibTeX counterpart (dataset, software) becomes ``@misc``.
"""

from collections.abc import Iterable

from ._util import author_name, dedupe_key
from .record import ExportRecord, as_record

_ENTRY_TYPES: dict[str, str] = {
    "article": "article",
    "book": "book",
    "chapter": "incollection",
    "conference-paper": "inproceedings",
    "dataset": "misc",
    "preprint": "unpublished",
    "report": "techreport",
    "thesis": "phdthesis",
    "software": "misc",
    "other": "misc",
}

# The journal-style key carries the venue for entries that appeared in a
# periodical; chapters and conference papers carry it as the enclosing work.
_JOURNAL_TYPES = frozenset(
    {"article", "dataset", "preprint", "report", "software", "other"}
)

_ESCAPES = (
    ("\\", r"\textbackslash{}"),
    ("{", r"\{"),
    ("}", r"\}"),
    ("&", r"\&"),
    ("%", r"\%"),
    ("$", r"\$"),
    ("#", r"\#"),
    ("_", r"\_"),
    ("^", r"\^{}"),
    ("~", r"\textasciitilde{}"),
)


def _escape(value: str) -> str:
    """Escape the characters that TeX would otherwise interpret."""
    for char, replacement in _ESCAPES:
        value = value.replace(char, replacement)
    return value


def _first_title_word(title: str | None) -> str:
    """The first alphanumeric word of the title, lower-cased."""
    if not title:
        return "untitled"
    for raw in title.split():
        word = "".join(char for char in raw if char.isalnum())
        if word:
            return word.lower()
    return "untitled"


def citation_key(
    record: ExportRecord,
    used: set[str],
    next_suffix: dict[str, int] | None = None,
) -> str:
    """Build the ``familyyearword`` key and suffix ``a``, ``b``, ... on collision."""
    author = record.authors[0] if record.authors else None
    family = (author.family or author.name or "").strip() if author else ""
    family = "".join(char for char in family if char.isalpha()) or "anon"
    key = f"{family.lower()}{record.year or 'nd'}{_first_title_word(record.title)}"
    return dedupe_key(key, used, next_suffix=next_suffix)


def _entry(
    record: ExportRecord,
    used: set[str],
    next_suffix: dict[str, int] | None = None,
) -> str:
    lines = [
        f"@{_ENTRY_TYPES.get(record.type, 'misc')}{{{citation_key(record, used, next_suffix)},"
    ]

    def add(key: str, value: str | None) -> None:
        if value:
            lines.append(f"  {key} = {{{_escape(value)}}},")

    if record.authors:
        add("author", " and ".join(author_name(a) for a in record.authors))
    add("title", record.title)
    add("year", str(record.year) if record.year else None)
    if record.venue:
        add("journal" if record.type in _JOURNAL_TYPES else "booktitle", record.venue)
    add("volume", record.volume)
    add("number", record.issue)
    if record.first_page:
        pages = record.first_page
        if record.last_page:
            pages = f"{pages}--{record.last_page}"
        add("pages", pages)
    add("publisher", record.publisher)
    add("doi", record.doi)
    add("url", record.url)
    add("issn", " ".join(record.issns) or None)
    add("isbn", " ".join(record.isbns) or None)
    add("abstract", record.abstract)
    add("keywords", ", ".join(record.keywords) or None)
    add("language", record.language)
    lines.append("}")
    return "\n".join(lines)


def to_bibtex(works: Iterable[object]) -> str:
    """Render works as a BibTeX bibliography.

    Every input is converted with :func:`bibliofabric.export.as_record`, so
    the items can be client work models or hand-built ``ExportRecord``
    objects. Citation keys are ``familyyearword`` with ``a``, ``b``, ...
    suffixes on collision; the same list always produces the same keys.

    Args:
        works: Work models or ``ExportRecord`` objects.

    Returns:
        The BibTeX source with one entry per work, or ``""`` for no works.
    """
    used: set[str] = set()
    next_suffix: dict[str, int] = {}
    entries = [_entry(as_record(work), used, next_suffix) for work in works]
    return "\n\n".join(entries) + ("\n" if entries else "")


__all__ = ["citation_key", "to_bibtex"]
