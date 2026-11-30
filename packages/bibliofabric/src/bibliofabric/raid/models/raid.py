"""Pydantic models for RAiD metadata records.

A record comes verbatim from the minting registration agency, so every
field is optional and the top-level model allows extra fields: the RAiD
metadata schema (https://metadata.raid.org) evolves additively, and the
Federation API may serve records from services on older schema versions.
Field shapes come from the live dataset.
"""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class IdRef(BaseModel):
    """A reference to a vocabulary term: ``id`` plus its ``schemaUri``."""

    model_config = _SharedConfig

    id: SafeStr | None = None
    schema_uri: SafeStr | None = Field(None, alias="schemaUri")


class DatedRef(IdRef):
    """A vocabulary reference with an optional validity window."""

    model_config = _SharedConfig

    start_date: SafeStr | None = Field(None, alias="startDate")
    end_date: SafeStr | None = Field(None, alias="endDate")


class LocalText(BaseModel):
    """Text in one language, as titles, descriptions, and place names carry it."""

    model_config = _SharedConfig

    text: SafeStr | None = None
    language: IdRef | None = None


class IdentifierOwner(IdRef):
    """The organisation that owns the RAiD, with its service point id."""

    model_config = _SharedConfig

    service_point: int | None = Field(None, alias="servicePoint")


class RaidIdentifier(BaseModel):
    """The RAiD identifier block.

    ``id`` is the RAiD handle URL (``https://raid.org/10.26259/488751``);
    ``owner.service_point`` is the minting service point's id in the
    ``/service-point/`` directory.
    """

    model_config = _SharedConfig

    id: SafeStr | None = None
    license: SafeStr | None = None
    owner: IdentifierOwner | None = None
    raid_agency_url: SafeStr | None = Field(None, alias="raidAgencyUrl")
    registration_agency: IdRef | None = Field(None, alias="registrationAgency")
    schema_uri: SafeStr | None = Field(None, alias="schemaUri")
    version: int | None = None


class Title(LocalText):
    """One title of a RAiD, with its type and an optional validity window."""

    model_config = _SharedConfig

    type: IdRef | None = None
    start_date: SafeStr | None = Field(None, alias="startDate")
    end_date: SafeStr | None = Field(None, alias="endDate")


class Description(LocalText):
    """One description of a RAiD, with its type."""

    model_config = _SharedConfig

    type: IdRef | None = None


class AccessStatement(BaseModel):
    """The free-text access statement of a RAiD."""

    model_config = _SharedConfig

    text: SafeStr | None = None
    language: IdRef | None = None


class Access(BaseModel):
    """The access status of a RAiD.

    The Federation API serves open-access RAiDs only; access moves from
    embargoed to open, never back. ``embargoExpiry`` stays visible on
    records whose embargo ended.
    """

    model_config = _SharedConfig

    type: IdRef | None = None
    statement: AccessStatement | None = None
    embargo_expiry: SafeStr | None = Field(None, alias="embargoExpiry")


class Position(DatedRef):
    """A contributor's position over one period of the project."""

    model_config = _SharedConfig


class Contributor(BaseModel):
    """A person or group that contributed to the project, by ORCID."""

    model_config = _SharedConfig

    id: SafeStr | None = None
    schema_uri: SafeStr | None = Field(None, alias="schemaUri")
    contact: bool | None = None
    leader: bool | None = None
    email: SafeStr | None = None
    status: SafeStr | None = None
    uuid: SafeStr | None = None
    position: SafeList[Position] = []
    role: SafeList[IdRef] = []


class Organisation(BaseModel):
    """An organisation associated with the project, by ROR."""

    model_config = _SharedConfig

    id: SafeStr | None = None
    schema_uri: SafeStr | None = Field(None, alias="schemaUri")
    role: SafeList[DatedRef] = []


class Keyword(LocalText):
    """One keyword of a subject."""

    model_config = _SharedConfig


class Subject(BaseModel):
    """A subject classification of the project, with its keywords."""

    model_config = _SharedConfig

    id: SafeStr | None = None
    schema_uri: SafeStr | None = Field(None, alias="schemaUri")
    keyword: SafeList[Keyword] = []


class RelatedObject(BaseModel):
    """Another persistent identifier the project relates to (DOI, ORCID, grant)."""

    model_config = _SharedConfig

    id: SafeStr | None = None
    schema_uri: SafeStr | None = Field(None, alias="schemaUri")
    type: IdRef | None = None
    category: SafeList[IdRef] = []


class RelatedRaid(BaseModel):
    """Another RAiD the project relates to, by its handle URL."""

    model_config = _SharedConfig

    id: SafeStr | None = None
    type: IdRef | None = None


class AlternateIdentifier(BaseModel):
    """A local or legacy identifier of the project, free-form."""

    model_config = _SharedConfig

    id: SafeStr | None = None
    type: SafeStr | None = None


class AlternateUrl(BaseModel):
    """A URL that presents the project outside the RAiD system."""

    model_config = _SharedConfig

    url: SafeStr | None = None


class SpatialCoverage(BaseModel):
    """A geographic area the project covers, by GeoNames or OSM id."""

    model_config = _SharedConfig

    id: SafeStr | None = None
    schema_uri: SafeStr | None = Field(None, alias="schemaUri")
    place: SafeList[LocalText] = []


class ProjectDate(BaseModel):
    """The date range of the project."""

    model_config = _SharedConfig

    start_date: SafeStr | None = Field(None, alias="startDate")
    end_date: SafeStr | None = Field(None, alias="endDate")


class RaidMetadata(BaseModel):
    """Record timestamps as epoch seconds, from the minting service."""

    model_config = _SharedConfig

    created: int | None = None
    updated: int | None = None


class Raid(BaseModel):
    """A complete RAiD metadata record, as the minting agency provides it.

    Unknown fields survive in ``model_extra``, because the metadata schema
    evolves additively and records from different schema versions travel
    through the same API.
    """

    model_config = _SharedConfig

    identifier: RaidIdentifier | None = None
    title: SafeList[Title] = []
    description: SafeList[Description] = []
    contributor: SafeList[Contributor] = []
    organisation: SafeList[Organisation] = []
    subject: SafeList[Subject] = []
    related_object: SafeList[RelatedObject] = Field([], alias="relatedObject")
    related_raid: SafeList[RelatedRaid] = Field([], alias="relatedRaid")
    alternate_identifier: SafeList[AlternateIdentifier] = Field(
        [], alias="alternateIdentifier"
    )
    alternate_url: SafeList[AlternateUrl] = Field([], alias="alternateUrl")
    access: Access | None = None
    date: ProjectDate | None = None
    spatial_coverage: SafeList[SpatialCoverage] = Field([], alias="spatialCoverage")
    metadata: RaidMetadata | None = None

    @property
    def id(self) -> str | None:
        """The RAiD handle URL (``https://raid.org/10.26259/488751``)."""
        return self.identifier.id if self.identifier is not None else None


class ServicePoint(BaseModel):
    """A registration agency's service point from the ``/service-point/`` directory.

    The directory returns these three fields only. ``id`` identifies the
    service point in ``RaidIdentifier.owner.service_point``; ids are
    allocated in blocks per agency, but agencies on pre-allocation
    releases may share a number.
    """

    model_config = _SharedConfig

    id: int | None = None
    name: SafeStr | None = None
    identifier_owner: SafeStr | None = Field(None, alias="identifierOwner")


__all__ = [
    "Access",
    "AccessStatement",
    "AlternateIdentifier",
    "AlternateUrl",
    "Contributor",
    "Description",
    "DatedRef",
    "IdRef",
    "IdentifierOwner",
    "Keyword",
    "LocalText",
    "Organisation",
    "Position",
    "ProjectDate",
    "Raid",
    "RaidIdentifier",
    "RaidMetadata",
    "RelatedObject",
    "RelatedRaid",
    "ServicePoint",
    "SpatialCoverage",
    "Subject",
    "Title",
]
