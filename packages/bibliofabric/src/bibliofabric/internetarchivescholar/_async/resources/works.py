"""Client for the work routes: lookup by legacy ident, get, and the releases of a work."""

from collections.abc import Mapping
from typing import Any

from bibliofabric import OnError, Page
from bibliofabric.exceptions import ValidationError

from ...dialect import API_PATH, WORK_ID_TYPES
from ...models import Release, Work
from .base import InternetArchiveScholarResource, _ListResource


class _WorkReleases(_ListResource[Release]):
    """The releases of one work; the path is bound per call."""

    path = f"{API_PATH}/work"
    model = Release


class WorksResource(InternetArchiveScholarResource[Work]):
    """Client for the ``/work`` routes of the catalog.

    The lookup route takes one identifier type, ``legacy_ident``, the
    base32 spelling of the work's uuid (see
    :func:`~bibliofabric.internetarchivescholar.legacy_ident`). A work has
    no list route; the generic list operations raise.
    """

    path = f"{API_PATH}/work"
    model = Work
    lookup_id_types = WORK_ID_TYPES

    async def by_legacy_ident(self, ident: str, *, show_hidden: bool = False) -> Work:
        """Fetch the work behind its ``legacy_ident`` spelling."""
        return await self.lookup("legacy_ident", ident, show_hidden=show_hidden)

    async def releases(
        self,
        id: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        show_hidden: bool = False,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Release]:
        """Return one page of the releases (the versions) grouped in a work."""
        return await self._page(
            _WorkReleases(self._client, path=f"{self._item_path(id)}/releases"),
            page=page,
            page_size=page_size,
            show_hidden=show_hidden,
            on_error=on_error,
            failures=failures,
            params=params,
        )


__all__ = ["WorksResource"]
