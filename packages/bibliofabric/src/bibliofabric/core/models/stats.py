"""Pydantic models for the CORE stats routes.

The count fields of the journal and data provider stats come back as
strings in the published document, while the work and output stats carry
dates, so both spellings and both count types are tolerated.
"""

from typing import Any

from .common import CoreDatetime, _CoreModel, _field

#: A count CORE may answer as a string or as an integer.
Count = str | int | None


class WorkStats(_CoreModel):
    """Harvest dates of a work."""

    id: int | None = _field("id")
    deposited_date: CoreDatetime = _field("depositedDate")
    published_date: CoreDatetime = _field("publishedDate")
    updated_date: CoreDatetime = _field("updatedDate")
    accepted_date: CoreDatetime = _field("acceptedDate")


class OutputStats(_CoreModel):
    """Harvest dates of an output."""

    id: int | None = _field("id")
    deposited_date: CoreDatetime = _field("depositedDate")
    published_date: CoreDatetime = _field("publishedDate")
    updated_date: CoreDatetime = _field("updatedDate")
    accepted_date: CoreDatetime = _field("acceptedDate")
    created_date: CoreDatetime = _field("createdDate")


class JournalStats(_CoreModel):
    """Record counts of a journal."""

    identifier: int | None = _field("identifier")
    count_metadata: Count = _field("countMetadata")
    count_fulltext: Count = _field("countFulltext")
    doi_count: Count = _field("doiCount")


class DataProviderStats(_CoreModel):
    """Harvest counts and history of a data provider."""

    id: int | None = _field("id")
    count_metadata: Count = _field("countMetadata")
    count_fulltext: Count = _field("countFulltext")
    history: dict[str, Any] | list[Any] | None = _field("history")
    source_stats: dict[str, Any] | list[Any] | None = _field("sourceStats")
    last_seen: CoreDatetime = _field("lastSeen")
    set_name: str | None = _field("set")


__all__ = [
    "DataProviderStats",
    "JournalStats",
    "OutputStats",
    "WorkStats",
]
