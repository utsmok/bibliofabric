"""Pydantic models for Figshare collections and projects."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .article import FigshareCustomField, FigshareFunding, FigshareRelatedMaterial
from .vocabulary import FigshareCategory, FigshareLicense


class FigshareCollectionVersionRef(BaseModel):
    """One entry of the ``/collections/{id}/versions`` listing."""

    version: int | None = None
    url: str | None = None
    funding: SafeList[FigshareFunding | str] = []

    model_config = ConfigDict(extra="allow")


class FigshareCollection(BaseModel):
    """One Figshare collection.

    The list and search routes answer the slim shape (``id`` through
    ``timeline``); ``/collections/{id}`` and the version detail route fill
    the rest. Fields added upstream are kept through ``extra="allow"``.
    """

    id: int | None = None
    uuid: str | None = None
    """The collection's UUID. 4TU.ResearchData addresses collections by it and answers ``None`` for ``id``."""
    title: SafeStr | None = None
    doi: str | None = None
    handle: str | None = None
    url: str | None = None
    published_date: datetime | None = None
    timeline: dict | None = None
    version: int | None = None
    description: str | None = None
    citation: str | None = None
    authors: SafeList[dict] = []
    keywords: SafeList[SafeStr] = []
    tags: SafeList[SafeStr] = []
    categories: SafeList[FigshareCategory] = []
    references: SafeList[SafeStr] = []
    related_materials: SafeList[FigshareRelatedMaterial] = []
    funding: SafeList[FigshareFunding | str] = []
    funding_list: SafeList[FigshareFunding | str] = []
    custom_fields: SafeList[FigshareCustomField] = []
    license: FigshareLicense | None = None
    public: bool | None = None
    group_id: int | None = None
    institution_id: int | None = None
    group_resource_id: str | None = None
    resource_id: str | None = None
    resource_doi: str | None = None
    resource_title: SafeStr | None = None
    resource_link: str | None = None
    resource_version: int | None = None
    articles_count: int | None = None
    modified_date: datetime | None = None
    created_date: datetime | None = None

    model_config = ConfigDict(extra="allow")


class FigshareCollaborator(BaseModel):
    """One collaborator of a project (``user_id`` plus role)."""

    user_id: int | None = None
    name: SafeStr | None = None
    role_name: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class FigshareProject(BaseModel):
    """One Figshare project."""

    id: int | None = None
    title: SafeStr | None = None
    url: str | None = None
    created_date: datetime | None = None
    modified_date: datetime | None = None
    published_date: datetime | None = None
    description: str | None = None
    figshare_url: str | None = None
    collaborators: SafeList[FigshareCollaborator] = []
    funding: Any = None
    """``null`` on most projects; a funding list where present."""
    funding_list: SafeList[FigshareFunding | str] = []
    custom_fields: SafeList[FigshareCustomField] = []
    license: FigshareLicense | None = None

    model_config = ConfigDict(extra="allow")


__all__ = [
    "FigshareCollection",
    "FigshareCollectionVersionRef",
    "FigshareCollaborator",
    "FigshareProject",
]
