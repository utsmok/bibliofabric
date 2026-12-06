"""Pydantic models for the bioRxiv and medRxiv API answers.

Every field is optional and ``extra="allow"`` keeps fields the API adds.
The API sends numbers as strings in places (``version``, ``total``), and
``"NA"`` or the empty string where a value is missing; the models keep the
raw values and the properties read them. Dates validate into
:class:`datetime.date` and the statistics counts into ``int``, with the
missing markers normalized to ``None`` before validation.
"""

import datetime
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from bibliofabric import SafeList, SafeStr

#: Strings the API sends for a missing value, compared lowercase and
#: whitespace-trimmed.
_MISSING_MARKERS = frozenset({"", "na", "n/a"})


def _split_authors(value: str | None) -> list[str]:
    return [name.strip() for name in (value or "").split(";") if name.strip()]


def _missing(value: str | None) -> str | None:
    if value is None:
        return None
    return None if value.strip().lower() in _MISSING_MARKERS else value


def _stat_value(value: Any) -> Any:
    """Map a missing-value marker to ``None`` before field validation."""
    if isinstance(value, str) and value.strip().lower() in _MISSING_MARKERS:
        return None
    return value


#: A ``YYYY-M-D`` stamp: some upstream dates carry an unpadded month or day.
_UNPADDED_DATE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")


def _date_value(value: Any) -> Any:
    """Parse an ISO ``YYYY-MM-DD`` stamp into a :class:`datetime.date`.

    The month and day may arrive without zero padding (``2026-8-17``) and
    are padded before parsing. A missing-value marker becomes ``None``; any
    other text fails validation, so a format change surfaces instead of
    hiding in a string field. The API sends the dates without a time part.
    """
    if value is None:
        return None
    text = str(value).strip()
    if text.lower() in _MISSING_MARKERS:
        return None
    match = _UNPADDED_DATE.fullmatch(text)
    if match:
        year, month, day = match.groups()
        text = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
    return datetime.date.fromisoformat(text)


class FunderDeclaration(BaseModel):
    """One funding declaration of a preprint (``funder`` route only)."""

    name: SafeStr | None = None
    id: SafeStr | None = None
    id_type: SafeStr | None = Field(default=None, alias="id-type")
    award: SafeStr | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Preprint(BaseModel):
    """One version of a bioRxiv or medRxiv preprint.

    ``authors`` is one string with ``;`` between the names, as the API sends
    it; :attr:`author_list` splits it. ``published`` is the DOI of the
    journal article, or ``"NA"``; :attr:`published_doi` reads it.
    """

    doi: SafeStr | None = None
    title: SafeStr | None = None
    authors: SafeStr | None = None
    author_corresponding: SafeStr | None = None
    author_corresponding_institution: SafeStr | None = None
    date: datetime.date | None = None
    version: SafeStr | None = None
    type: SafeStr | None = None
    license: SafeStr | None = None
    category: SafeStr | None = None
    jatsxml: SafeStr | None = None
    abstract: SafeStr | None = None
    published: SafeStr | None = None
    server: SafeStr | None = None
    funder: SafeList[FunderDeclaration] = []

    model_config = ConfigDict(extra="allow")

    @field_validator("date", mode="before")
    @classmethod
    def _parse_date(cls, value: Any) -> Any:
        return _date_value(value)

    @property
    def author_list(self) -> list[str]:
        """The author names in order."""
        return _split_authors(self.authors)

    @property
    def published_doi(self) -> str | None:
        """The DOI of the journal article, or ``None``."""
        return _missing(self.published)

    @property
    def version_number(self) -> int | None:
        """The version as an integer."""
        return int(self.version) if self.version and self.version.isdigit() else None


class PublishedArticle(BaseModel):
    """A preprint and the journal article it became.

    The ``pubs`` route names the preprint DOI ``preprint_doi``; the ``pub``
    and ``publisher`` routes name it ``biorxiv_doi``. :attr:`preprint` reads
    whichever is set.
    """

    preprint_doi: SafeStr | None = None
    biorxiv_doi: SafeStr | None = None
    published_doi: SafeStr | None = None
    published_journal: SafeStr | None = None
    preprint_platform: SafeStr | None = None
    preprint_title: SafeStr | None = None
    preprint_authors: SafeStr | None = None
    preprint_category: SafeStr | None = None
    preprint_date: datetime.date | None = None
    published_date: datetime.date | None = None
    preprint_abstract: SafeStr | None = None
    preprint_author_corresponding: SafeStr | None = None
    preprint_author_corresponding_institution: SafeStr | None = None

    model_config = ConfigDict(extra="allow")

    @field_validator("preprint_date", "published_date", mode="before")
    @classmethod
    def _parse_dates(cls, value: Any) -> Any:
        return _date_value(value)

    @property
    def preprint(self) -> str | None:
        """The preprint DOI, from ``preprint_doi`` or ``biorxiv_doi``."""
        return self.preprint_doi or self.biorxiv_doi

    @property
    def author_list(self) -> list[str]:
        """The preprint author names in order."""
        return _split_authors(self.preprint_authors)


class ContentStatistic(BaseModel):
    """New and revised papers per month or year (``sum`` route).

    The API sends the counts as strings or numbers and ``""`` for a missing
    value; the missing markers become ``None`` before validation and the
    string counts coerce to ``int``.
    """

    month: SafeStr | None = None
    year: int | None = None
    new_papers: int | None = None
    new_papers_cumulative: int | None = None
    revised_papers: int | None = None
    revised_papers_cumulative: int | None = None

    model_config = ConfigDict(extra="allow")

    @field_validator(
        "year",
        "new_papers",
        "new_papers_cumulative",
        "revised_papers",
        "revised_papers_cumulative",
        mode="before",
    )
    @classmethod
    def _blank_to_none(cls, value: Any) -> Any:
        return _stat_value(value)


class UsageStatistic(BaseModel):
    """Views and downloads per month or year (``usage`` route).

    The API sends the counts as strings or numbers and ``""`` for a missing
    value; the missing markers become ``None`` before validation and the
    string counts coerce to ``int``.
    """

    month: SafeStr | None = None
    year: int | None = None
    abstract_views: int | None = None
    full_text_views: int | None = None
    pdf_downloads: int | None = None
    abstract_cumulative: int | None = None
    full_text_cumulative: int | None = None
    pdf_cumulative: int | None = None

    model_config = ConfigDict(extra="allow")

    @field_validator(
        "year",
        "abstract_views",
        "full_text_views",
        "pdf_downloads",
        "abstract_cumulative",
        "full_text_cumulative",
        "pdf_cumulative",
        mode="before",
    )
    @classmethod
    def _blank_to_none(cls, value: Any) -> Any:
        return _stat_value(value)


__all__ = [
    "ContentStatistic",
    "FunderDeclaration",
    "Preprint",
    "PublishedArticle",
    "UsageStatistic",
]
