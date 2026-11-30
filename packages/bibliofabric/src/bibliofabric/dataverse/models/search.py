"""Pydantic models for Dataverse search results."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

from .dataset import MetadataBlock

_MODEL_CONFIG = ConfigDict(extra="allow", populate_by_name=True)


class SearchContact(BaseModel):
    """One dataset contact of a search result (``name``, ``affiliation``)."""

    model_config = _MODEL_CONFIG

    name: SafeStr | None = None
    affiliation: str | None = None


class SearchResult(BaseModel):
    """One item of the search API.

    The three object types share this one item shape, and each type fills
    a different subset: dataverse items carry ``identifier`` and
    ``description``; dataset items carry ``global_id``, ``citation``,
    ``versionId``, and the ``majorVersion``/``minorVersion`` pair; file
    items carry ``file_id``, ``file_persistent_id``, ``md5``,
    ``size_in_bytes``, and the ``dataset_*`` members of their parent
    dataset. ``entity_id`` appears only when the query passed
    ``show_entity_ids=true``. ``metadata_blocks`` appears only when the
    query passed ``metadata_fields``.
    """

    model_config = _MODEL_CONFIG

    name: SafeStr | None = None
    type: SafeStr | None = None
    url: str | None = None
    image_url: str | None = Field(None, alias="imageUrl")
    global_id: str | None = Field(None, alias="global_id")
    entity_id: int | None = Field(None, alias="entity_id")
    identifier: SafeStr | None = None
    description: str | None = None
    published_at: str | None = Field(None, alias="published_at")
    publisher: str | None = None
    citation: str | None = None
    citation_html: str | None = Field(None, alias="citationHtml")
    identifier_of_dataverse: str | None = Field(None, alias="identifier_of_dataverse")
    name_of_dataverse: str | None = Field(None, alias="name_of_dataverse")
    parent_dataverse_name: str | None = Field(None, alias="parentDataverseName")
    parent_dataverse_identifier: str | None = Field(
        None, alias="parentDataverseIdentifier"
    )
    publication_statuses: SafeList[str] = Field(
        default_factory=list, alias="publicationStatuses"
    )
    storage_identifier: str | None = Field(None, alias="storageIdentifier")
    subjects: SafeList[str] = []
    file_count: int | None = Field(None, alias="fileCount")
    version_id: int | None = Field(None, alias="versionId")
    version_state: str | None = Field(None, alias="versionState")
    major_version: int | None = Field(None, alias="majorVersion")
    minor_version: int | None = Field(None, alias="minorVersion")
    created_at: str | None = Field(None, alias="createdAt")
    updated_at: str | None = Field(None, alias="updatedAt")
    release_or_create_date: str | None = Field(None, alias="releaseOrCreateDate")
    contacts: SafeList[SearchContact] = []
    authors: SafeList[str] = []
    producers: SafeList[str] = []
    publications: SafeList[dict[str, Any]] = []
    score: float | None = None
    matches: dict[str, Any] | None = None
    metadata_blocks: dict[str, MetadataBlock] | None = Field(
        None, alias="metadataBlocks"
    )
    file_id: int | None = Field(None, alias="file_id")
    file_persistent_id: str | None = Field(None, alias="file_persistent_id")
    file_type: str | None = Field(None, alias="file_type")
    file_content_type: str | None = Field(None, alias="file_content_type")
    size_in_bytes: int | None = Field(None, alias="size_in_bytes")
    md5: str | None = None
    checksum: dict[str, Any] | None = None
    restricted: bool | None = None
    can_download_file: bool | None = Field(None, alias="canDownloadFile")
    dataset_id: int | None = Field(None, alias="dataset_id")
    dataset_name: str | None = Field(None, alias="dataset_name")
    dataset_persistent_id: str | None = Field(None, alias="dataset_persistent_id")
    dataset_citation: str | None = Field(None, alias="dataset_citation")


__all__ = ["SearchContact", "SearchResult"]
