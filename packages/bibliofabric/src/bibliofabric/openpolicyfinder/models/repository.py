"""Repository records (``item-type=repository``), the OpenDOAR directory."""

from typing import Any

from pydantic import Field

from bibliofabric import SafeList, SafeStr

from .common import (
    DataArchivingPolicy,
    NameEntry,
    SystemMetadata,
    _Record,
)


class SoftwareInfo(_Record):
    """The ``software`` section of a repository."""

    name: SafeStr | None = None
    version: SafeStr | None = None
    notes: SafeStr | None = None


class Organisation(_Record):
    """The ``organisation`` section of a repository."""

    name: SafeList[NameEntry] = []
    url: SafeStr | None = None
    country: SafeStr | None = None


class Repository(_Record):
    """A repository record of ``item-type=repository``.

    The ``policies`` section carries free-form objects that the source
    documents as under review, so it stays raw.
    """

    id: int | None = None
    system_metadata: SystemMetadata | None = None
    name: SafeList[NameEntry] = []
    entity_type: SafeStr | None = Field(None, alias="type")
    notes: SafeStr | None = None
    url: SafeStr | None = None
    oai_url: SafeStr | None = None
    software: SoftwareInfo | None = None
    content_types: SafeList[SafeStr] = []
    content_subjects: SafeList[SafeStr] = []
    organisation: Organisation | None = None
    policies: SafeList[dict[str, Any]] | None = None
    open_access_data_archiving_policy: DataArchivingPolicy | None = None


__all__ = ["Organisation", "Repository", "SoftwareInfo"]
