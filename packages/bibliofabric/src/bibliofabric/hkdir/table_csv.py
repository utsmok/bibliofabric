"""Readers for the CSV answers of the kanalregister API.

Two shapes exist. The ``bulk-csv`` snapshots are comma-separated files with
one header row. The ``hentCSVTabellData`` answers are semicolon-separated
and carry a preamble of ``#`` status lines before the header. Both yield
typed records validated against the table models; a row that fails
validation raises :class:`bibliofabric.ValidationError` carrying the raw
row.
"""

import csv
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel

from bibliofabric import validate_model

__all__ = ["iter_table_csv"]


def iter_table_csv[M: BaseModel](path: Path | str, model: type[M]) -> Iterator[M]:
    """Yield one record per row of a downloaded ``bulk-csv`` snapshot.

    The file is read row by row, so memory use stays flat. Rows shorter
    than the header get empty strings for their missing cells and cells
    past the header are dropped, mirroring what the API writes. An empty
    file yields nothing.
    """
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        yield from _iter_csv_rows(csv.reader(handle), model)


def iter_query_csv[M: BaseModel](
    text: str,
    model: type[M],
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> Iterator[M]:
    """Yield one record per data row of a ``hentCSVTabellData`` answer.

    ``#``-prefixed status lines and blank lines before the header are
    skipped. The delimiter is the semicolon the API writes.
    """
    raw_lines = text.splitlines()
    start = 0
    while start < len(raw_lines):
        stripped = raw_lines[start].strip()
        if not stripped or stripped.startswith("#"):
            start += 1
        else:
            break
    lines = [line for line in raw_lines[start:] if line.strip()]
    yield from _iter_csv_rows(
        csv.reader(lines, delimiter=";"),
        model,
        request=request,
        response=response,
    )


def _iter_csv_rows[M: BaseModel](
    reader: Iterator[list[str]],
    model: type[M],
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> Iterator[M]:
    header = next(reader, None)
    if header is None:
        return
    width = len(header)
    for cells in reader:
        padded = cells + [""] * (width - len(cells)) if len(cells) < width else cells
        record: dict[str, Any] = dict(zip(header, padded[:width], strict=True))
        yield validate_model(model, record, request=request, response=response)
