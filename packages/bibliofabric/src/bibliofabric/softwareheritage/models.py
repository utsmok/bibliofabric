"""Pydantic models for Software Heritage archive records.

Every model allows extra fields (the API adds convenience links and context
keys to many records) and declares its fields optional, because the API omits
keys instead of sending nulls.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator

__all__ = [
    "AddForgeRequest",
    "ArchiveStats",
    "Authority",
    "Branch",
    "BulkOriginStatus",
    "BulkSaveRequest",
    "Citation",
    "Content",
    "DirectoryEntry",
    "Extid",
    "Filetype",
    "FiletypeTool",
    "KnownCheck",
    "Language",
    "License",
    "OriginMetadata",
    "OriginSummary",
    "OriginVisit",
    "Person",
    "Release",
    "ResolvedSwhid",
    "RawMetadata",
    "Revision",
    "RevisionDirectory",
    "RevisionParent",
    "SaveRequest",
    "Snapshot",
    "VaultTask",
]


class _SwhModel(BaseModel):
    """Base model: the API serves extra keys and omits absent ones."""

    model_config = ConfigDict(extra="allow")


class Person(_SwhModel):
    """Author or committer of a revision or release."""

    fullname: str | None = None
    name: str | None = None
    email: str | None = None


class RevisionParent(_SwhModel):
    """One parent revision of a revision.

    The API serves a parent as a bare identifier string on some routes and as
    an object on others; the bare form is wrapped here.
    """

    id: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _wrap_bare_id(cls, value: Any) -> Any:
        if isinstance(value, str):
            return {"id": value}
        return value


class OriginSummary(_SwhModel):
    """One row of an origin search or of the ``/origins/`` listing."""

    id: int | None = None
    url: str | None = None
    visit_types: list[str] | None = None
    has_visits: bool | None = None
    nb_visits: int | None = None
    last_visit_date: datetime | None = None
    last_eventful_visit_date: datetime | None = None
    snapshot_id: str | None = None
    origin_visits_url: str | None = None
    metadata_authorities_url: str | None = None


class OriginVisit(_SwhModel):
    """One visit of a software origin."""

    origin: str | None = None
    visit: int | None = None
    date: datetime | None = None
    formatted_date: str | None = None
    status: str | None = None
    type: str | None = None
    snapshot: str | None = None
    metadata: dict[str, Any] | None = None
    id: int | None = None
    origin_url: str | None = None
    snapshot_url: str | None = None
    origin_visit_url: str | None = None


class Branch(_SwhModel):
    """One branch of a snapshot; ``name`` is set on walked branches."""

    name: str | None = None
    target: str | None = None
    target_type: str | None = None


class Snapshot(_SwhModel):
    """A snapshot: named branches pointing into the archive DAG."""

    id: str | None = None
    branches: dict[str, Branch] = {}
    next_branch: str | None = None


class Revision(_SwhModel):
    """A revision (commit) of the archive DAG."""

    id: str | None = None
    directory: str | None = None
    committer_date: datetime | None = None
    date: datetime | None = None
    message: str | None = None
    author: Person | None = None
    committer: Person | None = None
    parents: list[RevisionParent] = []
    type: str | None = None
    merge: bool | None = None
    metadata: dict[str, Any] | None = None
    extra_headers: list[list[Any]] | None = None
    directory_url: str | None = None


class Release(_SwhModel):
    """A release (tag) of the archive DAG."""

    id: str | None = None
    name: str | None = None
    message: str | None = None
    date: datetime | None = None
    author: Person | None = None
    target: str | None = None
    target_type: str | None = None
    target_url: str | None = None


class DirectoryEntry(_SwhModel):
    """One entry of a directory, or the entry a path resolves to."""

    dir_id: str | None = None
    length: int | None = None
    name: str | None = None
    perms: int | None = None
    target: str | None = None
    target_url: str | None = None
    type: str | None = None
    checksums: dict[str, str] | None = None


class RevisionDirectory(_SwhModel):
    """The root directory of a revision as served by the revision directory route."""

    content: list[DirectoryEntry] = []
    path: str | None = None
    revision: str | None = None
    type: str | None = None


class Content(_SwhModel):
    """A content (blob) object with its checksums."""

    checksums: dict[str, str] | None = None
    length: int | None = None
    status: str | None = None
    perms: int | None = None
    swhid: str | None = None
    data_url: str | None = None
    filetype_url: str | None = None
    language_url: str | None = None
    license_url: str | None = None


class FiletypeTool(_SwhModel):
    """The tool that detected a content facet."""

    name: str | None = None
    version: str | None = None
    configuration: dict[str, Any] | None = None


class Filetype(_SwhModel):
    """The detected MIME type of a content object."""

    tool: FiletypeTool | None = None
    id: str | None = None
    mimetype: str | None = None
    encoding: str | None = None
    content_url: str | None = None


class Language(_SwhModel):
    """The detected programming language of a content object."""

    language: str | None = None


class License(_SwhModel):
    """The detected license of a content object."""

    licenses: list[str] | None = None


class Extid(_SwhModel):
    """An external identifier and the archived object it targets."""

    extid_type: str | None = None
    extid: str | None = None
    extid_version: int | None = None
    target: str | None = None
    target_url: str | None = None


class KnownCheck(_SwhModel):
    """The answer of the ``/known/`` existence check for one SWHID."""

    known: bool


class ResolvedSwhid(_SwhModel):
    """The answer of the ``/resolve/`` route for one SWHID."""

    namespace: str | None = None
    scheme_version: int | None = None
    object_id: str | None = None
    object_type: str | None = None
    browse_url: str | None = None
    metadata: dict[str, Any] | None = None


class Authority(_SwhModel):
    """A provider of raw extrinsic metadata."""

    type: str | None = None
    url: str | None = None
    metadata_list_url: str | None = None


class RawMetadata(_SwhModel):
    """One raw extrinsic metadata object of a target."""

    target: str | None = None
    discovery_date: datetime | None = None
    authority: Authority | None = None
    fetcher: dict[str, Any] | None = None
    format: str | None = None
    metadata_url: str | None = None
    origin: str | None = None
    visit: int | None = None
    snapshot: str | None = None
    release: str | None = None
    revision: str | None = None
    path: str | None = None
    directory: str | None = None


class OriginMetadata(_SwhModel):
    """The intrinsic or extrinsic CodeMeta metadata of an origin.

    The field set depends on what the fetcher deposited, so the model keeps
    the common CodeMeta keys and lets the rest pass through under ``model_extra``.
    """

    name: str | None = None
    url: str | None = None
    description: str | None = None
    date_created: datetime | None = None
    date_modified: datetime | None = None
    license: str | list[str] | None = None
    identifier: str | list[str] | None = None
    keywords: list[str] | None = None


class Citation(_SwhModel):
    """A formatted software citation."""

    format: str | None = None
    content: str | None = None
    source_swhid: str | None = None
    source_url: str | None = None


class VaultTask(_SwhModel):
    """The cooking status of one vault bundle."""

    swhid: str | None = None
    id: int | None = None
    status: str | None = None
    progress_message: str | None = None
    fetch_url: str | None = None
    email: str | None = None


class SaveRequest(_SwhModel):
    """One save request for a software origin."""

    id: int | None = None
    request_url: str | None = None
    origin_url: str | None = None
    visit_type: str | None = None
    save_request_date: datetime | None = None
    save_request_status: str | None = None
    save_task_status: str | None = None
    visit_date: datetime | None = None
    visit_status: str | None = None
    note: str | None = None
    snapshot_swhid: str | None = None
    snapshot_url: str | None = None
    from_webhook: bool | None = None
    webhook_origin: str | None = None


class BulkSaveRequest(_SwhModel):
    """One submitted save bulk request (summary row)."""

    request_id: str | None = None
    request_date: datetime | None = None
    request_info_url: str | None = None


class BulkOriginStatus(_SwhModel):
    """The loading status of one origin submitted through a save bulk request."""

    origin_url: str | None = None
    visit_type: str | None = None
    status: str | None = None
    last_scheduling_date: datetime | None = None
    last_visit_date: datetime | None = None
    last_visit_status: str | None = None
    last_snapshot_swhid: str | None = None
    rejection_reason: str | None = None
    browse_url: str | None = None


class AddForgeRequest(_SwhModel):
    """One add-forge-now request."""

    id: int | None = None
    request_url: str | None = None
    forge_url: str | None = None
    forge_type: str | None = None
    status: str | None = None
    submission_date: datetime | None = None
    last_modified_date: datetime | None = None
    note: str | None = None


class ArchiveStats(_SwhModel):
    """Archive-wide counters as served by ``/stat/counters/``.

    The counter set grows over time; declared keys cover the counters seen on
    the production archive and the rest pass through under ``model_extra``.
    """

    origin: int | None = None
    revision: int | None = None
    content: int | None = None
    directory: int | None = None
    release: int | None = None
    person: int | None = None
    snapshot: int | None = None
    skipped_content: int | None = None
    origin_visit: int | None = None
