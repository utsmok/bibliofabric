"""Bibliometrix data frame writer.

Each row uses the column names of the bibliometrix data frame, as
``oa2bibliometrix()`` in openalexR builds them from OpenAlex works: upper
case WoS-style columns (``AU``, ``TI``, ``SO``, ...), multi-valued fields
joined with ``;``, and a ``DB`` column naming the source. ``SR`` and
``SR_FULL`` repeat the first author, year, and venue, with ``-a``,
``-b``, ... suffixes on collision, as openalexR's ``SR()`` does.

The writer is lossy: fields that neither the bibliometrix layout nor
``ExportRecord`` carries are absent (countries per author, institution
names as separate values, OA status, funding, and the raw OpenAlex
columns of openalexR such as ``id_oa``). ``DT`` mirrors openalexR: the
work type string, upper cased.
"""

from collections.abc import Iterable

from ._util import author_name, dedupe_key
from .record import ExportRecord, as_record


def _rows(records: list[ExportRecord]) -> list[dict[str, object]]:
    sr_used: set[str] = set()
    sr_next_suffix: dict[str, int] = {}
    rows: list[dict[str, object]] = []
    for record in records:
        au = "; ".join(author_name(author) for author in record.authors).upper()
        c1 = "; ".join(
            f"{author_name(author)}; {affiliation}"
            for author in record.authors
            for affiliation in author.affiliations
        ).upper()
        keywords = "; ".join(record.keywords).upper()
        sr_full = ", ".join(
            part
            for part in (
                author_name(record.authors[0]) if record.authors else "NA",
                str(record.year) if record.year else None,
                record.venue,
            )
            if part
        )
        sr_full = " ".join(sr_full.split())
        sr = dedupe_key(
            sr_full,
            sr_used,
            separator="-",
            next_suffix=sr_next_suffix,
        )
        rows.append(
            {
                "AU": au,
                "TI": (record.title or "").upper(),
                "AB": (record.abstract or "").upper(),
                "SO": (record.venue or "").upper(),
                "DT": record.type.upper(),
                "DE": keywords,
                "ID": keywords,
                "C1": c1,
                "RP": c1.split("; ")[0] if c1 else "",
                "CR": "; ".join(record.references),
                "DB": (record.source or "BIBLIOFABRIC").upper(),
                "DI": record.doi or "",
                "JI": record.venue_abbreviation or "",
                "J9": record.venue_abbreviation or "",
                "LA": record.language or "",
                "VL": record.volume or "",
                "IS": record.issue or "",
                "BP": record.first_page or "",
                "EP": record.last_page or "",
                "PB": record.publisher or "",
                "PY": record.year,
                "TC": record.cited_by_count,
                "SR": sr,
                "SR_FULL": sr_full,
            }
        )
    return rows


def to_bibliometrix(works: Iterable[object]) -> list[dict[str, object]]:
    """Render works as bibliometrix data frame rows.

    Every input is converted with :func:`bibliofabric.export.as_record`,
    so the items can be client work models or hand-built ``ExportRecord``
    objects. Each row carries the same columns in the same order; missing
    text fields are ``""`` and missing ``PY``/``TC`` are ``None``, so the
    result passes straight into ``pandas.DataFrame``.

    Args:
        works: Work models or ``ExportRecord`` objects.

    Returns:
        One row per work, or ``[]`` for no works.
    """
    return _rows([as_record(work) for work in works])


__all__ = ["to_bibliometrix"]
