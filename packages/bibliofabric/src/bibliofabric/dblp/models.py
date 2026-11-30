"""Pydantic models for DBLP search hits and one parsed record page.

DBLP nests every record under a hit's ``info`` object and encodes XML-style
attributes as keys with a leading ``@``; the fields with ``@``-aliases map
those. The API serves scalars as strings (``@total``, ``year``) and may
serve a scalar where a list is usual, which the ``SafeList``/``SafeStr``
coercions absorb.
"""

from typing import Any

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from bibliofabric import SafeInt, SafeList, SafeStr


def _wrap_scalar(value: Any) -> Any:
    """Wrap a single record object into a list, as the API serves one sometimes."""
    if isinstance(value, dict):
        return [value]
    return value


class AuthorRef(BaseModel):
    """One author of a publication.

    Search hits carry ``pid`` (the DBLP person id); record pages add
    ``orcid``.
    """

    name: SafeStr = Field(default="", validation_alias=AliasChoices("text", "author"))
    pid: str | None = Field(default=None, validation_alias=AliasChoices("@pid"))
    orcid: str | None = Field(default=None, validation_alias="@orcid")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Publication(BaseModel):
    """One publication search hit (the ``info`` object of ``result.hits.hit``).

    ``venue`` is a list of venue strings on most records and a scalar on
    some; ``authors`` nests the list under an ``author`` key and serves a
    single object when there is one author. ``type`` is one of ``"Article"``,
    ``"Conference Paper"``, ``"Journal"``, ``"Conference or Workshop"``, or
    ``"Informal and Other Publications"``; ``access`` is ``"open"``,
    ``"closed"``, or ``"unknown"``.
    """

    key: str | None = None
    title: SafeStr | None = None
    authors: SafeList[AuthorRef] = Field(default_factory=list)
    venue: SafeList[SafeStr] = Field(default_factory=list)
    volume: SafeStr | None = None
    number: SafeStr | None = None
    year: SafeInt | None = None
    type: SafeStr | None = None
    access: SafeStr | None = None
    doi: str | None = None
    ee: SafeList[SafeStr] = Field(default_factory=list)
    url: str | None = None
    pages: SafeStr | None = None
    publisher: SafeStr | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _unwrap_author_group(cls, data: object) -> object:
        """Flatten ``{"author": [...]}`` and a single author object to a list."""
        if isinstance(data, dict) and isinstance(data.get("authors"), dict):
            data = {**data, "authors": _wrap_scalar(data["authors"].get("author"))}
        return data


class PersonNote(BaseModel):
    """One note of a person hit, for example an affiliation or an award."""

    type: str | None = Field(default=None, validation_alias="@type")
    label: str | None = Field(default=None, validation_alias="@label")
    text: SafeStr = ""

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Author(BaseModel):
    """One person search hit (the ``info`` object of ``result.hits.hit``)."""

    name: SafeStr = Field(default="", validation_alias=AliasChoices("text", "author"))
    url: str | None = None
    notes: SafeList[PersonNote] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _unwrap_note_group(cls, data: object) -> object:
        """Flatten ``{"note": [...]}`` and a single note object to a list."""
        if isinstance(data, dict) and isinstance(data.get("notes"), dict):
            data = {**data, "notes": _wrap_scalar(data["notes"].get("note"))}
        return data

    @property
    def pid(self) -> str:
        """Return the DBLP person id from ``url``, for example ``w/GerhardWeikum``."""
        if not self.url:
            return ""
        segments = [segment for segment in self.url.split("/") if segment]
        return "/".join(segments[-2:])


class Venue(BaseModel):
    """One venue search hit (the ``info`` object of ``result.hits.hit``)."""

    name: SafeStr = Field(default="", validation_alias="venue")
    acronym: str | None = None
    type: str | None = None
    url: str | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Completion(BaseModel):
    """One prefix completion of the right-most query term.

    ``sc``, ``dc`` and ``oc`` are the hit counts of the completion itself,
    of its documents, and of its occurrences.
    """

    text: SafeStr = ""
    sc: int | None = Field(default=None, validation_alias="@sc")
    dc: int | None = Field(default=None, validation_alias="@dc")
    oc: int | None = Field(default=None, validation_alias="@oc")
    id: str | None = Field(default=None, validation_alias="@id")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class PublicationRecord(BaseModel):
    """One publication parsed from its per-record XML page (``/rec/{key}.xml``).

    ``pubtype`` is the XML element name, for example ``article``,
    ``inproceedings``, ``phdthesis``, or ``www``. The fields a record type
    does not carry stay ``None``.
    """

    key: str
    mdate: str | None = None
    pubtype: str = ""
    authors: SafeList[AuthorRef] = Field(default_factory=list)
    title: SafeStr | None = None
    year: SafeInt | None = None
    volume: SafeStr | None = None
    number: SafeStr | None = None
    pages: SafeStr | None = None
    journal: SafeStr | None = None
    booktitle: SafeStr | None = None
    publisher: SafeStr | None = None
    crossref: str | None = None
    url: SafeList[SafeStr] = Field(default_factory=list)
    ee: SafeList[SafeStr] = Field(default_factory=list)
    stream: str | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


__all__ = [
    "Author",
    "AuthorRef",
    "Completion",
    "PersonNote",
    "Publication",
    "PublicationRecord",
    "Venue",
]
