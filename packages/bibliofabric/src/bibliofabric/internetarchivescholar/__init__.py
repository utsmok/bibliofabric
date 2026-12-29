"""bibliofabric.internetarchivescholar: Python interface for Internet Archive Scholar."""

from ._async.client import InternetArchiveScholarClient
from ._async.resources.containers import ContainersResource
from ._async.resources.creators import CreatorsResource
from ._async.resources.files import FilesResource
from ._async.resources.releases import ReleasesResource
from ._async.resources.works import WorksResource
from ._sync.client import InternetArchiveScholarSyncClient
from ._sync.resources.containers import ContainersSyncResource
from ._sync.resources.creators import CreatorsSyncResource
from ._sync.resources.files import FilesSyncResource
from ._sync.resources.releases import ReleasesSyncResource
from ._sync.resources.works import WorksSyncResource
from .config import InternetArchiveScholarSettings
from .dialect import (
    API_PATH,
    INTERNET_ARCHIVE_SCHOLAR_BASE_URL,
    WEB_ARCHIVE_HOST,
)
from .exceptions import NoFulltextError, ReleaseNotFoundError
from .ids import legacy_ident
from .models import (
    Container,
    Creator,
    File,
    FulltextCapture,
    Release,
    ReleaseContrib,
    Work,
)
from .wayback import capture_time, parse_capture, raw_capture_url

__all__ = [
    "API_PATH",
    "Container",
    "ContainersResource",
    "ContainersSyncResource",
    "Creator",
    "CreatorsResource",
    "CreatorsSyncResource",
    "File",
    "FilesResource",
    "FilesSyncResource",
    "FulltextCapture",
    "INTERNET_ARCHIVE_SCHOLAR_BASE_URL",
    "InternetArchiveScholarClient",
    "InternetArchiveScholarSettings",
    "InternetArchiveScholarSyncClient",
    "NoFulltextError",
    "Release",
    "ReleaseContrib",
    "ReleasesResource",
    "ReleasesSyncResource",
    "ReleaseNotFoundError",
    "WEB_ARCHIVE_HOST",
    "Work",
    "WorksResource",
    "WorksSyncResource",
    "capture_time",
    "legacy_ident",
    "parse_capture",
    "raw_capture_url",
]
