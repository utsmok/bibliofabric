"""bibliofabric.softwareheritage: Python interface for the Software Heritage archive API."""

from ._async.client import SoftwareHeritageClient
from ._async.contents import ContentsResource
from ._async.directories import DirectoriesResource
from ._async.extid import ExtidResource
from ._async.forges import ForgeRequestsResource
from ._async.known import KnownResource
from ._async.metadata import MetadataResource
from ._async.origins import OriginsResource
from ._async.provenance import ProvenanceResource
from ._async.releases import ReleasesResource
from ._async.resolve import RawResource, ResolveResource
from ._async.revisions import RevisionsResource
from ._async.saves import SavesResource
from ._async.snapshots import SnapshotsResource
from ._async.stats import StatsResource
from ._async.vault import VaultResource
from ._sync.client import SoftwareHeritageSyncClient
from ._sync.contents import ContentsSyncResource
from ._sync.directories import DirectoriesSyncResource
from ._sync.extid import ExtidSyncResource
from ._sync.forges import ForgeRequestsSyncResource
from ._sync.known import KnownSyncResource
from ._sync.metadata import MetadataSyncResource
from ._sync.origins import OriginsSyncResource
from ._sync.provenance import ProvenanceSyncResource
from ._sync.releases import ReleasesSyncResource
from ._sync.resolve import RawSyncResource, ResolveSyncResource
from ._sync.revisions import RevisionsSyncResource
from ._sync.saves import SavesSyncResource
from ._sync.snapshots import SnapshotsSyncResource
from ._sync.stats import StatsSyncResource
from ._sync.vault import VaultSyncResource
from .config import SoftwareHeritageSettings
from .ids import object_hash, swhid_path
from .models import (
    AddForgeRequest,
    ArchiveStats,
    Authority,
    Branch,
    BulkOriginStatus,
    BulkSaveRequest,
    Citation,
    Content,
    DirectoryEntry,
    Extid,
    Filetype,
    FiletypeTool,
    KnownCheck,
    Language,
    License,
    OriginMetadata,
    OriginSummary,
    OriginVisit,
    Person,
    RawMetadata,
    Release,
    ResolvedSwhid,
    Revision,
    RevisionDirectory,
    RevisionParent,
    SaveRequest,
    Snapshot,
    VaultTask,
)

__all__ = [
    "AddForgeRequest",
    "ArchiveStats",
    "Authority",
    "Branch",
    "BulkOriginStatus",
    "BulkSaveRequest",
    "Citation",
    "Content",
    "ContentsResource",
    "ContentsSyncResource",
    "DirectoriesResource",
    "DirectoriesSyncResource",
    "DirectoryEntry",
    "Extid",
    "ExtidResource",
    "ExtidSyncResource",
    "Filetype",
    "FiletypeTool",
    "ForgeRequestsResource",
    "ForgeRequestsSyncResource",
    "KnownCheck",
    "KnownResource",
    "KnownSyncResource",
    "Language",
    "License",
    "MetadataResource",
    "MetadataSyncResource",
    "OriginMetadata",
    "OriginSummary",
    "OriginVisit",
    "OriginsResource",
    "OriginsSyncResource",
    "Person",
    "ProvenanceResource",
    "ProvenanceSyncResource",
    "RawMetadata",
    "RawResource",
    "RawSyncResource",
    "Release",
    "ReleasesResource",
    "ReleasesSyncResource",
    "ResolveResource",
    "ResolvedSwhid",
    "ResolveSyncResource",
    "Revision",
    "RevisionDirectory",
    "RevisionParent",
    "RevisionsResource",
    "RevisionsSyncResource",
    "SaveRequest",
    "SavesResource",
    "SavesSyncResource",
    "Snapshot",
    "SnapshotsResource",
    "SnapshotsSyncResource",
    "SoftwareHeritageClient",
    "SoftwareHeritageSettings",
    "SoftwareHeritageSyncClient",
    "StatsResource",
    "StatsSyncResource",
    "VaultResource",
    "VaultSyncResource",
    "VaultTask",
    "object_hash",
    "swhid_path",
]
