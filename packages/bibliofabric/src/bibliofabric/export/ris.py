"""RIS writer.

The writer is lossy: it drops ``ExportRecord`` fields that RIS has no tag
for (cited-by count, funders, license, references, and the source
identifiers). It writes LF line endings; Zotero and EndNote both read
that variant (the old spec asks for CRLF, which nothing requires).
"""

from collections.abc import Iterable

from ._util import author_name, flatten_lines
from .record import ExportRecord, as_record

_TYPES: dict[str, str] = {
    "article": "JOUR",
    "book": "BOOK",
    "chapter": "CHAP",
    "conference-paper": "CPAPER",
    "dataset": "DATA",
    "preprint": "UNPD",
    "report": "RPRT",
    "thesis": "THES",
    "software": "COMP",
    "other": "GEN",
}


def _ris_date(date: str | None) -> str | None:
    """Rewrite an ISO date as the RIS ``DA`` form: ``2018-02-13`` to ``2018/02/13``."""
    if not date:
        return None
    return date.replace("-", "/") or None


def _record_lines(record: ExportRecord) -> list[str]:
    lines = [f"TY  - {_TYPES.get(record.type, 'GEN')}"]
    lines.extend(
        f"AU  - {flatten_lines(author_name(author))}" for author in record.authors
    )
    if record.year:
        lines.append(f"PY  - {record.year}")
    date = _ris_date(record.date)
    if date:
        lines.append(f"DA  - {date}")
    if record.title:
        lines.append(f"TI  - {flatten_lines(record.title)}")
    if record.venue:
        lines.append(f"T2  - {flatten_lines(record.venue)}")
        lines.append(f"JO  - {flatten_lines(record.venue)}")
    if record.venue_abbreviation:
        lines.append(f"J2  - {flatten_lines(record.venue_abbreviation)}")
    if record.volume:
        lines.append(f"VL  - {record.volume}")
    if record.issue:
        lines.append(f"IS  - {record.issue}")
    if record.first_page:
        lines.append(f"SP  - {record.first_page}")
    if record.last_page:
        lines.append(f"EP  - {record.last_page}")
    if record.publisher:
        lines.append(f"PB  - {flatten_lines(record.publisher)}")
    if record.doi:
        lines.append(f"DO  - {record.doi}")
    if record.url:
        lines.append(f"UR  - {record.url}")
    lines.extend(f"SN  - {identifier}" for identifier in (*record.issns, *record.isbns))
    if record.abstract:
        lines.append(f"AB  - {flatten_lines(record.abstract)}")
    lines.extend(f"KW  - {flatten_lines(keyword)}" for keyword in record.keywords)
    if record.language:
        lines.append(f"LA  - {record.language}")
    lines.append("ER  -")
    return lines


def to_ris(works: Iterable[object]) -> str:
    """Render works as an RIS file.

    Every input is converted with :func:`bibliofabric.export.as_record`,
    so the items can be client work models or hand-built ``ExportRecord``
    objects. Each record ends with ``ER  - `` and the file ends with one
    newline.

    Args:
        works: Work models or ``ExportRecord`` objects.

    Returns:
        The RIS text with LF line endings, or ``""`` for no works.
    """
    chunks = ["\n".join(_record_lines(as_record(work))) for work in works]
    return "\n\n".join(chunks) + ("\n" if chunks else "")


__all__ = ["to_ris"]
