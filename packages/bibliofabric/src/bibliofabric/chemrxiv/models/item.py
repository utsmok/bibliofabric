"""Pydantic models for ChemRxiv items and the taxonomy routes."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .common import (
    Asset,
    Author,
    Comment,
    ContentType,
    Event,
    Funder,
    LicenseRef,
    Metric,
    SuppItem,
    VersionRef,
    Vor,
    WebLink,
)


class Category(BaseModel):
    """One subject category from the ``/categories`` route or an item record.

    The route answers ``count`` (published preprints in the category) and
    ``parentId``; the categories inside an item record carry only ``id``,
    ``name``, and ``description``.
    """

    id: SafeStr | None = None
    name: SafeStr | None = None
    description: SafeStr | None = None
    count: int | None = None
    parentId: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Subject(BaseModel):
    """One top-level subject from the ``/subjects`` route or an item record.

    Items carry their subject as an object; the route answers the same shape
    plus a ``count`` of published preprints.
    """

    id: SafeStr | None = None
    name: SafeStr | None = None
    description: SafeStr | None = None
    count: int | None = None

    model_config = ConfigDict(extra="allow")


class License(BaseModel):
    """One license from the ``/licenses`` route."""

    id: SafeStr | None = None
    name: SafeStr | None = None
    label: SafeStr | None = None
    description: SafeStr | None = None
    tooltip: SafeStr | None = None
    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Item(BaseModel):
    """One ChemRxiv preprint, or one version of one.

    The search hits, the ``/items/{itemId}`` route, and the DOI route all
    answer this schema. ``versionRefs`` carries the version history: one
    entry per posted version, each naming the ``itemId`` under which that
    version answers on the ``/items/{itemId}`` route. ``isLatestVersion``
    says whether this record is the newest one.
    """

    id: SafeStr | None = None
    doi: SafeStr | None = None
    vor: Vor | None = None
    title: SafeStr | None = None
    abstract: SafeStr | None = None
    contentType: ContentType | None = None
    categories: SafeList[Category] = []
    subject: Subject | None = None
    event: Event | None = None
    status: SafeStr | None = None
    statusDate: datetime | None = None
    funders: SafeList[Funder] = []
    authors: SafeList[Author] = []
    metrics: SafeList[Metric] = []
    version: SafeStr | None = None
    versionRefs: SafeList[VersionRef] = []
    submittedDate: datetime | None = None
    publishedDate: datetime | None = None
    approvedDate: datetime | None = None
    keywords: SafeList[SafeStr] = []
    hasCompetingInterests: bool | None = None
    competingInterestsDeclaration: SafeStr | None = None
    gainedEthicsApproval: SafeStr | None = None
    suppItems: SafeList[SuppItem] = []
    asset: Asset | None = None
    license: LicenseRef | None = None
    webLinks: SafeList[WebLink] = []
    origin: SafeStr | None = None
    termsAcceptance: bool | None = None
    versionNote: SafeStr | None = None
    latestComments: SafeList[Comment] = []
    commentsCount: int | None = None
    isLatestVersion: bool | None = None
    legacyId: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


__all__ = ["Category", "Item", "License", "Subject"]
