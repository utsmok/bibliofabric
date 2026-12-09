"""Readers for the JCT published CSV exports.

Both exports are comma-separated Google Sheets answers with one header
row: the index (one row per agreement and relationship group) and the
per-agreement sheets (a journals x institutions cross product). The
readers decode the bytes, check the columns the models read, and yield
one validated record per row; a row that fails validation raises
:class:`bibliofabric.ValidationError` carrying the raw row.

The file is read row by row, so memory use stays flat on the large
sheets. Rows shorter than the header get empty strings for their
missing cells and cells past the header are dropped, mirroring what a
CSV reader answers for the real exports. Rows whose every cell is
empty are skipped.
"""

import csv
import io
import re
from collections.abc import Iterator
from typing import Any

import httpx
from pydantic import BaseModel

from bibliofabric import ValidationError, validate_model

__all__ = [
    "INDEX_REQUIRED_COLUMNS",
    "SHEET_COLUMNS",
    "iter_index_rows",
    "iter_sheet_rows",
]

#: Columns the index must carry for the reads to work (the set
#: journal-browser checks today). ``Relationship`` is read when present
#: but not required: the index keeps listing the agreement without it.
INDEX_REQUIRED_COLUMNS = frozenset(
    {"ESAC ID", "Data URL", "End Date", "C/A Only", "Last Reviewed"}
)

#: Columns an agreement sheet must carry (journal half and institution
#: half of the cross product).
SHEET_COLUMNS = frozenset(
    {
        "Journal Name",
        "ISSN (Print)",
        "ISSN (Online)",
        "ROR ID",
        "Institution Name",
        "Institution First Seen",
        "Institution Last Seen",
        "Journal First Seen",
        "Journal Last Seen",
    }
)

#: ``Journal Name.0`` -> ``("Journal Name", "0")``: a pandas-style
#: suffix that an export with a duplicated header column adds to the
#: copy (the ``asme2025delft`` sheet ships ``Journal Name.0`` where
#: ``Journal Name`` is expected).
_SUFFIXED_HEADER_RE = re.compile(r"(.+)\.(\d+)$")


def _decode(data: bytes | str) -> str:
    """Decode a response body; the exports are UTF-8, often with a BOM."""
    if isinstance(data, bytes):
        return data.decode("utf-8-sig", errors="replace")
    return data


def _normalise_suffixed_header(
    header: list[str], required: frozenset[str]
) -> list[str]:
    """Rename ``<Required>.<digits>`` header cells to the required column.

    Agreement sheets exported from a source with a duplicated header
    column carry pandas-style suffixes. When the plain name is absent,
    the suffixed column stands in for it; an exact column always wins.
    """
    present = set(header)
    renamed = list(header)
    for column in sorted(required - present):
        for index, name in enumerate(renamed):
            if name.startswith(f"{column}.") and _SUFFIXED_HEADER_RE.fullmatch(name):
                renamed[index] = column
                break
    return renamed


def _iter_csv_rows[M: BaseModel](
    text: str,
    model: type[M],
    required: frozenset[str],
    *,
    source: str,
    normalise_suffixes: bool = False,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> Iterator[M]:
    """Yield one validated record per data row of the CSV ``text``."""
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header is None:
        raise ValidationError(
            f"{source} payload has no header row; the export is empty or "
            "the sheet is no longer published",
            raw=text[:200],
            error=ValueError("empty CSV payload"),
            model_name=model.__name__,
            request=request,
            response=response,
        )
    if normalise_suffixes:
        header = _normalise_suffixed_header(header, required)
    missing = sorted(required - set(header))
    if missing:
        raise ValidationError(
            f"{source} is missing required columns {missing}; "
            "the export layout changed upstream",
            raw=header,
            error=ValueError(f"missing columns {missing}"),
            model_name=model.__name__,
            request=request,
            response=response,
        )
    width = len(header)
    for cells in reader:
        if not any(cell.strip() for cell in cells):
            continue
        padded = cells + [""] * (width - len(cells)) if len(cells) < width else cells
        record: dict[str, Any] = dict(zip(header, padded[:width], strict=True))
        yield validate_model(model, record, request=request, response=response)


def iter_index_rows[M: BaseModel](
    data: bytes | str,
    model: type[M],
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> Iterator[M]:
    """Yield one record per row of the Transformative Agreement Index.

    ``data`` is the response body of :meth:`AgreementsResource.list`
    (or the bytes of a landed copy read with ``Path.read_bytes()``).
    A row without an ``ESAC ID`` or a ``Data URL`` still yields; callers
    skip such rows the way journal-browser does, because the client
    returns the index verbatim.
    """
    yield from _iter_csv_rows(
        _decode(data),
        model,
        INDEX_REQUIRED_COLUMNS,
        source="jct index",
        request=request,
        response=response,
    )


def iter_sheet_rows[M: BaseModel](
    data: bytes | str,
    model: type[M],
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> Iterator[M]:
    """Yield one record per cross-product row of an agreement sheet.

    ``data`` is the response body of :meth:`SheetsResource.fetch` (or
    the bytes of a landed copy). A duplicated header column with a
    pandas-style suffix (``Journal Name.0``) stands in for the plain
    column when the plain one is absent.
    """
    yield from _iter_csv_rows(
        _decode(data),
        model,
        SHEET_COLUMNS,
        source="jct agreement sheet",
        normalise_suffixes=True,
        request=request,
        response=response,
    )
