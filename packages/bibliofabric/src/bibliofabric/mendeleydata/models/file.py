"""Pydantic models for the file, folder, and version lists of a dataset.

Field names match the wire, which is snake_case already. Every model keeps
undocumented fields through ``extra="allow"`` and treats every value as
optional, because the routes answer different subsets: files embedded in a
dataset carry ``folder_id`` but no ``last_modified_date``, and the files
route answers ``last_modified_date``. Timestamps become ``datetime``.
"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeStr

_ModelConfig = ConfigDict(extra="allow", populate_by_name=True)


class MendeleyDataContentDetails(BaseModel):
    """Storage details of one file.

    ``sha256_hash`` is the hex digest of the content, ``size`` the size in
    bytes, and ``download_url`` and ``view_url`` the public download and
    view routes. ``download_expiry_time`` stays a string because the API
    writes it with nanosecond precision.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    sha256_hash: SafeStr | None = None
    content_type: SafeStr | None = None
    size: int | None = None
    created_date: datetime | None = None
    download_url: SafeStr | None = None
    view_url: SafeStr | None = None
    download_expiry_time: SafeStr | None = None


class MendeleyDataFileMetrics(BaseModel):
    """Download and preview counts of one file."""

    model_config = _ModelConfig

    downloads: int | None = None
    previews: int | None = None


class MendeleyDataFile(BaseModel):
    """One file of a dataset version.

    ``folder_id`` is ``None`` for a file outside every folder; the files
    route lists those under the ``root`` folder id. ``status`` is
    ``COMPLETED`` once the storage finished.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    filename: SafeStr | None = None
    description: SafeStr | None = None
    folder_id: SafeStr | None = None
    content_details: MendeleyDataContentDetails | None = None
    metrics: MendeleyDataFileMetrics | None = None
    size: int | None = None
    last_modified_date: datetime | None = None
    status: SafeStr | None = None

    @property
    def sha256(self) -> str | None:
        """Return the hex SHA-256 of the content, or ``None`` when absent."""
        return self.content_details.sha256_hash if self.content_details else None

    @property
    def download_url(self) -> str | None:
        """Return the public download route of the file, or ``None``."""
        return self.content_details.download_url if self.content_details else None


class MendeleyDataFolder(BaseModel):
    """One folder of a dataset version.

    ``parent_id`` is the id of the folder that holds this one.
    ``created_date`` arrives without a time zone.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    name: SafeStr | None = None
    description: SafeStr | None = None
    parent_id: SafeStr | None = None
    created_date: datetime | None = None


class MendeleyDataVersion(BaseModel):
    """One published version of a dataset.

    ``available`` is ``False`` while a version is withheld. The versions
    route answers ``publish_date`` as a date (``2024-09-24``) and the
    dataset record as a full timestamp; both parse. ``embargo_date`` is set
    when the version was published under an embargo.
    """

    model_config = _ModelConfig

    version: int | None = None
    available: bool | None = None
    publish_date: date | datetime | None = None
    embargo_date: datetime | None = None


__all__ = [
    "MendeleyDataContentDetails",
    "MendeleyDataFile",
    "MendeleyDataFileMetrics",
    "MendeleyDataFolder",
    "MendeleyDataVersion",
]
