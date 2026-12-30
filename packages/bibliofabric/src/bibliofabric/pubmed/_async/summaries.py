"""Resource for ``esummary.fcgi``: the document summaries of the E-utilities."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from typing import TYPE_CHECKING, Any

import httpx

from bibliofabric import OnError, ValidationError, attached_request
from bibliofabric._async.resources import _walk_pages
from bibliofabric.concurrency import run_chunks
from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.paging import Page

from ..config import common_params
from ..dialect import ESUMMARY_DEFAULT_PAGE_SIZE
from ..models import Summary
from .validation import _check_on_error, validate_records

if TYPE_CHECKING:
    from .client import PubmedClient


class SummariesResource:
    """Document summaries of PubMed records through ``esummary.fcgi``.

    ``search()`` runs one ``esearch.fcgi`` request with ``usehistory=y`` and
    then one ``esummary.fcgi`` request against the returned history, so a
    search costs two requests. ``get()`` and ``by_ids()`` address records by
    uid directly. Docsum keys the model does not declare are kept on the
    record through ``extra="allow"``.
    """

    def __init__(self, client: PubmedClient) -> None:
        """Build the resource over an owning :class:`PubmedClient`."""
        self._client = client

    async def get(self, id: str, *, params: dict[str, Any] | None = None) -> Summary:
        """Return the summary of one uid.

        An upstream answer that carries no summary for the uid raises
        :class:`bibliofabric.exceptions.NotFoundError`.
        """
        summaries = await self.by_ids([id], params=params)
        if not summaries:
            raise NotFoundError(f"esummary answered no summary for uid {id}.")
        summary = summaries[0]
        if summary.error:
            raise NotFoundError(
                f"esummary answered no summary for uid {id}: {summary.error}"
            )
        return summary

    async def by_ids(
        self,
        ids: Sequence[str],
        *,
        params: dict[str, Any] | None = None,
        concurrency: int | None = None,
    ) -> list[Summary]:
        """Return the summaries of ``ids``, one request per 200 uids.

        Upstream asks callers to switch to POST above 200 ids, so batches
        stay at or below that size. ``concurrency`` caps the chunks in flight
        for this call; ``None`` uses the client's configured
        ``max_concurrency``.
        """
        if isinstance(ids, str):
            raise ConfigurationError(
                "ids must be a sequence of uids, not a bare string; pass [id] instead."
            )
        chunks = [
            ids[start : start + ESUMMARY_DEFAULT_PAGE_SIZE]
            for start in range(0, len(ids), ESUMMARY_DEFAULT_PAGE_SIZE)
        ]

        async def fetch_chunk(chunk: Sequence[str]) -> list[Summary]:
            response = await self._get({"id": ",".join(chunk), **(params or {})})
            body = self._client._parse_body(response)
            return validate_records(
                self._client._unwrapper.results(body),
                Summary,
                on_error="raise",
                failures=None,
                request=attached_request(response),
                response=response,
            )

        chunk_summaries = await run_chunks(
            fetch_chunk,
            chunks,
            concurrency=concurrency,
            default_concurrency=self._client.settings.max_concurrency,
        )
        return [summary for group in chunk_summaries for summary in group]

    async def search(
        self,
        query: str,
        *,
        page_size: int | None = None,
        start: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Page[Summary]:
        """Return one page of summaries matching ``query``.

        ``page_size`` is the number of records per page and ``start`` the
        0-based offset into the result set. ``on_error="skip"`` drops
        summaries that fail validation and collects the failures in
        ``failures``. ``page.total`` is the esearch hit count and
        ``page.meta`` the esearch envelope (``webenv`` and ``querykey``
        included, because the search uses history). ``params`` merges extra
        wire parameters into the esearch request.
        """
        _check_on_error(on_error)
        size = ESUMMARY_DEFAULT_PAGE_SIZE if page_size is None else page_size
        if size <= 0:
            raise ConfigurationError(f"page_size must be positive, got {size}.")
        offset = 0 if start is None else start
        id_page = await self._client.ids.search(
            query=query,
            page=offset // size + 1,
            page_size=size,
            params={"usehistory": "y", **(params or {})},
        )
        if not id_page.results:
            return Page(results=[], total=id_page.total, page=offset // size + 1)
        response = await self._get(
            {
                "query_key": id_page.meta.get("querykey"),
                "WebEnv": id_page.meta.get("webenv"),
                "retstart": offset,
                "retmax": size,
            }
        )
        body = self._client._parse_body(response)
        summaries = validate_records(
            self._client._unwrapper.results(body),
            Summary,
            on_error=on_error,
            failures=failures,
            request=attached_request(response),
            response=response,
        )
        return Page(
            results=summaries,
            total=id_page.total,
            page=offset // size + 1,
            meta=id_page.meta,
        )

    def iterate(
        self,
        query: str,
        *,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> AsyncIterator[Summary]:
        """Yield every summary matching ``query``, page by page.

        Each page is one esearch and one esummary request, paced by the
        client settings. ``limit=0`` yields nothing without a request.
        """
        _check_on_error(on_error)
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        size = ESUMMARY_DEFAULT_PAGE_SIZE if page_size is None else page_size
        if size <= 0:
            raise ConfigurationError(f"page_size must be positive, got {size}.")

        async def fetch_page(
            offset_state: str | None,
        ) -> tuple[list[Summary], str | None]:
            offset = int(offset_state) if offset_state is not None else 0
            page = await self.search(
                query,
                page_size=size,
                start=offset,
                on_error=on_error,
                failures=failures,
            )
            return page.results, str(offset + size) if page.results else None

        return _walk_pages(fetch_page, lambda record: record, limit=limit)

    async def collect(
        self,
        query: str,
        *,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> list[Summary]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        return [
            record
            async for record in self.iterate(
                query,
                page_size=page_size,
                limit=limit,
                on_error=on_error,
                failures=failures,
            )
        ]

    async def first(self, query: str) -> Summary | None:
        """Return the first summary of the search, or ``None`` when there
        is none."""
        page = await self.search(query, page_size=1)
        return page.results[0] if page.results else None

    async def count(self, query: str) -> int:
        """Return the number of uids matching ``query`` (one esearch
        request with ``retmax=0``)."""
        return await self._client.ids.count(query=query)

    async def _get(self, params: dict[str, Any]) -> httpx.Response:
        """Send one GET against ``esummary.fcgi``."""
        settings = self._client._pubmed_settings
        wire = {
            "db": "pubmed",
            "retmode": "json",
            **common_params(settings),
            **{key: value for key, value in params.items() if value is not None},
        }
        return await self._client.request("GET", "esummary.fcgi", params=wire)


__all__ = ["SummariesResource"]
