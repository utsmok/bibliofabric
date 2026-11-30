"""Pydantic models for GND authority records and search suggestions.

GND answers are JSON-LD. Nested nodes usually carry ``id`` and ``label``
keys, and every field a record omits simply does not appear, so the models
keep ``extra="allow"`` and default every field to ``None`` or an empty
list. Search ``member`` entries carry a subset of the fields a direct
``/{id}.json`` lookup returns; one record model covers both shapes.
"""

from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from bibliofabric import SafeList


class IdLabel(BaseModel):
    """A linked node with an URI and a display label."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = None
    label: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _accept_plain_string(cls, value: Any) -> Any:
        # Some records serve plain strings where others serve id/label nodes.
        if isinstance(value, str):
            return {"label": value}
        return value


class SameAsEntry(BaseModel):
    """One cross-reference into another identifier collection."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = None
    collection: "SameAsCollection | None" = None

    @model_validator(mode="before")
    @classmethod
    def _accept_plain_uri(cls, value: Any) -> Any:
        if isinstance(value, str):
            return {"id": value}
        return value


class SameAsCollection(BaseModel):
    """The identifier collection a ``sameAs`` entry points into."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = None
    abbr: str | None = None
    name: str | None = None
    publisher: str | None = None
    icon: str | None = None


class Depiction(BaseModel):
    """An image of the entity and its page on Wikimedia Commons."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = None
    url: str | None = None
    thumbnail: str | None = None


class Geometry(BaseModel):
    """A geographic coordinate in WKT form."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type: str | None = None
    as_wkt: SafeList[str] = Field(default=[], alias="asWKT")


class DescribedBy(BaseModel):
    """The cataloguing metadata of a record (maintainer, creator, dates)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = None


class GndResource(BaseModel):
    """A GND authority record.

    ``id`` is the ``d-nb.info`` URI of the record and ``gnd_identifier``
    the bare GND number. Search results carry fewer fields than direct
    lookups; every field not served stays absent, and fields the model
    does not declare stay reachable through the ``extra="allow"`` dict
    surface (``record.model_extra``).
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = None
    type: SafeList[str] = []
    gnd_identifier: str | None = Field(default=None, alias="gndIdentifier")
    preferred_name: str | None = Field(default=None, alias="preferredName")
    variant_name: SafeList[str] = Field(default=[], alias="variantName")
    biographical_or_historical_information: SafeList[str] = Field(
        default=[], alias="biographicalOrHistoricalInformation"
    )
    definition: SafeList[str] = []
    same_as: SafeList[SameAsEntry] = Field(default=[], alias="sameAs")
    profession_or_occupation: SafeList[IdLabel] = Field(
        default=[], alias="professionOrOccupation"
    )
    place_of_birth: SafeList[IdLabel] = Field(default=[], alias="placeOfBirth")
    place_of_death: SafeList[IdLabel] = Field(default=[], alias="placeOfDeath")
    place_of_activity: SafeList[IdLabel] = Field(default=[], alias="placeOfActivity")
    gender: SafeList[IdLabel] = []
    academic_degree: SafeList[IdLabel] = Field(default=[], alias="academicDegree")
    affiliation: SafeList[IdLabel] = []
    date_of_birth: SafeList[str] = Field(default=[], alias="dateOfBirth")
    date_of_death: SafeList[str] = Field(default=[], alias="dateOfDeath")
    associated_date: SafeList[str] = Field(default=[], alias="associatedDate")
    gnd_subject_category: SafeList[IdLabel] = Field(
        default=[], alias="gndSubjectCategory"
    )
    geographic_area_code: SafeList[IdLabel] = Field(
        default=[], alias="geographicAreaCode"
    )
    homepage: SafeList[IdLabel] = []
    wikipedia: SafeList[IdLabel] = []
    depiction: SafeList[Depiction] = []
    described_by: DescribedBy | None = Field(default=None, alias="describedBy")
    has_geometry: SafeList[Geometry] = Field(default=[], alias="hasGeometry")
    exact_match: SafeList[IdLabel] = Field(default=[], alias="exactMatch")
    deprecated_uri: SafeList[str] = Field(default=[], alias="deprecatedUri")
    old_authority_number: SafeList[str] = Field(default=[], alias="oldAuthorityNumber")
    using_instructions: SafeList[str] = Field(default=[], alias="usingInstructions")


class GndSuggestion(BaseModel):
    """One autocomplete suggestion from ``format=json:suggest`` answers."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    label: str | None = None
    id: str | None = None
    category: str | None = None
    image: str | None = None


SameAsEntry.model_rebuild()

__all__ = [
    "Depiction",
    "DescribedBy",
    "GndResource",
    "GndSuggestion",
    "Geometry",
    "IdLabel",
    "SameAsCollection",
    "SameAsEntry",
]
