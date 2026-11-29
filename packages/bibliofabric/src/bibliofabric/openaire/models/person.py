"""Pydantic models for representing OpenAIRE Person entities.

Reference: https://api.openaire.eu/graph/v3/persons
"""

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

from .._helpers import extract_orcid
from .base import BaseEntity, CodeLabel, TypedPid


class PersonTopic(BaseModel):
    """A research topic/subject of a person (``schema`` is the wire key)."""

    value: str | None = None
    scheme: str | None = Field(default=None, alias="schema")
    from_year: str | None = Field(default=None, alias="fromYear")
    to_year: str | None = Field(default=None, alias="toYear")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Measure(BaseModel):
    """A person indicator measure: ``{"id", "unit": [{code, label}]}``."""

    id: str | None = None
    unit: SafeList[CodeLabel] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow")


class Concept(BaseModel):
    """A concept entry inside a person's affiliation context category."""

    id: str | None = None
    label: SafeStr = ""

    model_config = ConfigDict(extra="allow")


class Category(BaseModel):
    """A category entry inside a person's affiliation context."""

    id: str | None = None
    label: SafeStr = ""
    concept: SafeList[Concept] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow")


class Context(BaseModel):
    """Affiliation context of a person."""

    id: str | None = None
    label: SafeStr = ""
    type: str | None = None
    category: SafeList[Category | str] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow")


class Person(BaseEntity):
    """Model representing an OpenAIRE Person entity.

    Captures names, identifiers (``pid`` items are ``{value, type_code,
    type_label}``, e.g. ORCID), biography, topics, measures, context, and
    co-authors. Inherits the ``id`` field from ``BaseEntity``.

    Reference: https://graph.openaire.eu/docs/api/entities/person
    """

    original_ids: SafeList[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("originalId", "originalIds"),
    )
    pid: SafeList[TypedPid] = Field(default_factory=list)
    given_name: SafeStr = Field(default="", alias="givenName")
    family_name: SafeStr = Field(default="", alias="familyName")
    alternative_names: SafeList[str] = Field(
        default_factory=list, alias="alternativeNames"
    )
    biography: SafeStr = ""
    subject: SafeList[PersonTopic] = Field(default_factory=list)
    indicator: SafeList[Measure] = Field(default_factory=list)
    context: SafeList[Context] = Field(default_factory=list)
    consent: bool | None = None
    co_authors: SafeList[str] = Field(default_factory=list, alias="coAuthors")

    @property
    def orcid(self) -> str | None:
        return extract_orcid(self.original_ids, self.id, self.pid)

    @property
    def full_name(self) -> str:
        parts = [n for n in (self.given_name, self.family_name) if n]
        return " ".join(parts)

    def __str__(self) -> str:
        name = self.full_name
        if name and self.orcid:
            return f"{name} (ORCID:{self.orcid})"
        if name:
            return name
        return f"Person(id={self.id!r})"
