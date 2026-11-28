"""Client for the Zenodo communities endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

from bibliofabric import OnError, attached_request
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import Page
from pydantic import BaseModel

from ..ids import normalize_community_slug
from ..models import ZenothecaCommunity, ZenothecaRecord
from .dialect import ZenothecaResourceClient
from .records import ZenothecaRecordsClient


class ZenothecaCommunitiesClient(ZenothecaResourceClient[ZenothecaCommunity]):
    """Client for the ``/communities`` endpoints.

    ``get``, :meth:`search`, and :meth:`iterate` accept the community slug
    (``ror-data``) or the community URL. The community ``id`` the API
    returns is a UUID that the ``/communities/{id}`` routes accept too.
    """

    path = "communities"
    model = ZenothecaCommunity
    batch_size = 0

    @override
    def normalize_id(self, value: str) -> str:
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
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        params: Mapping[str, Any] | None = None,
        all_versions: bool = False,
    ) -> Page[ZenothecaRecord]:
        """Search the records accepted into one community.

        Accepts the query parameters of the records search; ``filters``
        takes a mapping such as ``{"type": "dataset"}``. The route answers
        the same envelope, so :attr:`Page.meta` carries the records facet
        counts.
        """
        _check_on_error(on_error)
        slug = quote(self.normalize_id(str(id)), safe="")
        query_params = self._search_params(
            filters=filters,
            query=query,
            sort=sort,
            page=page,
            page_size=page_size,
            params=self.with_params(params, all_versions=all_versions),
        )
        response = await self._client.request(
            "GET",
            f"{self.path.rstrip('/')}/{slug}/records",
            params=query_params,
        )
        body = self._client.parse_json(response)
        unwrapper = self._client.unwrapper
        # Community records are ZenothecaRecords, not communities, so the
        # page validates through the records resource client; this keeps the
        # ``on_error`` handling identical to ResourceClient.search().
        record_validator = ZenothecaRecordsClient(self._client, dialect=self.dialect)
        results = record_validator._validate_records(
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
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[ZenothecaCommunity]:
        """List the subcommunities of one community.

        The route answers the community envelope with ``sortBy`` ``newest``
        and the ``type``, ``funder``, and ``organization`` facets; most
        communities carry no children, so ``total`` is usually 0.
        """
        _check_on_error(on_error)
        slug = quote(self.normalize_id(str(id)), safe="")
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
        body = self._client.parse_json(response)
        unwrapper = self._client.unwrapper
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


def _check_on_error(on_error: OnError) -> None:
    if on_error not in ("raise", "skip"):
        raise ConfigurationError(
            f"on_error must be 'raise' or 'skip', got {on_error!r}."
        )


__all__ = ["ZenothecaCommunitiesClient"]
