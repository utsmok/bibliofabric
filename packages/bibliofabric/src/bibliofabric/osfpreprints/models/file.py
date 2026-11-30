"""Pydantic models for OSF file records.

Two shapes travel as type ``files``: the storage root folders of route
``/preprints/{id}/files/`` carry a short attribute set, and the file records
of route ``/preprints/{id}/files/osfstorage/`` carry the full set. Both
validate against :class:`OsfFile`.
"""

from datetime import datetime
from typing import Any

from pydantic import Field

from bibliofabric import SafeList, SafeStr

from .common import OsfResource


class OsfFile(OsfResource):
    """One OSF file or storage folder record.

    Folder records carry ``kind="folder"`` with ``node``, ``preprint``, and
    ``provider`` naming the owner; file records carry ``kind="file"`` with
    ``size``, ``guid``, and ``current_version``.
    """

    kind: SafeStr | None = None
    name: SafeStr | None = None
    path: SafeStr | None = None
    provider: SafeStr | None = None
    node: SafeStr | None = None
    preprint: SafeStr | None = None
    size: int | None = None
    guid: SafeStr | None = None
    current_version: int | None = Field(None, alias="current_version")
    current_user_can_comment: bool | None = Field(
        None, alias="current_user_can_comment"
    )
    date_created: datetime | None = Field(None, alias="date_created")
    date_modified: datetime | None = Field(None, alias="date_modified")
    last_touched: datetime | None = Field(None, alias="last_touched")
    materialized_path: SafeStr | None = Field(None, alias="materialized_path")
    checkout: SafeStr | None = None
    show_as_unviewed: bool | None = Field(None, alias="show_as_unviewed")
    tags: SafeList[str] = []
    extra: dict[str, Any] | None = None


__all__ = ["OsfFile"]
