"""Web of Science tagged plaintext writer.

The output follows the format that ``bibliometrix::convert2df(dbsource =
"wos", format = "plaintext")`` (``isi2df.R``) and VOSviewer read: an
``FN``/``VR`` header, one ``PT ... ER`` block per work, and ``EF`` at the
end. Multi-line fields repeat their two-letter tag on every line, the form
real WoS exports use. Lines end with CRLF, as in a real export.

The writer is lossy: it drops the license, keywords of the venue, and the
OpenAlex-style source identifiers. ``UT`` is not a real WoS id; it carries
``doi:<doi>`` so tools that de-duplicate on ``UT`` still work. ``DT``
values that WoS does not know (``Software``) are passed through as they
are; both parsers keep unknown strings.
"""

from collections.abc import Iterable

from ._util import author_name, flatten_lines, initials
from .record import ExportAuthor, ExportRecord, as_record

_HEADER = ("FN Clarivate Analytics Web of Science", "VR 1.0")

# Publication-type code and document type per WorkType value. Software has
# no WoS counterpart; "Software" is kept as a plain string, and "other"
# falls back to the article shape.
_PT: dict[str, str] = {
    "article": "J",
    "book": "B",
    "chapter": "B",
    "conference-paper": "C",
    "thesis": "T",
}
_DT: dict[str, str] = {
    "article": "Article",
    "book": "Book",
    "chapter": "Book Chapter",
    "conference-paper": "Proceedings Paper",
    "dataset": "Data Paper",
    "preprint": "Preprint",
    "report": "Report",
    "thesis": "Thesis",
    "software": "Software",
}

_LANGUAGE_NAMES = {
    "en": "English",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "it": "Italian",
    "pt": "Portuguese",
    "nl": "Dutch",
    "ru": "Russian",
    "zh": "Chinese",
    "ja": "Japanese",
    "ko": "Korean",
    "ar": "Arabic",
}


def _wos_author(author: ExportAuthor) -> str:
    """``Family, J. A.`` with initials for the given name, else the name."""
    if author.family:
        return f"{author.family}, {initials(author.given)}".rstrip(", ")
    return author.name


def _record_lines(record: ExportRecord) -> list[str]:
    lines = [f"PT {_PT.get(record.type, 'J')}"]
    lines.extend(f"AU {_wos_author(author)}" for author in record.authors)
    lines.extend(f"AF {author_name(author)}" for author in record.authors)
    if record.title:
        lines.append(f"TI {flatten_lines(record.title)}")
    if record.venue:
        lines.append(f"SO {flatten_lines(record.venue)}")
    if record.language:
        lines.append(f"LA {_LANGUAGE_NAMES.get(record.language, record.language)}")
    lines.append(f"DT {_DT.get(record.type, 'Article')}")
    if record.keywords:
        joined = flatten_lines("; ".join(record.keywords))
        lines.append(f"DE {joined}")
        lines.append(f"ID {joined}")
    if record.abstract:
        lines.append(f"AB {flatten_lines(record.abstract)}")
    lines.extend(
        f"C1 {flatten_lines(f'{author_name(author)}; {affiliation}.[Author]')}"
        for author in record.authors
        for affiliation in author.affiliations
    )
    lines.extend(
        f"OI {author_name(author)}; {author.orcid}"
        for author in record.authors
        if author.orcid
    )
    lines.extend(f"CR {flatten_lines(reference)}" for reference in record.references)
    if record.cited_by_count is not None:
        lines.append(f"TC {record.cited_by_count}")
    if record.year:
        lines.append(f"PY {record.year}")
    if record.volume:
        lines.append(f"VL {record.volume}")
    if record.issue:
        lines.append(f"IS {record.issue}")
    if record.first_page:
        lines.append(f"BP {record.first_page}")
    if record.last_page:
        lines.append(f"EP {record.last_page}")
    if record.doi:
        lines.append(f"DI {record.doi}")
        lines.append(f"UT doi:{record.doi}")
    if record.pmid:
        lines.append(f"PM {record.pmid}")
    lines.append("ER")
    return lines


def to_wos(works: Iterable[object]) -> str:
    """Render works as Web of Science tagged plaintext.

    Every input is converted with :func:`bibliofabric.export.as_record`,
    so the items can be client work models or hand-built ``ExportRecord``
    objects. The output starts with the ``FN``/``VR`` header, ends with
    ``EF``, and uses CRLF line endings.

    Args:
        works: Work models or ``ExportRecord`` objects.

    Returns:
        The WoS plaintext, or ``""`` for no works.
    """
    blocks = ["\r\n".join(_record_lines(as_record(work))) for work in works]
    if not blocks:
        return ""
    lines = [*_HEADER, *"\r\n\r\n".join(blocks).split("\r\n"), "", "EF"]
    return "\r\n".join(lines) + "\r\n"


__all__ = ["to_wos"]
