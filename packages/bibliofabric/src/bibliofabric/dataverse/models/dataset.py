"""Pydantic models for Dataverse dataset versions, datasets, and files.

The typed metadata field values (``typeName``, ``multiple``,
``typeClass``, ``value``) keep the shapes the API gives: ``value`` is
``Any``, because a primitive field carries a string, a ``multiple``
field a list, and a compound field a list of objects whose members are
typed field values again.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, RootModel

from bibliofabric import SafeList, SafeStr

_MODEL_CONFIG = ConfigDict(extra="allow", populate_by_name=True)


class MetadataFieldValue(BaseModel):
    """One typed metadata field of a metadata block.

    ``value`` holds what the API gives: a string or number for a
    primitive field, a list for a ``multiple`` field, and a list of
    objects for a ``compound`` field, whose members map subfield names to
    further typed field values.
    """

    model_config = _MODEL_CONFIG

    type_name: str | None = Field(None, alias="typeName")
    multiple: bool | None = None
    type_class: str | None = Field(None, alias="typeClass")
    value: Any = None


class MetadataBlock(BaseModel):
    """One metadata block of a dataset version (``citation`` and so on)."""

    model_config = _MODEL_CONFIG

    name: SafeStr | None = None
    display_name: str | None = Field(None, alias="displayName")
    fields: SafeList[MetadataFieldValue] = []
    display_on_create: bool | None = Field(None, alias="displayOnCreate")


class License(BaseModel):
    """The license of a dataset version (``CC0 1.0`` and so on)."""

    model_config = _MODEL_CONFIG

    name: SafeStr | None = None
    uri: str | None = None
    icon_uri: str | None = Field(None, alias="iconUri")
    rights_identifier: str | None = Field(None, alias="rightsIdentifier")
    rights_identifier_scheme: str | None = Field(None, alias="rightsIdentifierScheme")
    scheme_uri: str | None = Field(None, alias="schemeUri")
    language_code: str | None = Field(None, alias="languageCode")


class FileChecksum(BaseModel):
    """The checksum of a data file (``type`` plus ``value``)."""

    model_config = _MODEL_CONFIG

    type: SafeStr | None = None
    value: SafeStr | None = None


class DataFile(BaseModel):
    """The stored data file behind a file entry.

    ``filesize`` counts bytes. ``md5`` repeats the checksum value for
    files ingested before the generic ``checksum`` object existed.
    """

    model_config = _MODEL_CONFIG

    id: int
    persistent_id: str | None = Field(None, alias="persistentId")
    pid_url: str | None = Field(None, alias="pidURL")
    filename: SafeStr | None = None
    content_type: str | None = Field(None, alias="contentType")
    friendly_type: str | None = Field(None, alias="friendlyType")
    filesize: int | None = None
    description: str | None = None
    storage_identifier: str | None = Field(None, alias="storageIdentifier")
    root_data_file_id: int | None = Field(None, alias="rootDataFileId")
    checksum: FileChecksum | None = None
    md5: str | None = None
    tabular_data: bool | None = Field(None, alias="tabularData")
    creation_date: str | None = Field(None, alias="creationDate")
    publication_date: str | None = Field(None, alias="publicationDate")
    last_update_time: str | None = Field(None, alias="lastUpdateTime")
    embargo: dict[str, Any] | None = None
    retention: dict[str, Any] | None = None


class FileMetadata(BaseModel):
    """One file of a dataset version.

    The ``/datasets/{id}/versions/{v}/files`` route, the ``files`` member
    of a version, and the ``/files/{id}`` route all answer this shape:
    the file metadata entry with the ``dataFile`` object nested inside.
    """

    model_config = _MODEL_CONFIG

    label: SafeStr | None = None
    description: str | None = None
    restricted: bool | None = None
    version: int | None = None
    dataset_version_id: int | None = Field(None, alias="datasetVersionId")
    data_file: DataFile | None = Field(None, alias="dataFile")
    directory_label: str | None = Field(None, alias="directoryLabel")
    categories: SafeList[str] = []
    data_variables: SafeList[dict[str, Any]] = Field(
        default_factory=list, alias="dataVariables"
    )

    @property
    def file_id(self) -> int | None:
        """The numeric file id of the nested ``dataFile``, if any."""
        return self.data_file.id if self.data_file is not None else None

    @property
    def filename(self) -> str | None:
        """The file name: the nested ``filename``, else the ``label``."""
        if self.data_file is not None and self.data_file.filename:
            return str(self.data_file.filename)
        return str(self.label) if self.label else None


class DatasetVersion(BaseModel):
    """One version of a dataset.

    The ``/datasets/{id}/versions`` routes answer this object; the
    ``latestVersion`` member of ``/datasets/{id}`` carries the same
    shape. ``version_state`` is ``RELEASED``, ``DRAFT``, or
    ``DEACCESSIONED``. The metadata blocks keep the typed field values
    the API gives.
    """

    model_config = _MODEL_CONFIG

    id: int
    dataset_id: int | None = Field(None, alias="datasetId")
    dataset_persistent_id: str | None = Field(None, alias="datasetPersistentId")
    dataset_type: str | None = Field(None, alias="datasetType")
    storage_identifier: str | None = Field(None, alias="storageIdentifier")
    version_number: int | None = Field(None, alias="versionNumber")
    version_minor_number: int | None = Field(None, alias="versionMinorNumber")
    internal_version_number: int | None = Field(None, alias="internalVersionNumber")
    version_state: str | None = Field(None, alias="versionState")
    latest_version_publishing_state: str | None = Field(
        None, alias="latestVersionPublishingState"
    )
    deaccession_note: str | None = Field(None, alias="deaccessionNote")
    deaccession_link: str | None = Field(None, alias="deaccessionLink")
    distribution_date: str | None = Field(None, alias="distributionDate")
    production_date: str | None = Field(None, alias="productionDate")
    last_update_time: str | None = Field(None, alias="lastUpdateTime")
    release_time: str | None = Field(None, alias="releaseTime")
    create_time: str | None = Field(None, alias="createTime")
    publication_date: str | None = Field(None, alias="publicationDate")
    citation_date: str | None = Field(None, alias="citationDate")
    license: License | None = None
    file_access_request: bool | None = Field(None, alias="fileAccessRequest")
    terms_of_access: str | None = Field(None, alias="termsOfAccess")
    citation: str | None = None
    metadata_blocks: dict[str, MetadataBlock] | None = Field(
        None, alias="metadataBlocks"
    )
    files: SafeList[FileMetadata] = []

    @property
    def version(self) -> str | None:
        """The version label ``major.minor`` of a released version."""
        if self.version_number is None:
            return None
        return f"{self.version_number}.{self.version_minor_number or 0}"


class Dataset(BaseModel):
    """One dataset, as the ``/datasets/{id}`` routes answer it.

    ``latest_version`` is the newest version the caller can see: the
    draft for callers with an API token that has access, otherwise the
    newest published version. The ``protocol``, ``authority``, and
    ``separator`` members spell the persistent id.
    """

    model_config = _MODEL_CONFIG

    id: int
    identifier: SafeStr | None = None
    persistent_url: str | None = Field(None, alias="persistentUrl")
    protocol: str | None = None
    authority: str | None = None
    separator: str | None = None
    publisher: str | None = None
    publication_date: str | None = Field(None, alias="publicationDate")
    dataset_type: str | None = Field(None, alias="datasetType")
    storage_identifier: str | None = Field(None, alias="storageIdentifier")
    is_released: bool | None = Field(None, alias="isReleased")
    latest_version: DatasetVersion | None = Field(None, alias="latestVersion")
    locks: SafeList[dict[str, Any]] = []

    @property
    def persistent_id(self) -> str | None:
        """The persistent id spelled from ``protocol:authority/identifier``."""
        if not self.protocol or not self.authority or not self.identifier:
            return None
        return (
            f"{self.protocol}:{self.authority}{self.separator or ''}{self.identifier}"
        )


class MetadataBlocks(RootModel[dict[str, MetadataBlock]]):
    """The metadata blocks of one dataset version, keyed by block name.

    The ``/datasets/{id}/versions/{v}/metadata`` route answers this
    mapping; the ``metadataBlocks`` member of a version reuses
    :class:`MetadataBlock` values directly.
    """

    @property
    def names(self) -> list[str]:
        """The block names in the answer order."""
        return list(self.root.keys())


__all__ = [
    "DataFile",
    "Dataset",
    "DatasetVersion",
    "FileChecksum",
    "FileMetadata",
    "License",
    "MetadataBlock",
    "MetadataBlocks",
    "MetadataFieldValue",
]
