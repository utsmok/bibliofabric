"""Pydantic models of the DSpace 7 REST API: items, bundles, and files.

Every model keeps the keys it does not name in ``model_extra``, and every
field is optional because the REST API answers ``null`` for absent values.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr


class DspaceLink(BaseModel):
    """One HAL link: ``href`` and the ``templated`` flag when it is set."""

    href: SafeStr | None = None
    templated: bool | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class DspaceMetadataValue(BaseModel):
    """One value of a metadata field, as the REST API lists it."""

    value: SafeStr | None = None
    language: SafeStr | None = None
    authority: SafeStr | None = None
    confidence: int | None = None
    place: int | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class DspaceChecksum(BaseModel):
    """The checksum the repository computed for a file when it was stored."""

    value: SafeStr | None = None
    algorithm: SafeStr | None = Field(default=None, alias="checkSumAlgorithm")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class DspaceItem(BaseModel):
    """An item of a DSpace 7 installation.

    ``uuid`` addresses the item on the ``core/items`` route, ``handle`` is
    its persistent identifier, and ``metadata`` maps each field
    (``dc.title``) to its values. ``links`` holds the HAL ``_links``: the
    route of its ``bundles``, its ``thumbnail``, and more.
    """

    uuid: SafeStr | None = None
    name: SafeStr | None = None
    handle: SafeStr | None = None
    type: SafeStr | None = None
    entity_type: SafeStr | None = Field(default=None, alias="entityType")
    in_archive: bool | None = Field(default=None, alias="inArchive")
    withdrawn: bool | None = None
    discoverable: bool | None = None
    last_modified: datetime | None = Field(default=None, alias="lastModified")
    metadata: dict[str, SafeList[DspaceMetadataValue]] = Field(default_factory=dict)
    links: dict[str, DspaceLink] = Field(default_factory=dict, alias="_links")

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    def values(self, field: str) -> list[str]:
        """Return the values of the metadata ``field``, in place order."""
        return [
            value.value
            for value in sorted(self.metadata.get(field, []), key=_place)
            if value.value is not None
        ]

    @property
    def bundles_url(self) -> str | None:
        """The listing of the item's bundles, or ``None`` when absent."""
        link = self.links.get("bundles")
        return link.href if link else None


def _place(value: DspaceMetadataValue) -> int:
    """Sort key for metadata values; a value without ``place`` comes last."""
    return value.place if value.place is not None else 10**9


class DspaceBundle(BaseModel):
    """A bundle of an item: ``ORIGINAL`` holds the deposited files,
    ``THUMBNAIL`` the preview image, ``TEXT`` the extracted text."""

    uuid: SafeStr | None = None
    name: SafeStr | None = None
    handle: SafeStr | None = None
    type: SafeStr | None = None
    metadata: dict[str, SafeList[DspaceMetadataValue]] = Field(default_factory=dict)
    links: dict[str, DspaceLink] = Field(default_factory=dict, alias="_links")

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def bitstreams_url(self) -> str | None:
        """The listing of the bundle's files, or ``None`` when absent."""
        link = self.links.get("bitstreams")
        return link.href if link else None


class DspaceFile(BaseModel):
    """A bitstream of a bundle, the REST API's name for one stored file.

    ``size_bytes`` and ``checksum`` describe the file as the repository
    stored it. ``content_url`` streams the bytes; the route answers a
    redirect to the installation's file store.
    """

    uuid: SafeStr | None = None
    name: SafeStr | None = None
    bundle_name: SafeStr | None = Field(default=None, alias="bundleName")
    size_bytes: int | None = Field(default=None, alias="sizeBytes")
    checksum: DspaceChecksum | None = Field(default=None, alias="checkSum")
    sequence_id: int | None = Field(default=None, alias="sequenceId")
    type: SafeStr | None = None
    metadata: dict[str, SafeList[DspaceMetadataValue]] = Field(default_factory=dict)
    links: dict[str, DspaceLink] = Field(default_factory=dict, alias="_links")

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def content_url(self) -> str | None:
        """The route that streams the file, or ``None`` when absent."""
        link = self.links.get("content")
        return link.href if link else None


class _HalPage(BaseModel):
    """One page of a REST listing.

    The records sit in ``embedded`` under the name of the relation
    (``bundles``, ``bitstreams``) as raw objects; the caller validates them
    against their model. ``page`` holds ``number``, ``size``, ``totalPages``,
    and ``totalElements``. A page that is not the last one carries a
    ``next`` link whose ``href`` is the next page's URL.
    """

    embedded: dict[str, list[dict[str, Any]]] = Field(
        default_factory=dict, alias="_embedded"
    )
    links: dict[str, DspaceLink] = Field(default_factory=dict, alias="_links")
    page: dict[str, Any] | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def next_href(self) -> str | None:
        """The URL of the next page, or ``None`` on the last page."""
        link = self.links.get("next")
        return link.href if link else None


__all__ = [
    "DspaceBundle",
    "DspaceChecksum",
    "DspaceFile",
    "DspaceItem",
    "DspaceLink",
    "DspaceMetadataValue",
    "_HalPage",
]
