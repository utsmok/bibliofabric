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

from pydantic import BaseModel, ValidationError as PydanticValidationError

from bibliofabric.exceptions import ValidationError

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


def iter_query_csv[M: BaseModel](text: str, model: type[M]) -> Iterator[M]:
    """Yield one record per data row of a ``hentCSVTabellData`` answer.

    ``#``-prefixed status lines and blank lines before the header are
    skipped. The delimiter is the semicolon the API writes.
    """
    lines = [
        line for line in text.splitlines() if line.strip() and not line.startswith("#")
    ]
    yield from _iter_csv_rows(csv.reader(lines, delimiter=";"), model)


def _iter_csv_rows[M: BaseModel](
    reader: Iterator[list[str]], model: type[M]
) -> Iterator[M]:
    header = next(reader, None)
    if header is None:
        return
    width = len(header)
    for cells in reader:
        padded = cells + [""] * (width - len(cells)) if len(cells) < width else cells
        record: dict[str, Any] = dict(zip(header, padded[:width], strict=True))
        try:
            yield model.model_validate(record)
        except PydanticValidationError as error:
            raise ValidationError(
                f"A {model.__name__} row failed validation.",
                raw=record,
                error=error,
                model_name=model.__name__,
            ) from error
