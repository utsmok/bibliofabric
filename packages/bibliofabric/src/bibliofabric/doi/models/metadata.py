"""Typed models for the JSON representations of content negotiation.

CSL JSON and DataCite JSON are large open schemas; the models pin the
fields that identify the record and allow every other field through
(``extra="allow"``). The schema.org JSON-LD dialect has a variable shape,
so only its identity fields are pinned too.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CslItem(BaseModel):
    """One CSL JSON item (``application/vnd.citationstyles.csl+json``)."""

    id: str | None = None
    type: str | None = None
    doi: str | None = Field(default=None, alias="DOI")
    url: str | None = Field(default=None, alias="URL")
    title: str | None = None
    container_title: str | None = Field(default=None, alias="container-title")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class DataciteRecord(BaseModel):
    """One DataCite JSON record (``application/vnd.datacite.datacite+json``).

    ``publisher`` is a string or an object such as
    ``{"name": "Springer", "publisherIdentifier": "..."}``; the entries of
    the ``titles`` dicts carry names and other values of any JSON type,
    because the DataCite schema does not pin them.
    """

    id: str | None = None
    doi: str | None = None
    url: str | None = None
    publisher: str | dict[str, Any] | None = None
    publication_year: int | None = Field(default=None, alias="publicationYear")
    titles: list[dict[str, Any]] | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class SchemaOrgThing(BaseModel):
    """One schema.org JSON-LD document (``application/vnd.schemaorg.ld+json``).

    ``context`` and ``type`` also accept the JSON-LD collection forms: a
    ``@context`` object or list, and a ``@type`` list.
    """

    context: str | dict[str, Any] | list[Any] | None = Field(
        default=None, alias="@context"
    )
    type: str | list[str] | None = Field(default=None, alias="@type")
    id: str | None = Field(default=None, alias="@id")
    name: str | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)
