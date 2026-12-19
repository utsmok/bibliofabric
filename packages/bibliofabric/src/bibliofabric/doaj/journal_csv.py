"""Reader for the public DOAJ journal CSV export (``https://doaj.org/csv``)."""

import csv
from collections.abc import Iterator
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, field_validator


class JournalCsvRow(BaseModel):
    """Typed row of the public DOAJ journal CSV export.

    Unknown or unmodeled columns stay attached via ``extra="allow"`` so callers
    can still inspect every column from ``model_extra``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    title: str | None = Field(default=None, alias="Journal title")
    url: str | None = Field(default=None, alias="Journal URL")
    doaj_url: str | None = Field(default=None, alias="URL in DOAJ")
    alternative_title: str | None = Field(default=None, alias="Alternative title")
    issn: str | None = Field(default=None, alias="Journal ISSN (print version)")
    eissn: str | None = Field(default=None, alias="Journal EISSN (online version)")
    keywords: str | None = Field(default=None, alias="Keywords")
    languages: str | None = Field(
        default=None, alias="Languages in which the journal accepts manuscripts"
    )
    publisher: str | None = Field(default=None, alias="Publisher")
    country_of_publisher: str | None = Field(default=None, alias="Country of publisher")
    license: str | None = Field(default=None, alias="Journal license")
    apc: bool | None = Field(default=None, alias="APC")
    apc_amount: str | None = Field(default=None, alias="APC amount")
    has_other_fees: bool | None = Field(default=None, alias="Has other fees")
    complies_with_doaj_oa: bool | None = Field(
        default=None,
        alias="Does the journal comply to DOAJ's definition of open access?",
    )
    subscribe_to_open: bool | None = Field(default=None, alias="Subscribe to Open")
    mirror_journal: bool | None = Field(default=None, alias="Mirror Journal")
    open_journals_collective: bool | None = Field(
        default=None, alias="Open Journals Collective"
    )
    subjects: str | None = Field(default=None, alias="Subjects")
    added_on_date: str | None = Field(default=None, alias="Added on Date")
    last_updated_date: str | None = Field(default=None, alias="Last updated Date")
    last_full_review_date: str | None = Field(
        default=None, alias="Last Full Review Date"
    )
    number_of_article_records: int | None = Field(
        default=None, alias="Number of Article Records"
    )
    most_recent_article_added: str | None = Field(
        default=None, alias="Most Recent Article Added"
    )

    @field_validator(
        "title",
        "url",
        "doaj_url",
        "alternative_title",
        "issn",
        "eissn",
        "keywords",
        "languages",
        "publisher",
        "country_of_publisher",
        "license",
        "apc_amount",
        "subjects",
        "added_on_date",
        "last_updated_date",
        "last_full_review_date",
        "most_recent_article_added",
        mode="before",
    )
    @classmethod
    def _empty_to_none(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value

    @field_validator(
        "apc",
        "has_other_fees",
        "complies_with_doaj_oa",
        "subscribe_to_open",
        "mirror_journal",
        "open_journals_collective",
        mode="before",
    )
    @classmethod
    def _parse_yes_no(cls, value: object) -> object:
        if isinstance(value, bool) or value is None:
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if not lowered:
                return None
            if lowered == "yes":
                return True
            if lowered == "no":
                return False
        return value

    @field_validator("number_of_article_records", mode="before")
    @classmethod
    def _empty_int_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value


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


def iter_journal_csv_rows(path: Path | str) -> Iterator[JournalCsvRow]:
    """Yield one typed :class:`JournalCsvRow` per row of a DOAJ journal CSV."""
    for row in iter_journal_csv(path):
        yield JournalCsvRow.model_validate(row)


__all__ = ["JournalCsvRow", "iter_journal_csv", "iter_journal_csv_rows"]
