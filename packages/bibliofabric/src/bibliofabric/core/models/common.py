"""Shared pydantic models and tolerant types for CORE records.

CORE has served two field spellings: the current production responses use
camelCase while the published OpenAPI document declares snake_case, and a
few fields changed shape between the legacy and the current API (authors as
strings versus ``{"name": ...}`` objects, links as URLs versus objects).
The helpers here wire up both spellings of a wire name and both element
shapes of a field.
"""

import re
from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any

from pydantic import AliasChoices, BaseModel, BeforeValidator, ConfigDict, Field

from bibliofabric import SafeList


def _blank_as_none(value: Any) -> Any:
    """Map the empty date strings CORE answers with to ``None``."""
    return None if value == "" or value is None else value


#: A ``datetime`` that treats the empty string as absent.
CoreDatetime = Annotated[datetime | None, BeforeValidator(_blank_as_none)]


def _wire(camel: str) -> AliasChoices:
    """Accept the camelCase wire name and the spec's snake_case spelling."""
    snake = re.sub(r"(?<!^)(?=[A-Z])", "_", camel).lower()
    return AliasChoices(camel, snake)


def _field(camel: str, default: Any = None) -> Any:
    return Field(default=default, validation_alias=_wire(camel))


def _list_field(camel: str) -> Any:
    """A list field read under both spellings of its wire name."""
    return Field(default_factory=list, validation_alias=_wire(camel))


def _as_object(object_key: str) -> Callable[[Any], Any]:
    """Wrap a scalar into a one-key object; pass everything else through."""

    def _wrap(value: Any) -> Any:
        if isinstance(value, str | int | float):
            return {object_key: value}
        return value

    return _wrap


def _each(wrap: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Apply one element coercion to every entry of a list."""

    def _apply(value: Any) -> Any:
        if not isinstance(value, list):
            return value
        return [wrap(item) for item in value]

    return _apply


class _CoreModel(BaseModel):
    """Base for CORE record models: unknown keys survive, both spellings read."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Author(_CoreModel):
    """One author; CORE serves ``{"name": ...}`` objects and plain strings."""

    name: str | None = Field(default=None)


#: ``authors``: object elements, with legacy plain strings wrapped.
AuthorList = Annotated[SafeList[Author], BeforeValidator(_each(_as_object("name")))]


class Link(_CoreModel):
    """One record link; served as ``{"type": ..., "url": ...}`` or a URL."""

    type: str | None = Field(default=None)
    url: str | None = Field(default=None)


#: ``links``: object elements, with legacy bare URLs wrapped.
LinkList = Annotated[SafeList[Link], BeforeValidator(_each(_as_object("url")))]


class Identifier(_CoreModel):
    """One alternate identifier of a record."""

    identifier: str | None = Field(default=None)
    type: str | None = Field(default=None)


#: ``identifiers``: object elements, with legacy plain strings wrapped.
IdentifierList = Annotated[
    SafeList[Identifier], BeforeValidator(_each(_as_object("identifier")))
]


class Language(_CoreModel):
    """A language as ``{"code": ..., "name": ...}`` or a bare code."""

    code: str | None = Field(default=None)
    name: str | None = Field(default=None)


#: ``language``: one object, with a legacy bare code wrapped.
LanguageField = Annotated[Language | str, BeforeValidator(_as_object("code"))]


class JournalSummary(_CoreModel):
    """The journal summary embedded in a work or output."""

    title: str | None = Field(default=None)
    identifiers: list[str] | None = Field(default=None)


#: ``journals``: object elements, with legacy bare titles wrapped.
JournalSummaryList = Annotated[
    SafeList[JournalSummary], BeforeValidator(_each(_as_object("title")))
]


class Reference(_CoreModel):
    """One entry of a record's reference list."""

    authors: list[str] | None = Field(default=None)
    cites: str | None = Field(default=None)
    date: str | None = Field(default=None)
    doi: str | None = Field(default=None)
    id: int | None = Field(default=None)
    raw: str | None = Field(default=None)
    title: str | None = Field(default=None)


#: ``references``: object elements, with legacy plain strings kept as raw.
def _reference(value: Any) -> Any:
    if isinstance(value, str):
        return {"raw": value}
    return value


ReferenceList = Annotated[SafeList[Reference], BeforeValidator(_each(_reference))]


__all__ = [
    "Author",
    "AuthorList",
    "CoreDatetime",
    "Identifier",
    "IdentifierList",
    "JournalSummary",
    "JournalSummaryList",
    "Language",
    "LanguageField",
    "Link",
    "LinkList",
    "Reference",
    "ReferenceList",
    "_CoreModel",
    "_field",
    "_list_field",
]
