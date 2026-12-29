"""Pydantic models for fatcat file records."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .release import Release

#: ``rel`` values of a file URL that point at the Wayback Machine.
CAPTURE_RELS = frozenset({"webarchive", "wayback"})


class FileUrl(BaseModel):
    """One location of a file.

    ``rel`` is ``webarchive`` or ``wayback`` for a Wayback Machine capture,
    ``web`` for the original location, and ``publisher`` for a publisher
    link. Capture URLs of newer imports carry the raw ``id_`` modifier.
    """

    file_id: SafeStr | None = None
    rel: SafeStr | None = None
    url: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class File(BaseModel):
    """A fatcat file: one document that a set of releases share.

    ``releases`` embeds the full release records; ``urls`` lists where the
    file was seen. The checksums are lower-case hex digests.
    """

    id: SafeStr | None = None
    created: datetime | None = None
    updated: datetime | None = None
    extra: dict[str, Any] | None = None
    source: SafeStr | None = None
    hidden_reason: SafeStr | None = None
    hidden_when: datetime | None = None
    size_bytes: int | None = None
    sha1: SafeStr | None = None
    sha256: SafeStr | None = None
    md5: SafeStr | None = None
    mimetype: SafeStr | None = None
    releases: SafeList[Release] = []
    urls: SafeList[FileUrl] = []

    model_config = ConfigDict(extra="allow")

    @property
    def capture_urls(self) -> list[str]:
        """The Wayback Machine capture URLs among ``urls``, in the order of the record."""
        return [
            location.url
            for location in self.urls
            if location.rel in CAPTURE_RELS and location.url
        ]
