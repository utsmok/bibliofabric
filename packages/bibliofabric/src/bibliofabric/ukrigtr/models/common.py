"""Pydantic models shared by every Gateway to Research record."""

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList


class GtrLink(BaseModel):
    """One link to a related resource.

    ``start`` and ``end`` are epoch milliseconds when the relationship has a
    date range (a fund link, for example); they are ``None`` otherwise.
    """

    model_config = ConfigDict(extra="allow")

    href: str | None = None
    rel: str | None = None
    start: int | None = None
    end: int | None = None
    other_attributes: dict[str, Any] | None = Field(None, alias="otherAttributes")


class GtrLinks(BaseModel):
    """The link list of a record (``links.link`` in the JSON)."""

    model_config = ConfigDict(extra="allow")

    link: SafeList[GtrLink] = Field(default_factory=list)


class Money(BaseModel):
    """A fund value (``valuePounds``)."""

    model_config = ConfigDict(extra="allow")

    currency_code: str | None = Field(None, alias="currencyCode")
    amount: int | None = None


class Identifier(BaseModel):
    """One project grant reference (``identifiers.identifier``)."""

    model_config = ConfigDict(extra="allow")

    value: str | None = None
    type: str | None = None


class IdentifierList(BaseModel):
    """The grant reference list of a project (``identifiers``)."""

    model_config = ConfigDict(extra="allow")

    identifier: SafeList[Identifier] = Field(default_factory=list)


class TopicCategory(BaseModel):
    """One classified concept of a project (subject, topic, activity, programme)."""

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    text: str | None = None
    percentage: int | None = None


class GtrRecord(BaseModel):
    """Fields every GTR record carries.

    ``created`` and ``updated`` are epoch milliseconds; the ``created_at``
    and ``updated_at`` properties convert them to aware UTC datetimes.
    ``outcomeid`` is the upstream reporting id of an outcome record and is
    ``None`` on the other record types.
    """

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    href: str | None = None
    outcome_id: str | None = Field(None, alias="outcomeid")
    links: GtrLinks | None = None
    ext: Any = None
    created: int | None = None
    updated: int | None = None

    @property
    def created_at(self) -> datetime | None:
        """The ``created`` epoch milliseconds as an aware UTC datetime."""
        return _epoch_ms(self.created)

    @property
    def updated_at(self) -> datetime | None:
        """The ``updated`` epoch milliseconds as an aware UTC datetime."""
        return _epoch_ms(self.updated)


def _epoch_ms(value: int | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromtimestamp(value / 1000, tz=UTC)
