"""Reader for the public DOAJ journal CSV export (``https://doaj.org/csv``)."""

import csv
from collections.abc import Iterator
from pathlib import Path


def iter_journal_csv(path: Path | str) -> Iterator[dict[str, str]]:
    """Yield one dict per journal row of a downloaded DOAJ journal CSV.

    The keys are the column headers of the export as DOAJ writes them, for
    example ``"Journal title"``, ``"Journal ISSN (print version)"``, and
    ``"Journal EISSN (online version)"``. Every value is a string; an empty
    cell is ``""``, so no key or cell is ever ``None``. The file is read row
    by row, so memory use stays flat. A row shorter than the header gets
    empty strings for its missing cells, and cells past the header are
    dropped. An empty file yields nothing.
    """
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header is None:
            return
        width = len(header)
        for cells in reader:
            padded = (
                cells + [""] * (width - len(cells)) if len(cells) < width else cells
            )
            yield dict(zip(header, padded[:width], strict=True))


__all__ = ["iter_journal_csv"]
