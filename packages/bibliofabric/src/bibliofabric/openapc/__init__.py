"""bibliofabric.openapc: the OpenAPC release archive on Zenodo."""

from ._async.client import OpenapcClient
from ._async.files import FilesResource
from ._async.releases import ReleasesResource
from ._sync.client import OpenapcSyncClient
from ._sync.files import FilesSyncResource
from ._sync.releases import ReleasesSyncResource
from .archive import ReleaseArchive
from .config import DEFAULT_CONCEPT_ID, OpenapcSettings
from .dialect import DATA_DIR, RELEASE_FILES
from .models import OpenapcRelease, OpenapcReleaseFile

__all__ = [
    "DATA_DIR",
    "DEFAULT_CONCEPT_ID",
    "FilesResource",
    "FilesSyncResource",
    "OpenapcClient",
    "OpenapcRelease",
    "OpenapcReleaseFile",
    "OpenapcSettings",
    "OpenapcSyncClient",
    "RELEASE_FILES",
    "ReleaseArchive",
    "ReleasesResource",
    "ReleasesSyncResource",
]
