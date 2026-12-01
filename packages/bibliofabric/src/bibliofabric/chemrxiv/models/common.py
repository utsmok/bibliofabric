"""Pydantic models shared by ChemRxiv item records."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr


class Thumbnail(BaseModel):
    """One image rendition of an item asset."""

    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Asset(BaseModel):
    """The main file of an item, usually the PDF of the preprint.

    The ``original`` thumbnail carries the download URL of the full file.
    URLs recorded against older items can point at retired storage; the
    ChemRxiv site serves every item's PDF under
    ``https://chemrxiv.org/doi/pdf/{doi}``.
    """

    id: SafeStr | None = None
    mimeType: SafeStr | None = None
    fileName: SafeStr | None = None
    fileSizeBytes: int | None = None
    smallThumbnail: Thumbnail | None = None
    mediumThumbnail: Thumbnail | None = None
    largeThumbnail: Thumbnail | None = None
    original: Thumbnail | None = None

    model_config = ConfigDict(extra="allow")


class Vor(BaseModel):
    """The version-of-record link of an item, when one exists."""

    vorDoi: SafeStr | None = None
    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class ContentType(BaseModel):
    """The posting kind of an item, usually ``Working Paper``."""

    id: SafeStr | None = None
    name: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Institution(BaseModel):
    """One affiliation of an author."""

    name: SafeStr | None = None
    country: SafeStr | None = None
    rorId: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Author(BaseModel):
    """One author of an item or of a comment."""

    orcid: SafeStr | None = None
    title: SafeStr | None = None
    firstName: SafeStr | None = None
    lastName: SafeStr | None = None
    institutions: SafeList[Institution] = []
    displayOrder: int | None = None

    model_config = ConfigDict(extra="allow")


class Funder(BaseModel):
    """One funding declaration of an item."""

    funderId: SafeStr | None = None
    name: SafeStr | None = None
    grantNumber: SafeStr | None = None
    url: SafeStr | None = None
    title: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class WebLink(BaseModel):
    """One external link of an item."""

    title: SafeStr | None = None
    description: SafeStr | None = None
    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class LicenseRef(BaseModel):
    """The license of one item.

    ChemRxiv items carry a Creative Commons license, usually CC BY 4.0; the
    metadata itself is CC0.
    """

    id: SafeStr | None = None
    name: SafeStr | None = None
    description: SafeStr | None = None
    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class VersionRef(BaseModel):
    """One entry of an item's version history.

    ``itemId`` is the id under which that version answers on the
    ``/items/{itemId}`` route; every version is a full item record.
    """

    version: SafeStr | None = None
    itemId: SafeStr | None = None
    legacyId: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Metric(BaseModel):
    """One usage figure of an item (abstract views, citations, downloads)."""

    description: SafeStr | None = None
    value: int | None = None

    model_config = ConfigDict(extra="allow")


class BannerAsset(BaseModel):
    """The banner image of an event."""

    id: SafeStr | None = None
    mimeType: SafeStr | None = None
    fileName: SafeStr | None = None
    fileSizeBytes: int | None = None
    smallThumbnail: Thumbnail | None = None
    mediumThumbnail: Thumbnail | None = None
    largeThumbnail: Thumbnail | None = None
    original: Thumbnail | None = None

    model_config = ConfigDict(extra="allow")


class Sponsor(BaseModel):
    """One sponsor of an event."""

    id: SafeStr | None = None
    text: SafeStr | None = None
    url: SafeStr | None = None
    asset: Asset | None = None

    model_config = ConfigDict(extra="allow")


class EventGroup(BaseModel):
    """The group that hosts an event."""

    id: SafeStr | None = None
    name: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Event(BaseModel):
    """The workshop or conference an item was posted for."""

    id: SafeStr | None = None
    eventGroup: EventGroup | None = None
    title: SafeStr | None = None
    description: SafeStr | None = None
    location: SafeStr | None = None
    startDate: SafeStr | None = None
    endDate: SafeStr | None = None
    createdAt: SafeStr | None = None
    updatedAt: SafeStr | None = None
    bannerAsset: BannerAsset | None = None
    sponsors: SafeList[Sponsor] = []
    url: SafeStr | None = None
    status: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class CommentReply(BaseModel):
    """One reply to a comment on an item."""

    id: SafeStr | None = None
    author: Author | None = None
    createdAt: SafeStr | None = None
    number: int | None = None
    content: SafeStr | None = None
    status: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Comment(CommentReply):
    """One comment thread on an item."""

    replies: SafeList[CommentReply] = []

    model_config = ConfigDict(extra="allow")


class SuppItem(BaseModel):
    """One supplementary file of an item."""

    id: SafeStr | None = None
    title: SafeStr | None = None
    description: SafeStr | None = None
    asset: Asset | None = None

    model_config = ConfigDict(extra="allow")


__all__ = [
    "Asset",
    "Author",
    "BannerAsset",
    "Comment",
    "CommentReply",
    "ContentType",
    "Event",
    "EventGroup",
    "Funder",
    "Institution",
    "LicenseRef",
    "Metric",
    "Sponsor",
    "SuppItem",
    "Thumbnail",
    "VersionRef",
    "Vor",
    "WebLink",
]
