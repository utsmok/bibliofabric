"""Typed Python client for the NCBI E-utilities (PubMed)."""

from . import export as _export  # registers as_record adapters
from ._async.client import PubmedClient
from ._async.info import InfoResource
from ._async.links import LinksResource
from ._async.records import RecordsResource
from ._async.search import IdsResource
from ._async.summaries import SummariesResource
from ._sync.client import PubmedSyncClient
from ._sync.info import InfoSyncResource
from ._sync.links import LinksSyncResource
from ._sync.records import RecordsSyncResource
from ._sync.search import IdsSyncResource
from ._sync.summaries import SummariesSyncResource
from .config import PubmedSettings
from .models import (
    AbstractSection,
    Article,
    ArticleDate,
    ArticleId,
    ArticleIdRef,
    Author,
    AuthorIdentifier,
    Chemical,
    DbField,
    DbInfo,
    DbLink,
    ELocationId,
    Grant,
    IdUrlSet,
    Journal,
    JournalIssue,
    LinkProvider,
    LinkSet,
    LinkSetDb,
    LinkUrl,
    MedlineCitation,
    MeshDescriptor,
    MeshHeading,
    PubDate,
    PubmedArticle,
    PubmedData,
    PubStatusDate,
    PubStatusDateRef,
    Reference,
    Summary,
    SummaryAuthor,
    SummaryReference,
    Uid,
)

__all__ = [
    "AbstractSection",
    "Article",
    "ArticleDate",
    "ArticleId",
    "ArticleIdRef",
    "Author",
    "AuthorIdentifier",
    "Chemical",
    "DbField",
    "DbInfo",
    "DbLink",
    "ELocationId",
    "Grant",
    "IdUrlSet",
    "IdsResource",
    "IdsSyncResource",
    "InfoResource",
    "InfoSyncResource",
    "Journal",
    "JournalIssue",
    "LinkProvider",
    "LinkSet",
    "LinkSetDb",
    "LinkUrl",
    "LinksResource",
    "LinksSyncResource",
    "MedlineCitation",
    "MeshDescriptor",
    "MeshHeading",
    "PubDate",
    "PubStatusDate",
    "PubStatusDateRef",
    "PubmedArticle",
    "PubmedClient",
    "PubmedData",
    "PubmedSettings",
    "PubmedSyncClient",
    "RecordsResource",
    "RecordsSyncResource",
    "Reference",
    "SummariesResource",
    "SummariesSyncResource",
    "Summary",
    "SummaryAuthor",
    "SummaryReference",
    "Uid",
]
