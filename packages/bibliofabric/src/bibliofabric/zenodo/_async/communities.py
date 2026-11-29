"""Client for the Zenodo communities endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import OnError, attached_request
from bibliofabric._async.resources import _check_on_error
from bibliofabric.exceptions import ValidationError
from bibliofabric.paging import Page

from ..ids import normalize_community_slug
from ..models import ZenodoCommunity, ZenodoRecord
from .records import RecordsResource
from .resources import ZenodoResource


class CommunitiesResource(ZenodoResource[ZenodoCommunity]):
    """Client for the ``/communities`` endpoints.

    ``get``, :meth:`search`, and :meth:`iterate` accept the community slug
    (``ror-data``) or the community URL. The community ``id`` the API
    returns is a UUID that the ``/communities/{id}`` routes accept too.
    """

    path = "communities"
    model = ZenodoCommunity
    batch_size = 0

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare community slug behind ``value``."""
        return normalize_community_slug(value)

    async def records(
        self,
        id: str | int,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
        all_versions: bool = False,
    ) -> Page[ZenodoRecord]:
        """Search the records accepted into one community.

        Accepts the query parameters of the records search; ``filters``
        takes a mapping such as ``{"type": "dataset"}``. The route answers
        the same envelope, so :attr:`Page.meta` carries the records facet
        counts.
        """
        slug = quote(self._normalize_id(str(id)), safe="")
        scoped = RecordsResource(
            self._client, path=f"communities/{slug}/records", dialect=self.dialect
        )
        return await scoped.search(
            filters,
            query=query,
            sort=sort,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=self._merge_params(params, all_versions=all_versions),
        )

    async def subcommunities(
        self,
        id: str | int,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[ZenodoCommunity]:
        """List the subcommunities of one community.

        The route answers the community envelope with ``sortBy`` ``newest``
        and the ``type``, ``funder``, and ``organization`` facets; most
        communities carry no children, so ``total`` is usually 0.
        """
        _check_on_error(on_error)
        slug = quote(self._normalize_id(str(id)), safe="")
        query_params = self._search_params(
            filters=filters,
            query=query,
            sort=sort,
            page=page,
            page_size=page_size,
            params=params,
        )
        response = await self._client.request(
            "GET",
            f"{self.path.rstrip('/')}/{slug}/subcommunities",
            params=query_params,
        )
        body = self._client._parse_body(response)
        unwrapper = self._client._unwrapper
        results = self._validate_records(
            unwrapper.results(body),
            on_error=on_error,
            failures=failures,
            request=attached_request(response),
            response=response,
        )
        effective_page = page if page is not None else self.dialect.page_start
        return Page(
            results=results,
            total=unwrapper.total(body),
            next_cursor=None,
            page=effective_page,
            meta=unwrapper.meta(body),
        )


__all__ = ["CommunitiesResource"]
