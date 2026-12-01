"""Pydantic models for CodeMeta JSON-LD documents (``codemeta.json``).

The record model rejects every term outside the CodeMeta vocabulary: the
field list is the union of the published CodeMeta 2.0, 3.0, and 4.0 context
terms, so an unknown key fails validation instead of passing silently. Agent
and work objects keep ``extra="allow"`` because their properties come from
the much larger schema.org surface the vocabulary points at.
"""

from collections.abc import Mapping
from datetime import date
from typing import Annotated, Any, TypeVar

from pydantic import (
    AliasChoices,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
)

from bibliofabric import SafeList

T = TypeVar("T")


def _wrap_single(value: Any) -> Any:
    """Wrap the single objects and strings schema.org allows into a list."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


SingleOrList = Annotated[list[T], BeforeValidator(_wrap_single)]
"""List field that also accepts the single value schema.org allows."""


def _dependency_items(value: Any) -> Any:
    """Flatten the keyed-object dependency lists codemetar writes.

    codemetar serializes R named dependency lists as ``{"1": {...}, "2":
    {...}}``; the numeric keys carry the order.
    """
    if isinstance(value, Mapping):
        if any(key in value for key in ("@type", "type", "name")):
            return [value]
        keys = sorted(
            value, key=lambda k: (0, int(k)) if str(k).isdigit() else (1, str(k))
        )
        return [value[k] for k in keys if value[k] is not None]
    if isinstance(value, list):
        return [item for item in value if item is not None]
    return _wrap_single(value)


DependencyList = Annotated[list[T], BeforeValidator(_dependency_items)]
"""Dependency field that accepts a keyed object, a single value, or a list."""

_JSONLD_ID = AliasChoices("@id", "id")
_JSONLD_TYPE = AliasChoices("@type", "type")

#: ``@type`` values a codemeta.json record may carry (CodeMeta 2.0 to 4.0).
RECORD_TYPES = (
    "SoftwareSourceCode",
    "SoftwareApplication",
    "WebApplication",
    "WebAPI",
)

#: ``@type`` values an agent object may carry.
AGENT_TYPES = ("Person", "Organization", "ContactPoint", "Role")


class CodemetaCreativeWork(BaseModel):
    """A schema.org CreativeWork an agent reference points at.

    Grants, encodings, and related works land here; their schema.org keys
    that the CodeMeta vocabulary does not name stay in ``model_extra``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = Field(default=None, validation_alias=_JSONLD_ID)
    entity_type: str | None = Field(default=None, validation_alias=_JSONLD_TYPE)
    name: str | None = None
    url: SafeList[str] | None = None
    identifier: SafeList[str] | None = None
    description: str | None = None


class CodemetaAgent(BaseModel):
    """A Person, Organization, ContactPoint, or Role of a record.

    The model carries the schema.org properties the vocabulary points at for
    Person and Organization; other schema.org keys stay in ``model_extra``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = Field(default=None, validation_alias=_JSONLD_ID)
    entity_type: str | None = Field(
        default=None,
        validation_alias=_JSONLD_TYPE,
        description="Person, Organization, ContactPoint, or Role.",
    )
    name: str | None = None
    given_name: str | None = Field(default=None, validation_alias="givenName")
    family_name: str | None = Field(default=None, validation_alias="familyName")
    email: str | None = None
    address: str | None = None
    url: str | None = None
    identifier: str | None = None
    affiliation: SingleOrList["CodemetaAgent"] | None = None
    same_as: SafeList[str] | None = Field(default=None, validation_alias="sameAs")
    position: int | None = None
    contact_type: str | None = Field(default=None, validation_alias="contactType")
    role_name: str | None = Field(default=None, validation_alias="roleName")
    start_date: date | None = Field(default=None, validation_alias="startDate")

    @field_validator("entity_type")
    @classmethod
    def _check_agent_type(cls, value: str | None) -> str | None:
        if value is not None and value not in AGENT_TYPES:
            raise ValueError(
                f"agent @type must be one of {', '.join(AGENT_TYPES)}, got {value!r}"
            )
        return value


class CodemetaRecord(BaseModel):
    """A parsed ``codemeta.json`` document.

    Unknown keys raise ``ValidationError``, so a document with a term the
    CodeMeta vocabulary does not define is rejected instead of parsed. The
    field list covers the terms of the published CodeMeta 2.0, 3.0, and 4.0
    contexts; a term two contexts spell differently reads from either
    spelling, so legacy files parse like current ones.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    context: str = Field(
        validation_alias="@context",
        description="The CodeMeta JSON-LD context URL.",
    )
    id: str | None = Field(default=None, validation_alias=_JSONLD_ID)
    entity_type: str = Field(
        validation_alias=_JSONLD_TYPE,
        description="SoftwareSourceCode, SoftwareApplication, WebApplication, or WebAPI.",
    )
    name: str | None = None
    alternate_name: SafeList[str] | None = Field(
        default=None, validation_alias="alternateName"
    )
    description: str | None = None
    identifier: SafeList[str] | None = None
    version: str | None = None
    software_version: str | None = Field(
        default=None, validation_alias="softwareVersion"
    )
    development_status: str | None = Field(
        default=None, validation_alias="developmentStatus"
    )
    application_category: SafeList[str] | None = Field(
        default=None, validation_alias="applicationCategory"
    )
    application_sub_category: SafeList[str] | None = Field(
        default=None, validation_alias="applicationSubCategory"
    )
    keywords: SafeList[str] | None = None
    programming_language: SingleOrList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="programmingLanguage"
    )
    operating_system: SafeList[str] | None = Field(
        default=None, validation_alias="operatingSystem"
    )
    runtime_platform: SafeList[str] | None = Field(
        default=None, validation_alias="runtimePlatform"
    )
    memory_requirements: SafeList[str] | None = Field(
        default=None, validation_alias="memoryRequirements"
    )
    processor_requirements: SafeList[str] | None = Field(
        default=None, validation_alias="processorRequirements"
    )
    storage_requirements: SafeList[str] | None = Field(
        default=None, validation_alias="storageRequirements"
    )
    software_requirements: DependencyList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="softwareRequirements"
    )
    software_suggestions: DependencyList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="softwareSuggestions"
    )
    feature_list: SafeList[str] | None = Field(
        default=None, validation_alias="featureList"
    )
    permissions: SafeList[str] | None = None
    is_accessible_for_free: bool | None = Field(
        default=None, validation_alias="isAccessibleForFree"
    )
    license: SingleOrList[str | CodemetaCreativeWork] | None = None
    copyright_year: int | None = Field(default=None, validation_alias="copyrightYear")
    file_size: str | None = Field(default=None, validation_alias="fileSize")
    file_format: SafeList[str] | None = Field(
        default=None, validation_alias="fileFormat"
    )
    encoding_format: SafeList[str] | None = Field(
        default=None, validation_alias="encodingFormat"
    )
    date_created: date | None = Field(default=None, validation_alias="dateCreated")
    date_modified: date | None = Field(default=None, validation_alias="dateModified")
    date_published: date | None = Field(default=None, validation_alias="datePublished")
    embargo_date: date | None = Field(default=None, validation_alias="embargoDate")
    embargo_end_date: date | None = Field(
        default=None, validation_alias="embargoEndDate"
    )
    end_date: date | None = Field(default=None, validation_alias="endDate")
    author: SingleOrList[CodemetaAgent | str] | None = None
    contributor: SingleOrList[CodemetaAgent | str] | None = None
    creator: SingleOrList[CodemetaAgent | str] | None = None
    editor: SingleOrList[CodemetaAgent | str] | None = None
    funder: SingleOrList[CodemetaAgent | str] | None = None
    maintainer: SingleOrList[CodemetaAgent | str] | None = None
    copyright_holder: SingleOrList[CodemetaAgent | str] | None = Field(
        default=None, validation_alias="copyrightHolder"
    )
    producer: SingleOrList[CodemetaAgent | str] | None = None
    provider: SingleOrList[CodemetaAgent | str] | None = None
    publisher: SingleOrList[CodemetaAgent | str] | None = None
    sponsor: SingleOrList[CodemetaAgent | str] | None = None
    contact_point: SingleOrList[CodemetaAgent | str] | None = Field(
        default=None, validation_alias="contactPoint"
    )
    build_instructions: SafeList[str] | None = Field(
        default=None, validation_alias="buildInstructions"
    )
    code_repository: SafeList[str] | None = Field(
        default=None, validation_alias="codeRepository"
    )
    continuous_integration: SafeList[str] | None = Field(
        default=None,
        validation_alias=AliasChoices("continuousIntegration", "contIntegration"),
        description="``continuousIntegration`` since CodeMeta 3.0, "
        "``contIntegration`` in 2.0 files.",
    )
    download_url: SafeList[str] | None = Field(
        default=None, validation_alias="downloadUrl"
    )
    install_url: SafeList[str] | None = Field(
        default=None, validation_alias="installUrl"
    )
    issue_tracker: SafeList[str] | None = Field(
        default=None, validation_alias="issueTracker"
    )
    readme: SafeList[str] | None = None
    related_link: SafeList[str] | None = Field(
        default=None, validation_alias="relatedLink"
    )
    same_as: SafeList[str] | None = Field(default=None, validation_alias="sameAs")
    url: SafeList[str] | None = None
    archived_at: SafeList[str] | None = Field(
        default=None, validation_alias="archivedAt"
    )
    cite_as_id: SafeList[str] | None = Field(default=None, validation_alias="citeAsID")
    cite_with: SafeList[str] | None = Field(default=None, validation_alias="citeWith")
    reference_publication: SafeList[str] | None = Field(
        default=None, validation_alias="referencePublication"
    )
    release_notes: SafeList[str] | None = Field(
        default=None, validation_alias="releaseNotes"
    )
    credit_text: str | None = Field(default=None, validation_alias="creditText")
    citation: SingleOrList[str | CodemetaCreativeWork] | None = None
    is_part_of: SingleOrList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="isPartOf"
    )
    has_part: SingleOrList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="hasPart"
    )
    encoding: SingleOrList[str | CodemetaCreativeWork] | None = None
    supporting_data: SingleOrList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="supportingData"
    )
    target_product: SingleOrList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="targetProduct"
    )
    related_software: SingleOrList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="relatedSoftware"
    )
    funding: SingleOrList[str | CodemetaCreativeWork] | None = None
    documentation: SingleOrList[str | CodemetaCreativeWork] | None = None
    software_help: SingleOrList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="softwareHelp"
    )
    position: SafeList[int | str] | None = None
    has_source_code: SingleOrList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="hasSourceCode"
    )
    is_source_code_of: SingleOrList[str | CodemetaCreativeWork] | None = Field(
        default=None, validation_alias="isSourceCodeOf"
    )
    review: SingleOrList[str | CodemetaCreativeWork] | None = None
    review_aspect: str | None = Field(default=None, validation_alias="reviewAspect")
    review_body: str | None = Field(default=None, validation_alias="reviewBody")

    @field_validator("context", mode="before")
    @classmethod
    def _check_context(cls, value: object) -> str:
        strings: list[str] = []
        if isinstance(value, list):
            strings = [item for item in value if isinstance(item, str)]
        elif isinstance(value, str):
            strings = [value]
        code_meta_urls = [s for s in strings if "codemeta" in s.lower()]
        if code_meta_urls:
            return code_meta_urls[0]
        raise ValueError(
            "@context must name CodeMeta, such as https://w3id.org/codemeta/3.0 "
            "or an array containing such a URL; structured JSON-LD context "
            "objects are not supported"
        )

    @field_validator("entity_type")
    @classmethod
    def _check_record_type(cls, value: str) -> str:
        if value not in RECORD_TYPES:
            raise ValueError(
                f"@type must be one of {', '.join(RECORD_TYPES)}, got {value!r}"
            )
        return value


__all__ = [
    "AGENT_TYPES",
    "RECORD_TYPES",
    "CodemetaAgent",
    "CodemetaCreativeWork",
    "CodemetaRecord",
]
