"""Pydantic models for Dataverse server info, metrics, and metadata blocks."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, RootModel

from bibliofabric import SafeStr

_MODEL_CONFIG = ConfigDict(extra="allow", populate_by_name=True)


class ServerVersion(BaseModel):
    """The Dataverse software version, as ``/info/version`` answers it."""

    model_config = _MODEL_CONFIG

    version: SafeStr | None = None
    build: SafeStr | None = None


class ServerInfo(BaseModel):
    """The server name, as ``/info/server`` answers it.

    The route spells the value ``message``, a leftover of its original
    use as a notification endpoint; the client names it ``server``.
    """

    model_config = _MODEL_CONFIG

    server: SafeStr | None = Field(None, alias="message")


class ExportFormatInfo(BaseModel):
    """One metadata exporter of ``/info/exportFormats``.

    ``name`` is the spelling the ``/datasets/export`` route expects (the
    ``Datacite`` entry answers ``DataCite`` as its display name).
    """

    model_config = _MODEL_CONFIG

    name: SafeStr | None = None
    display_name: str | None = Field(None, alias="displayName")
    media_type: str | None = Field(None, alias="mediaType")
    is_harvestable: bool | None = Field(None, alias="isHarvestable")
    is_visible_in_user_interface: bool | None = Field(
        None, alias="isVisibleInUserInterface"
    )
    xml_name_space: str | None = Field(None, alias="XMLNameSpace")
    xml_schema_location: str | None = Field(None, alias="XMLSchemaLocation")


class ExportFormats(RootModel[dict[str, ExportFormatInfo]]):
    """The metadata exporters of one installation, keyed by name."""

    @property
    def names(self) -> list[str]:
        """The exporter names in the answer order."""
        return list(self.root.keys())


class MetricResponse(BaseModel):
    """The ``data`` member of a metrics answer.

    Single-count metrics answer one object with a ``count``; time series
    and per-item metrics answer a JSON array (of ``{"date": ...,
    "count": ...}`` objects and per-item shapes). ``count`` is set only
    for the object shape; ``data`` always keeps the raw value.
    """

    model_config = _MODEL_CONFIG

    data: dict[str, Any] | list[Any]
    count: int | None = None


class MetadataBlockSummary(BaseModel):
    """One entry of the ``/metadatablocks`` list."""

    model_config = _MODEL_CONFIG

    id: int | None = None
    name: SafeStr | None = None
    display_name: str | None = Field(None, alias="displayName")
    display_on_create: bool | None = Field(None, alias="displayOnCreate")


class MetadataFieldType(BaseModel):
    """One field definition of a ``/metadatablocks/{name}`` answer.

    The route spells the human label twice, as ``title`` and as
    ``displayName``; the model keeps both. ``type`` is the storage type
    (``TEXT`` and so on), ``typeClass`` the field class (``primitive``,
    ``compound``, ``controlledVocabulary``).
    """

    model_config = _MODEL_CONFIG

    name: SafeStr | None = None
    display_name: str | None = Field(None, alias="displayName")
    title: str | None = None
    type: str | None = None
    type_class: str | None = Field(None, alias="typeClass")
    watermark: str | None = None
    description: str | None = None
    multiple: bool | None = None
    is_controlled_vocabulary: bool | None = Field(None, alias="isControlledVocabulary")
    is_advanced_search_field: bool | None = Field(
        None, alias="isAdvancedSearchFieldType"
    )
    display_format: str | None = Field(None, alias="displayFormat")
    display_on_create: bool | None = Field(None, alias="displayOnCreate")
    display_order: int | None = Field(None, alias="displayOrder")
    required: bool | None = None


class MetadataBlockDefinition(BaseModel):
    """The full definition of one metadata block.

    ``fields`` maps the ``typeName`` of every field to its
    :class:`MetadataFieldType` definition, as the route answers it.
    """

    model_config = _MODEL_CONFIG

    id: int | None = None
    name: SafeStr | None = None
    display_name: str | None = Field(None, alias="displayName")
    display_on_create: bool | None = Field(None, alias="displayOnCreate")
    fields: dict[str, MetadataFieldType] = {}

    @property
    def field_names(self) -> list[str]:
        """The ``typeName`` values of the block, in answer order."""
        return list(self.fields.keys())


__all__ = [
    "ExportFormatInfo",
    "ExportFormats",
    "MetadataBlockDefinition",
    "MetadataBlockSummary",
    "MetadataFieldType",
    "MetricResponse",
    "ServerInfo",
    "ServerVersion",
]
