"""Client for the container routes: lookup, get, and the releases of a container."""

from collections.abc import Mapping
from typing import Any

from bibliofabric import OnError, Page
from bibliofabric.exceptions import ValidationError

from ...dialect import API_PATH, CONTAINER_ID_TYPES
from ...models import Container, Release
from .base import InternetArchiveScholarResource, _ListResource


class _ContainerReleases(_ListResource[Release]):
    """The releases of one container; the path is bound per call."""

    path = f"{API_PATH}/container"
    model = Release


class ContainersResource(InternetArchiveScholarResource[Container]):
    """Client for the ``/container`` routes of the catalog.

    ``lookup`` finds a container by ``issnl``, ``issne``, ``issnp``,
    ``wikidata_qid``, or ``legacy_ident``. A container has no list route;
    the generic list operations raise.
    """

    path = f"{API_PATH}/container"
    model = Container
    lookup_id_types = CONTAINER_ID_TYPES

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
        """Return one page of the releases in a container.

        A large container can take longer than the default timeout to
        answer, whatever ``page_size`` says (PLoS ONE, 283,135 releases,
        read no answer in 60 s on 2026-12-29).
        """
        return await self._page(
            _ContainerReleases(self._client, path=f"{self._item_path(id)}/releases"),
            page=page,
            page_size=page_size,
            show_hidden=show_hidden,
            on_error=on_error,
            failures=failures,
            params=params,
        )


__all__ = ["ContainersResource"]
