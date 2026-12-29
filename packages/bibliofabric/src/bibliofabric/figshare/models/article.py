"""Pydantic models for Figshare articles, versions, and files."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .vocabulary import FigshareCategory, FigshareLicense


class FigshareAuthor(BaseModel):
    """One author of an item (``full_name`` plus optional ORCID)."""

    id: int | None = None
    full_name: SafeStr | None = None
    first_name: str | None = None
    last_name: str | None = None
    is_active: bool | None = None
    orcid_id: str | None = None
    url_name: str | None = None

    model_config = ConfigDict(extra="allow")


class FigshareFunding(BaseModel):
    """One funding entry of an item (funder name plus grant code)."""

    id: int | None = None
    title: SafeStr | None = None
    grant_code: SafeStr | None = None
    funder_name: SafeStr | None = None
    funder_id: int | None = None
    is_user_highlighted: bool | None = None
    url: str | None = None

    model_config = ConfigDict(extra="allow")


class FigshareRelatedMaterial(BaseModel):
    """One related material of an item (identifier plus relation)."""

    id: int | None = None
    identifier: SafeStr | None = None
    identifier_type: SafeStr | None = None
    title: SafeStr | None = None
    relation: SafeStr | None = None
    is_linkout: bool | None = None
    link: str | None = None

    model_config = ConfigDict(extra="allow")


class FigshareCustomField(BaseModel):
    """One institutional custom field value attached to an item."""

    name: SafeStr | None = None
    value: Any = None
    field_type: SafeStr | None = None
    is_mandatory: bool | None = None
    order: int | None = None
    settings: dict[str, Any] | None = None

    model_config = ConfigDict(extra="allow")


class FigshareFile(BaseModel):
    """One file of an item; ``download_url`` points at ``ndownloader``."""

    id: int | None = None
    name: SafeStr | None = None
    size: int | None = None
    is_link_only: bool | None = None
    download_url: str | None = None
    supplied_md5: str | None = None
    computed_md5: str | None = None
    mimetype: SafeStr | None = None
    """MIME type as reported upstream; Figshare also answers the literal
    string ``"undefined"`` for files uploaded without a type."""

    model_config = ConfigDict(extra="allow")


class FigshareTimeline(BaseModel):
    """The lifecycle dates of an item, without a timezone offset."""

    posted: datetime | None = None
    revision: datetime | None = None
    firstOnline: datetime | None = None
    publisherAcceptance: datetime | None = None
    publisherPublication: datetime | None = None

    model_config = ConfigDict(extra="allow")


class FigshareEmbargo(BaseModel):
    """The embargo details of an article version."""

    is_embargoed: bool | None = None
    embargo_date: str | None = None
    embargo_type: SafeStr | None = None
    embargo_title: str | None = None
    embargo_reason: str | None = None
    embargo_options: SafeList[SafeStr] = []

    model_config = ConfigDict(extra="allow")


class FigshareConfidentiality(BaseModel):
    """The confidentiality details of an article version."""

    is_confidential: bool | None = None
    reason: str | None = None

    model_config = ConfigDict(extra="allow")


class FigshareArticleVersionRef(BaseModel):
    """One entry of the ``/articles/{id}/versions`` listing."""

    version: int | None = None
    url: str | None = None

    model_config = ConfigDict(extra="allow")


class FigshareArticle(BaseModel):
    """One Figshare item (article, dataset, figure, ...).

    The list and search routes answer the slim shape (``id`` through
    ``group_id``); ``/articles/{id}`` and the version detail route fill the
    rest. Fields added upstream are kept through ``extra="allow"``.
    """

    id: int | None = None
    uuid: str | None = None
    """The item's UUID. 4TU.ResearchData addresses items by it and answers ``None`` for ``id``."""
    title: SafeStr | None = None
    doi: str | None = None
    handle: str | None = None
    url: str | None = None
    url_public_html: str | None = None
    url_public_api: str | None = None
    url_private_html: str | None = None
    url_private_api: str | None = None
    timeline: FigshareTimeline | None = None
    thumb: str | None = None
    defined_type: int | None = None
    defined_type_name: SafeStr | None = None
    resource_doi: str | None = None
    resource_title: SafeStr | None = None
    created_date: datetime | None = None
    modified_date: datetime | None = None
    published_date: datetime | None = None
    group_id: int | None = None
    project_id: int | None = None
    """Present on search results only; the item's project when it has one."""
    figshare_url: str | None = None
    description: str | None = None
    citation: str | None = None
    license: FigshareLicense | None = None
    """The license of this item (``CC BY 4.0``, ``CC0``, ...)."""
    authors: SafeList[FigshareAuthor] = []
    keywords: SafeList[SafeStr] = []
    tags: SafeList[SafeStr] = []
    categories: SafeList[FigshareCategory] = []
    references: SafeList[SafeStr] = []
    related_materials: SafeList[FigshareRelatedMaterial] = []
    funding: SafeList[FigshareFunding | str] = []
    """Funder entries; Figshare also answers plain strings like
    ``"Funder, Grant #123"``."""
    funding_list: SafeList[FigshareFunding | str] = []
    custom_fields: SafeList[FigshareCustomField] = []
    files: SafeList[FigshareFile] = []
    size: int | None = None
    status: SafeStr | None = None
    is_public: bool | None = None
    is_confidential: bool | None = None
    is_embargoed: bool | None = None
    is_metadata_record: bool | None = None
    has_linked_file: bool | None = None
    download_disabled: bool | None = None
    confidential_reason: str | None = None
    embargo_date: str | None = None
    embargo_type: SafeStr | None = None
    embargo_title: str | None = None
    embargo_reason: str | None = None
    embargo_options: SafeList[SafeStr] = []
    metadata_reason: str | None = None
    folder_structure: Any = None
    """A path string on most items; a dict on items without folders."""
    version: int | None = None
    """Present on version detail answers."""

    model_config = ConfigDict(extra="allow")


__all__ = [
    "FigshareArticle",
    "FigshareArticleVersionRef",
    "FigshareAuthor",
    "FigshareConfidentiality",
    "FigshareCustomField",
    "FigshareEmbargo",
    "FigshareFile",
    "FigshareFunding",
    "FigshareRelatedMaterial",
    "FigshareTimeline",
]
