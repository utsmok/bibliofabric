"""Client for the creator routes: lookup by ORCID, get, and the releases of a creator."""

from collections.abc import Mapping
from typing import Any

from bibliofabric import OnError, Page
from bibliofabric.exceptions import ValidationError
from bibliofabric.ids import normalize_orcid

from ...dialect import API_PATH, CREATOR_ID_TYPES
from ...models import Creator, Release
from .base import InternetArchiveScholarResource, _ListResource


class _CreatorReleases(_ListResource[Release]):
    """The releases of one creator; the path is bound per call."""

    path = f"{API_PATH}/creator"
    model = Release


class CreatorsResource(InternetArchiveScholarResource[Creator]):
    """Client for the ``/creator`` routes of the catalog.

    ``lookup`` finds a creator by ``orcid`` or ``legacy_ident``. A creator
    has no list route; the generic list operations raise.
    """

    path = f"{API_PATH}/creator"
    model = Creator
    lookup_id_types = CREATOR_ID_TYPES

    async def by_orcid(self, orcid: str, *, show_hidden: bool = False) -> Creator:
        """Fetch the creator behind an ORCID iD (an orcid.org URL parses too)."""
        return await self.lookup(
            "orcid", normalize_orcid(orcid), show_hidden=show_hidden
        )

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
        """Return one page of the releases a creator contributed to.

        The releases of a prolific creator can take longer than the
        default timeout to answer, whatever ``page_size`` says (Josiah
        Carberry's list answered nothing within 60 s on 2026-12-29).
        """
        return await self._page(
            _CreatorReleases(self._client, path=f"{self._item_path(id)}/releases"),
            page=page,
            page_size=page_size,
            show_hidden=show_hidden,
            on_error=on_error,
            failures=failures,
            params=params,
        )


__all__ = ["CreatorsResource"]
