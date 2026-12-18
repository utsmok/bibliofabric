"""Readers for the Retraction Watch CSV export (pure; no HTTP).

Crossref publishes the Retraction Watch database as one CSV file,
refreshed daily on the ``crossref/retraction-watch-data`` GitLab
repository and mirrored unchanged by the Crossref labs service. The
functions here parse any landed or in-memory copy of that file into
:class:`~bibliofabric.crossref.RetractionWatchRecord` rows;
:class:`~bibliofabric.crossref.RetractionWatchResource` streams the
download and feeds its text through the same
:class:`RetractionWatchCsvReader`.
"""

import codecs
import csv
from collections.abc import Iterable, Iterator
from pathlib import Path

import httpx

from bibliofabric import ValidationError, validate_model
from bibliofabric.ids import normalize_doi

from .models import RetractionWatchRecord

__all__ = [
    "RETRACTION_WATCH_CSV_URL",
    "RETRACTION_WATCH_LABS_URL",
    "REQUIRED_COLUMNS",
    "RetractionWatchCsvReader",
    "group_retractions_by_doi",
    "iter_retraction_watch_rows",
    "parse_retraction_watch",
]

#: Canonical source: the raw CSV on the main branch of the GitLab
#: repository that Crossref maintains. It is the upstream copy with
#: commit history, and the labs mirror below serves the same bytes.
RETRACTION_WATCH_CSV_URL = (
    "https://gitlab.com/crossref/retraction-watch-data/-/raw/main/retraction_watch.csv"
)

#: Mirror of the same export served by the Crossref labs service. The
#: bytes are identical except that this copy uses CRLF line endings.
RETRACTION_WATCH_LABS_URL = "https://api.labs.crossref.org/data/retractionwatch"

#: Columns a CSV must carry for the readers to work. The export adds one
#: trailing unnamed (empty) column behind ``Notes``; that column is
#: ignored, not required.
REQUIRED_COLUMNS = frozenset(
    {
        "Record ID",
        "Title",
        "Subject",
        "Institution",
        "Journal",
        "Publisher",
        "Country",
        "Author",
        "URLS",
        "ArticleType",
        "RetractionDate",
        "RetractionDOI",
        "RetractionPubMedID",
        "OriginalPaperDate",
        "OriginalPaperDOI",
        "OriginalPaperPubMedID",
        "RetractionNature",
        "Reason",
        "Paywalled",
        "Notes",
    }
)


def _clean(cell: str | None) -> str | None:
    """Return the stripped cell text, or ``None`` when the cell is empty."""
    if cell is None:
        return None
    value = cell.strip()
    return value or None


def _split_list(cell: str | None) -> list[str]:
    """Split a semicolon-separated column into its stripped entries.

    The export ends most entries with a stray ``;``; empty parts drop.
    """
    if cell is None:
        return []
    return [part.strip() for part in cell.split(";") if part.strip()]


def _split_reasons(cell: str | None) -> list[str]:
    """Split the ``Reason`` column, dropping empties and the ``+`` marker.

    The export prefixes every reason with ``+`` (older rows used ``+`` and
    ``-`` to mark which reasons apply); only the ``+`` is stripped, so a
    historical ``-``-prefixed part keeps its ``-``.
    """
    parts = _split_list(cell)
    return [part.removeprefix("+") for part in parts]


def _maybe_doi(cell: str | None) -> str | None:
    """Normalize a DOI cell to the bare lower-case DOI, or ``None``."""
    value = _clean(cell)
    return normalize_doi(value) if value else None


def _maybe_pubmed_id(cell: str | None) -> str | None:
    """Return the PubMed ID text, or ``None`` for the ``0`` placeholder."""
    value = _clean(cell)
    return value if value and value != "0" else None


def _paywalled(cell: str | None) -> bool | None:
    """Map ``Yes``/``No`` to ``True``/``False``; other cells map to ``None``."""
    value = _clean(cell)
    if value == "Yes":
        return True
    if value == "No":
        return False
    return None


def _record_from_row(
    row: dict[str, str],
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> RetractionWatchRecord:
    """Map one header-keyed row onto a validated record."""
    payload = {
        "record_id": (row.get("Record ID") or "").strip(),
        "title": _clean(row.get("Title")),
        "subjects": _split_list(row.get("Subject")),
        "institutions": _split_list(row.get("Institution")),
        "journal": _clean(row.get("Journal")),
        "publisher": _clean(row.get("Publisher")),
        "country": _clean(row.get("Country")),
        "authors": _split_list(row.get("Author")),
        "urls": _split_list(row.get("URLS")),
        "article_types": _split_list(row.get("ArticleType")),
        "retraction_date": _clean(row.get("RetractionDate")),
        "retraction_doi": _maybe_doi(row.get("RetractionDOI")),
        "retraction_pubmed_id": _maybe_pubmed_id(row.get("RetractionPubMedID")),
        "original_paper_date": _clean(row.get("OriginalPaperDate")),
        "original_paper_doi": _maybe_doi(row.get("OriginalPaperDOI")),
        "original_paper_pubmed_id": _maybe_pubmed_id(row.get("OriginalPaperPubMedID")),
        "retraction_nature": _clean(row.get("RetractionNature")),
        "reasons": _split_reasons(row.get("Reason")),
        "paywalled": _paywalled(row.get("Paywalled")),
        "notes": _clean(row.get("Notes")),
    }
    return validate_model(
        RetractionWatchRecord, payload, request=request, response=response
    )


def _empty_csv_error(
    source: str,
    model_name: str,
    *,
    request: httpx.Request | None,
    response: httpx.Response | None,
) -> ValidationError:
    """Build the error for a payload without a header row."""
    return ValidationError(
        f"{source} payload has no header row; the export is empty or "
        "the file is no longer published",
        raw="",
        error=ValueError("empty CSV payload"),
        model_name=model_name,
        request=request,
        response=response,
    )


class RetractionWatchCsvReader:
    """Incremental reader: feed CSV text, take the records that complete.

    :meth:`feed` accepts arbitrary text pieces; the reader buffers any
    text left after the last usable line boundary, so pieces may split
    anywhere, including inside a quoted field that spans lines.
    :meth:`close` flushes the buffer and raises when no header row
    arrived. Rows whose every cell is empty are skipped.
    """

    def __init__(
        self,
        *,
        source: str = "Retraction Watch CSV",
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> None:
        self._source = source
        self._request = request
        self._response = response
        self._buffer = ""
        self._header: list[str] | None = None
        self._feeder = _RowFeeder()
        self._rows = csv.reader(self._feeder)

    def feed(self, text: str) -> list[RetractionWatchRecord]:
        """Consume ``text`` and return every record it completed.

        The buffer is cut at line boundaries that sit outside quoted
        fields, so pieces may split anywhere, including inside a quoted
        field that spans lines.
        """
        self._buffer += text
        pieces = []
        buf = self._buffer
        seg = 0
        while True:
            # Find the first newline that closes a record: quotes stay
            # balanced up to it.
            scan = seg
            parity = 0
            cut = -1
            nl = buf.find("\n", scan)
            while nl != -1:
                parity += buf.count('"', scan, nl)
                scan = nl + 1
                if parity % 2 == 0:
                    cut = nl
                    break
                nl = buf.find("\n", nl + 1)
            if cut == -1:
                break
            pieces.append(buf[seg : cut + 1])
            seg = cut + 1
        self._buffer = buf[seg:]
        for piece in pieces:
            self._feeder.append(piece)
        return self._drain() if pieces else []

    def close(self) -> list[RetractionWatchRecord]:
        """Flush the buffered text and return the last records.

        Raises:
            ValidationError: the payload carried no header row.
        """
        records = []
        if self._buffer:
            self._feeder.append(self._buffer)
            self._buffer = ""
            records.extend(self._drain())
        if self._header is None:
            raise _empty_csv_error(
                self._source,
                RetractionWatchRecord.__name__,
                request=self._request,
                response=self._response,
            )
        return records

    def _drain(self) -> list[RetractionWatchRecord]:
        """Return the records the CSV reader completes from fed text."""
        records = []
        try:
            for cells in self._rows:
                record = self._record(cells)
                if record is not None:
                    records.append(record)
        except StopIteration:
            pass
        return records

    def _record(self, cells: list[str]) -> RetractionWatchRecord | None:
        """Validate one CSV row; ``None`` for the header and blank rows."""
        if self._header is None:
            missing = sorted(REQUIRED_COLUMNS - set(cells))
            if missing:
                raise ValidationError(
                    f"{self._source} is missing required columns {missing}; "
                    "the export layout changed upstream",
                    raw=cells,
                    error=ValueError(f"missing columns {missing}"),
                    model_name=RetractionWatchRecord.__name__,
                    request=self._request,
                    response=self._response,
                )
            self._header = cells
            return None
        if not any(cell.strip() for cell in cells):
            return None
        width = len(self._header)
        padded = cells + [""] * (width - len(cells)) if len(cells) < width else cells
        row = dict(zip(self._header, padded[:width], strict=True))
        return _record_from_row(row, request=self._request, response=self._response)


class _RowFeeder:
    """Iterator over the text pieces the reader has accepted so far."""

    def __init__(self) -> None:
        self._pieces: list[str] = []
        self._position = 0

    def append(self, piece: str) -> None:
        """Queue one piece for the CSV reader to pull."""
        self._pieces.append(piece)

    def __iter__(self) -> Iterator[str]:
        return self

    def __next__(self) -> str:
        if self._position >= len(self._pieces):
            raise StopIteration
        piece = self._pieces[self._position]
        self._position += 1
        return piece


def iter_retraction_watch_rows(
    data: Iterable[str] | bytes | str,
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> Iterator[RetractionWatchRecord]:
    """Yield one validated record per row of the Retraction Watch CSV.

    ``data`` may be the CSV text, its bytes (decoded as UTF-8 with a
    byte-order mark tolerated and undecodable bytes replaced), or any
    iterable of text pieces, which is how the resource feeds a streaming
    download.
    """
    if isinstance(data, bytes):
        data = data.decode("utf-8-sig", errors="replace")
    if isinstance(data, str):
        data = (data.removeprefix("﻿"),)
    reader = RetractionWatchCsvReader(request=request, response=response)
    for piece in data:
        yield from reader.feed(piece)
    yield from reader.close()


def parse_retraction_watch(path: Path | str) -> Iterator[RetractionWatchRecord]:
    """Yield one validated record per row of a downloaded CSV file.

    The file is read in blocks and decoded incrementally, so records
    arrive while the rest of the file is still on disk. Pass the same
    ``path`` to :meth:`RetractionWatchResource.download` to land a fresh
    copy first.
    """
    return _iter_file(Path(path))


def group_retractions_by_doi(
    records: Iterable[RetractionWatchRecord],
) -> dict[str | None, list[RetractionWatchRecord]]:
    """Group records by the original paper's DOI.

    Every record lands under its ``original_paper_doi``, so one pass over
    the file answers "which notices exist for this DOI?". A paper with
    several notices maps to them in input order, which is the CSV's own
    order. The few rows that carry no original DOI land under ``None``,
    so nothing drops.

    Args:
        records: Records from :func:`iter_retraction_watch_rows`,
            :func:`parse_retraction_watch`, or ``client.retraction_watch``.

    Returns:
        One list of records per original DOI, plus a ``None`` key for the
        rows without one.
    """
    grouped: dict[str | None, list[RetractionWatchRecord]] = {}
    for record in records:
        grouped.setdefault(record.original_paper_doi, []).append(record)
    return grouped


def _iter_file(path: Path) -> Iterator[RetractionWatchRecord]:
    """Stream ``path`` block by block through :class:`RetractionWatchCsvReader`."""
    decoder = codecs.getincrementaldecoder("utf-8-sig")("replace")
    reader = RetractionWatchCsvReader(source=str(path))
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            yield from reader.feed(decoder.decode(block))
        tail = decoder.decode(b"", final=True)
        if tail:
            yield from reader.feed(tail)
    yield from reader.close()
