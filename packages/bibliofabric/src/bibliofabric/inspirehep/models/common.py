"""Pydantic models shared by the INSPIRE-HEP record types."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeStr

_Shared = ConfigDict(extra="allow", populate_by_name=True)


class Ref(BaseModel):
    """A ``{"$ref": "https://inspirehep.net/api/..."}`` link to another record."""

    model_config = _Shared

    ref: SafeStr | None = Field(None, alias="$ref")


class Id(BaseModel):
    """One identifier of a record, typed by ``schema`` (ORCID, INSPIRE BAI, ...)."""

    model_config = _Shared

    id_schema: SafeStr | None = Field(None, alias="schema")
    value: SafeStr | None = None


class Title(BaseModel):
    """One title of a record, with its source and optional subtitle."""

    model_config = _Shared

    title: SafeStr | None = None
    source: SafeStr | None = None
    subtitle: SafeStr | None = None


class Abstract(BaseModel):
    """One abstract of a record, with its source."""

    model_config = _Shared

    source: SafeStr | None = None
    value: SafeStr | None = None


class Doi(BaseModel):
    """One DOI of a record, with its source and material."""

    model_config = _Shared

    value: SafeStr | None = None
    source: SafeStr | None = None
    material: SafeStr | None = None


class ExternalSystemId(BaseModel):
    """One identifier INSPIRE imported from another system (SPIRES, ROR, ...)."""

    model_config = _Shared

    id_schema: SafeStr | None = Field(None, alias="schema")
    value: SafeStr | None = None


class Affiliation(BaseModel):
    """One affiliation of an author or institution reference."""

    model_config = _Shared

    value: SafeStr | None = None
    record: Ref | None = None


class Url(BaseModel):
    """One URL of a record, with an optional description."""

    model_config = _Shared

    value: SafeStr | None = None
    description: SafeStr | None = None


class InspireCategory(BaseModel):
    """One INSPIRE subject category (``Theory-HEP``, ``Phenomenology-HEP``, ...)."""

    model_config = _Shared

    term: SafeStr | None = None


class Keyword(BaseModel):
    """One keyword of a record, with its source."""

    model_config = _Shared

    id_schema: SafeStr | None = Field(None, alias="schema")
    value: SafeStr | None = None


class Collaboration(BaseModel):
    """One collaboration credited with a record."""

    model_config = _Shared

    value: SafeStr | None = None


class Contact(BaseModel):
    """One contact of a record; jobs publish contact emails on the site."""

    model_config = _Shared

    name: SafeStr | None = None
    email: SafeStr | None = None


class InspireHepRecord(BaseModel):
    """Envelope fields every INSPIRE record carries.

    ``id`` is the record id (``recid``) as a string; the integer form lives
    in ``metadata.control_number``. Search hits carry ``created``, ``updated``,
    ``id``, ``links``, and ``metadata``; single records add ``uuid`` and
    ``revision_id``.
    """

    model_config = _Shared

    id: SafeStr | None = None
    uuid: str | None = None
    revision_id: int | None = None
    created: datetime | None = None
    updated: datetime | None = None

    @property
    def control_number(self) -> int | None:
        """The integer record id (``recid``), or ``None`` without metadata."""
        metadata = getattr(self, "metadata", None)
        return metadata.control_number if metadata is not None else None


__all__ = [
    "Abstract",
    "Affiliation",
    "Collaboration",
    "Contact",
    "Doi",
    "ExternalSystemId",
    "Id",
    "InspireCategory",
    "InspireHepRecord",
    "Keyword",
    "Ref",
    "Title",
    "Url",
]
