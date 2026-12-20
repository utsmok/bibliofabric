"""Pydantic models for re3data repository metadata (schema 4.0).

The models validate the dicts that :mod:`bibliofabric.re3data.record` builds
from the XML bodies. Every field is optional and ``extra="allow"`` keeps any
element a later schema version adds. Element attributes arrive behind an
``@`` prefix, and a named element with attributes and text stores its text
under ``text``, so names carry a ``language`` next to the value.
"""

import re
from datetime import date
from typing import Any

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from bibliofabric import SafeList, SafeStr

#: Full ISO dates; the API also serves bare years on some records.
_FULL_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _wrap_nested(data: Any, fields: frozenset[str], named: frozenset[str]) -> Any:
    """Normalize and wrap the values of repeated or named elements.

    ``fields`` holds elements the API repeats but serves once sometimes: a
    single record becomes a one-element list. ``named`` holds elements that
    carry a language attribute: a bare text value becomes the ``{"text": …}``
    dict :class:`LocalizedName` reads.
    """
    if not isinstance(data, dict):
        return data
    for name in named:
        value = data.get(name)
        if isinstance(value, str):
            data[name] = {"text": value} if value else None
        elif isinstance(value, list):
            data[name] = [
                {"text": item} if isinstance(item, str) else item
                for item in value
                if not (isinstance(item, str) and not item)
            ]
    for name in fields:
        value = data.get(name)
        if isinstance(value, dict):
            data[name] = [value]
    return data


def _blank_date(value: object) -> object:
    """Turn blank, ``None``, or partial dates into ``None``.

    The API serves bare years and year-month values on some records (for
    example ``1987``); only full ``YYYY-MM-DD`` strings parse as dates. Some
    records wrap the date in one child element
    (``<r3d:endDate><r3d:offline>2024-02-29</r3d:offline></r3d:endDate>``);
    the child's text is the date.
    """
    if isinstance(value, dict) and len(value) == 1:
        value = next(iter(value.values()))
    if isinstance(value, str) and not _FULL_DATE.fullmatch(value):
        return None
    if value in (None, ""):
        return None
    return value


class LocalizedName(BaseModel):
    """One name or description with its optional language tag."""

    name: SafeStr | None = Field(default=None, alias="text")
    language: SafeStr | None = Field(default=None, alias="@language")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Link(BaseModel):
    """One ``link`` element of a list entry; the API serves ``rel="self"``."""

    href: SafeStr | None = Field(default=None, alias="@href")
    rel: SafeStr | None = Field(default=None, alias="@rel")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class RepositoryIdentifiers(BaseModel):
    """The re3data id and DOI of one repository."""

    re3data: SafeStr | None = None
    doi: SafeStr | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class RepositoryIdentifier(BaseModel):
    """One external identifier of the repository, for example FAIRsharing."""

    identifier_type: SafeStr | None = Field(
        default=None, alias="repositoryIdentifierType"
    )
    identifier_value: SafeStr | None = Field(
        default=None, alias="repositoryIdentifierValue"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class RepositoryContact(BaseModel):
    """One contact channel of the repository."""

    contact_information: SafeStr | None = Field(
        default=None, alias="repositoryContactInformation"
    )
    contact_type: SafeStr | None = Field(default=None, alias="repositoryContactType")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Subject(BaseModel):
    """One subject of the repository in the DFG subject classification."""

    subject_id: SafeStr | None = Field(default=None, alias="subjectId")
    subject_name: SafeStr | None = Field(default=None, alias="subjectName")
    subject_scheme: SafeStr | None = Field(default=None, alias="@subjectScheme")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class ContentType(BaseModel):
    """One content type of the repository in the COAR resource type scheme."""

    content_type_id: SafeStr | None = Field(default=None, alias="contentTypeId")
    content_type_name: SafeStr | None = Field(default=None, alias="contentTypeName")
    content_type_scheme: SafeStr | None = Field(
        default=None, alias="@contentTypeScheme"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class InstitutionIdentifier(BaseModel):
    """One external identifier of an institution, for example a ROR id."""

    identifier_type: SafeStr | None = Field(
        default=None, alias="institutionIdentifierType"
    )
    identifier_url: SafeStr | None = Field(
        default=None, alias="institutionIdentifierUrl"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Institution(BaseModel):
    """One institution responsible for the repository."""

    institution_name: LocalizedName | None = Field(
        default=None, alias="institutionName"
    )
    institution_additional_names: SafeList[LocalizedName] = Field(
        default=[], alias="institutionAdditionalName"
    )
    institution_countries: SafeList[str] = Field(default=[], alias="institutionCountry")
    responsibility_types: SafeList[str] = Field(default=[], alias="responsibilityType")
    institution_type: SafeStr | None = Field(default=None, alias="institutionType")
    institution_url: SafeStr | None = Field(default=None, alias="institutionUrl")
    institution_identifiers: SafeList[InstitutionIdentifier] = Field(
        default=[], alias="institutionIdentifier"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _wrap_lists(cls, data: Any) -> Any:
        return _wrap_nested(
            data,
            frozenset({"institutionAdditionalName", "institutionIdentifier"}),
            frozenset({"institutionName", "institutionAdditionalName"}),
        )


class Policy(BaseModel):
    """One policy of the repository."""

    policy_name: SafeStr | None = Field(default=None, alias="policyName")
    policy_url: SafeStr | None = Field(default=None, alias="policyUrl")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class FunderIdentifier(BaseModel):
    """One external identifier of a funder, for example a Crossref id."""

    identifier_type: SafeStr | None = Field(default=None, alias="funderIdentifierType")
    identifier_value: SafeStr | None = Field(
        default=None, alias="funderIdentifierValue"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class FundingInformation(BaseModel):
    """One funding source of the repository."""

    funder_name: SafeStr | None = Field(default=None, alias="funderName")
    funder_identifiers: SafeList[FunderIdentifier] = Field(
        default=[], alias="funderIdentifier"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _wrap_lists(cls, data: Any) -> Any:
        return _wrap_nested(data, frozenset({"funderIdentifier"}), frozenset())


class License(BaseModel):
    """One license of the database, its data, or its data uploads."""

    license_name: SafeStr | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "databaseLicenseName", "dataLicenseName", "dataUploadLicenseName"
        ),
    )
    license_url: SafeStr | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "databaseLicenseUrl", "dataLicenseUrl", "dataUploadLicenseUrl"
        ),
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class DataAccess(BaseModel):
    """One data access condition with its restrictions."""

    data_access_type: SafeStr | None = Field(default=None, alias="dataAccessType")
    data_access_restrictions: SafeList[str] = Field(
        default=[], alias="dataAccessRestriction"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _wrap_lists(cls, data: Any) -> Any:
        return _wrap_nested(data, frozenset({"dataAccessRestriction"}), frozenset())


class DatabaseAccess(BaseModel):
    """The database access condition with its restrictions."""

    database_access_type: SafeStr | None = Field(
        default=None, alias="databaseAccessType"
    )
    database_access_restrictions: SafeList[str] = Field(
        default=[], alias="databaseAccessRestriction"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _wrap_lists(cls, data: Any) -> Any:
        return _wrap_nested(data, frozenset({"databaseAccessRestriction"}), frozenset())


class DataUpload(BaseModel):
    """One data upload condition with its restrictions."""

    data_upload_type: SafeStr | None = Field(default=None, alias="dataUploadType")
    data_upload_restrictions: SafeList[str] = Field(
        default=[], alias="dataUploadRestriction"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _wrap_lists(cls, data: Any) -> Any:
        return _wrap_nested(data, frozenset({"dataUploadRestriction"}), frozenset())


class Api(BaseModel):
    """One machine interface of the repository."""

    api_type: SafeStr | None = Field(default=None, alias="apiType")
    api_url: SafeStr | None = Field(default=None, alias="apiUrl")
    api_documentation: SafeStr | None = Field(default=None, alias="apiDocumentation")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class MetadataStandard(BaseModel):
    """One metadata standard the repository serves."""

    metadata_standard_name: SafeStr | None = Field(
        default=None, alias="metadataStandardName"
    )
    metadata_standard_url: SafeStr | None = Field(
        default=None, alias="metadataStandardUrl"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Syndication(BaseModel):
    """One syndication feed of the repository."""

    syndication_type: SafeStr | None = Field(default=None, alias="syndicationType")
    syndication_url: SafeStr | None = Field(default=None, alias="syndicationUrl")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class RepositorySummary(BaseModel):
    """One entry of the list route: id, DOI, name, and the detail link."""

    id: SafeStr = ""
    doi: SafeStr | None = None
    name: SafeStr | None = None
    link: Link | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Repository(BaseModel):
    """One repository description from the detail route (schema 4.0)."""

    identifiers: RepositoryIdentifiers | None = None
    repository_name: LocalizedName | None = Field(default=None, alias="repositoryName")
    additional_names: SafeList[LocalizedName] = Field(
        default=[], alias="additionalName"
    )
    repository_url: SafeStr | None = Field(default=None, alias="repositoryUrl")
    syndications: SafeList[Syndication] = Field(default=[], alias="syndication")
    repository_identifiers: SafeList[RepositoryIdentifier] = Field(
        default=[], alias="repositoryIdentifier"
    )
    descriptions: SafeList[LocalizedName] = Field(default=[], alias="description")
    repository_contacts: SafeList[RepositoryContact] = Field(
        default=[], alias="repositoryContact"
    )
    types: SafeList[str] = Field(default=[], alias="type")
    size: SafeList[str] = []
    start_date: date | None = Field(default=None, alias="startDate")
    end_date: date | None = Field(default=None, alias="endDate")
    repository_languages: SafeList[str] = Field(default=[], alias="repositoryLanguage")
    subjects: SafeList[Subject] = Field(default=[], alias="subject")
    mission_statement_url: SafeStr | None = Field(
        default=None, alias="missionStatementUrl"
    )
    content_types: SafeList[ContentType] = Field(default=[], alias="contentType")
    provider_types: SafeList[str] = Field(default=[], alias="providerType")
    keywords: SafeList[str] = Field(default=[], alias="keyword")
    institutions: SafeList[Institution] = Field(default=[], alias="institution")
    policies: SafeList[Policy] = Field(default=[], alias="policy")
    funding_information: SafeList[FundingInformation] = Field(
        default=[], alias="fundingInformation"
    )
    database_access: DatabaseAccess | None = Field(default=None, alias="databaseAccess")
    database_licenses: SafeList[License] = Field(default=[], alias="databaseLicense")
    data_accesses: SafeList[DataAccess] = Field(default=[], alias="dataAccess")
    data_licenses: SafeList[License] = Field(default=[], alias="dataLicense")
    data_uploads: SafeList[DataUpload] = Field(default=[], alias="dataUpload")
    data_upload_licenses: SafeList[License] = Field(
        default=[], alias="dataUploadLicense"
    )
    software: SafeList[str] = []
    versioning: SafeStr | None = None
    apis: SafeList[Api] = Field(default=[], alias="api")
    pid_systems: SafeList[str] = Field(default=[], alias="pidSystem")
    metrics: SafeList[str] = []
    citation_guideline_url: SafeStr | None = Field(
        default=None, alias="citationGuidelineUrl"
    )
    aid_systems: SafeList[str] = Field(default=[], alias="aidSystem")
    enhanced_publication: SafeStr | None = Field(
        default=None, alias="enhancedPublication"
    )
    metadata_standards: SafeList[MetadataStandard] = Field(
        default=[], alias="metadataStandard"
    )
    remarks: SafeStr | None = None
    entry_date: date | None = Field(default=None, alias="entryDate")
    last_update: date | None = Field(default=None, alias="lastUpdate")

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _wrap_lists(cls, data: Any) -> Any:
        return _wrap_nested(
            data,
            frozenset(
                {
                    "repositoryIdentifier",
                    "additionalName",
                    "syndication",
                    "description",
                    "repositoryContact",
                    "subject",
                    "contentType",
                    "institution",
                    "policy",
                    "fundingInformation",
                    "databaseLicense",
                    "dataAccess",
                    "dataLicense",
                    "dataUpload",
                    "dataUploadLicense",
                    "api",
                    "metadataStandard",
                }
            ),
            frozenset({"repositoryName", "additionalName", "description"}),
        )

    @field_validator(
        "start_date", "end_date", "entry_date", "last_update", mode="before"
    )
    @classmethod
    def _parse_dates(cls, value: object) -> object:
        return _blank_date(value)

    @property
    def re3data_id(self) -> str | None:
        """The re3data identifier, for example ``r3d100010468``."""
        return self.identifiers.re3data if self.identifiers else None

    @property
    def doi(self) -> str | None:
        """The DOI of the repository record."""
        return self.identifiers.doi if self.identifiers else None

    @property
    def name(self) -> str | None:
        """The repository name in its first recorded language."""
        if self.repository_name is None:
            return None
        return self.repository_name.name


__all__ = [
    "Api",
    "ContentType",
    "DataAccess",
    "DatabaseAccess",
    "DataUpload",
    "FunderIdentifier",
    "FundingInformation",
    "Institution",
    "InstitutionIdentifier",
    "License",
    "Link",
    "LocalizedName",
    "MetadataStandard",
    "Policy",
    "Repository",
    "RepositoryContact",
    "RepositoryIdentifier",
    "RepositoryIdentifiers",
    "RepositorySummary",
    "Subject",
    "Syndication",
]
