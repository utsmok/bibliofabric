"""Client for the GLEIF ``/lei-records`` routes and their sub-resources."""

from collections.abc import Mapping
from typing import Any

from bibliofabric.filters import serialize_filter_params

from ..filters import FieldModificationFilters
from ..models import (
    FieldModification,
    Isin,
    LeiIssuer,
    LeiRecord,
    RelationshipRecord,
    ReportingException,
)
from .resources import GleifLeiResource


class LeiRecordsResource(GleifLeiResource):
    """Client for the ``/lei-records`` endpoint.

    ``get()``, ``search()``, ``iterate()``, ``collect()``, ``first()``,
    ``count()``, ``exists()``, and ``batch_get()`` address the record
    routes. The corporate-tree helpers below read the relationship
    sub-routes; the ``*_parent`` lookups return ``None`` when the record
    reports no such parent, and the collection helpers return a list.
    """

    path = "lei-records"
    model = LeiRecord
    batch_size = 100

    async def direct_parent(self, lei: str) -> LeiRecord | None:
        """Return the directly consolidating parent, or ``None``."""
        return await self._related_single(lei, "direct-parent", LeiRecord)

    async def ultimate_parent(self, lei: str) -> LeiRecord | None:
        """Return the ultimate parent, or ``None``."""
        return await self._related_single(lei, "ultimate-parent", LeiRecord)

    async def direct_children(
        self, lei: str, *, limit: int | None = None
    ) -> list[LeiRecord]:
        """Return the children the record consolidates directly."""
        return await self._collect_path(
            f"{self.path}/{self._normalize_id(lei)}/direct-children",
            LeiRecord,
            limit=limit,
        )

    async def ultimate_children(
        self, lei: str, *, limit: int | None = None
    ) -> list[LeiRecord]:
        """Return the children consolidated anywhere down the tree."""
        return await self._collect_path(
            f"{self.path}/{self._normalize_id(lei)}/ultimate-children",
            LeiRecord,
            limit=limit,
        )

    async def direct_parent_relationship(self, lei: str) -> RelationshipRecord | None:
        """Return the Level 2 record behind :meth:`direct_parent`."""
        return await self._related_single(
            lei, "direct-parent-relationship", RelationshipRecord
        )

    async def ultimate_parent_relationship(self, lei: str) -> RelationshipRecord | None:
        """Return the Level 2 record behind :meth:`ultimate_parent`."""
        return await self._related_single(
            lei, "ultimate-parent-relationship", RelationshipRecord
        )

    async def direct_child_relationships(
        self, lei: str, *, limit: int | None = None
    ) -> list[RelationshipRecord]:
        """Return the Level 2 records behind :meth:`direct_children`."""
        return await self._collect_path(
            f"{self.path}/{self._normalize_id(lei)}/direct-child-relationships",
            RelationshipRecord,
            limit=limit,
        )

    async def ultimate_child_relationships(
        self, lei: str, *, limit: int | None = None
    ) -> list[RelationshipRecord]:
        """Return the Level 2 records behind :meth:`ultimate_children`."""
        return await self._collect_path(
            f"{self.path}/{self._normalize_id(lei)}/ultimate-child-relationships",
            RelationshipRecord,
            limit=limit,
        )

    async def direct_parent_reporting_exception(
        self, lei: str
    ) -> ReportingException | None:
        """Return the filed exception to direct parent reporting, or ``None``."""
        return await self._related_single(
            lei, "direct-parent-reporting-exception", ReportingException
        )

    async def ultimate_parent_reporting_exception(
        self, lei: str
    ) -> ReportingException | None:
        """Return the filed exception to ultimate parent reporting, or ``None``."""
        return await self._related_single(
            lei, "ultimate-parent-reporting-exception", ReportingException
        )

    async def lei_issuer(self, lei: str) -> LeiIssuer | None:
        """Return the organization that issued this LEI."""
        return await self._related_single(lei, "lei-issuer", LeiIssuer)

    async def managing_lou(self, lei: str) -> LeiRecord | None:
        """Return the managing Local Operating Unit as an LEI record."""
        return await self._related_single(lei, "managing-lou", LeiRecord)

    async def associated_entity(self, lei: str) -> LeiRecord | None:
        """Return the LEI record of the associated entity (funds), or ``None``."""
        return await self._related_single(lei, "associated-entity", LeiRecord)

    async def successor_entity(self, lei: str) -> LeiRecord | None:
        """Return the LEI record of the successor, or ``None``."""
        return await self._related_single(lei, "successor-entity", LeiRecord)

    async def isins(self, lei: str, *, limit: int | None = None) -> list[Isin]:
        """Return the ISIN-to-LEI mappings reported for this record."""
        return await self._collect_path(
            f"{self.path}/{self._normalize_id(lei)}/isins", Isin, limit=limit
        )

    async def field_modifications(
        self,
        lei: str,
        filters: FieldModificationFilters | Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
    ) -> list[FieldModification]:
        """Return the field change history of one LEI, newest first.

        ``filters`` narrows the history; see
        :class:`bibliofabric.gleif.FieldModificationFilters`.
        """
        serialized = serialize_filter_params(filters)
        return await self._collect_path(
            f"{self.path}/{self._normalize_id(lei)}/field-modifications",
            FieldModification,
            limit=limit,
            params={f"filter[{key}]": value for key, value in serialized.items()}
            or None,
        )


__all__ = ["LeiRecordsResource"]
