"""Pydantic model for OSF project and component records (API ``nodes``).

Field shapes come from live payloads of ``GET /v2/nodes/{id}/`` and of its
``children`` list (2026-12-29). Attribute names are snake_case on the wire
and keep their spelling here.
"""

from datetime import datetime
from typing import Any

from bibliofabric import SafeList, SafeStr

from .common import OsfResource, relationship_ids
from .preprint import OsfLicenseRecord


class Project(OsfResource):
    """One OSF node: a project, or one of its components.

    ``category`` is ``project`` for a project and for most components, and
    other values for special components (``communication``, ``hypothesis``,
    ``data``...). A title can carry HTML entities (``Bressan &amp;
    Stranieri``) as the API serves it.
    """

    title: SafeStr | None = None
    description: SafeStr | None = None
    category: SafeStr | None = None
    custom_citation: SafeStr | None = None
    date_created: datetime | None = None
    date_modified: datetime | None = None
    registration: bool | None = None
    preprint: bool | None = None
    fork: bool | None = None
    collection: bool | None = None
    public: bool | None = None
    tags: SafeList[str] = []
    subjects: SafeList[Any] = []
    access_requests_enabled: bool | None = None
    analytics_key: SafeStr | None = None
    current_user_can_comment: bool | None = None
    current_user_permissions: SafeList[str] = []
    current_user_is_contributor: bool | None = None
    current_user_is_contributor_or_group_member: bool | None = None
    wiki_enabled: bool | None = None
    node_license: OsfLicenseRecord | None = None

    @property
    def parent_id(self) -> str | None:
        """The id of the node this component sits under; ``None`` for a project."""
        ids = relationship_ids((self.relationships or {}).get("parent"))
        return ids[0] if ids else None

    @property
    def root_id(self) -> str | None:
        """The id of the project at the top of this node's tree."""
        ids = relationship_ids((self.relationships or {}).get("root"))
        return ids[0] if ids else None

    @property
    def html_url(self) -> str | None:
        """The public landing page of this node."""
        return (self.links or {}).get("html")


__all__ = ["Project"]
