"""Client for the Zenodo vocabularies endpoints."""

from collections.abc import AsyncIterator, Mapping
from typing import Any
from urllib.parse import quote

import httpx
from bibliofabric import BaseApiClient, Page, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ..dialect import (
    TOP_LEVEL_VOCABULARIES,
    ZENODO_MAX_PAGE_SIZE,
    ZENODO_MAX_RESULT_WINDOW,
)
from ..models import ZenothecaVocabulary


class VocabulariesClient:
    """Client for the vocabulary routes.

    A vocabulary is a reference list. Most live under ``/vocabularies/{name}``
    (``resourcetypes``, ``licenses``, ``languages``, ``communitytypes``).
    The four large ones have their own top-level routes, which the client
    picks for these names: ``funders``, ``awards``, ``affiliations``, and
    ``subjects`` (``/funders`` and so on). Unknown names answer 404. Entries
    page like a search (``size``, ``page``, ``q``).
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def search(
        self,
        name: str,
        *,
        query: str | None = None,
        page: int | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[ZenothecaVocabulary]:
        """Fetch one page of the entries of vocabulary ``name``."""
        query_params = self._query_params(
            query=query, page=page, page_size=page_size, params=params
        )
        response = await self._client.request(
            "GET", self._vocab_path(name), params=query_params
        )
        body = self._client.parse_json(response)
        unwrapper = self._client.unwrapper
        request = attached_request(response)
        return Page(
            results=self._entries(
                unwrapper.results(body), request=request, response=response
            ),
            total=unwrapper.total(body),
            next_cursor=None,
            page=page if page is not None else 1,
            meta=unwrapper.meta(body),
        )

    def iterate(
        self,
        name: str,
        *,
        query: str | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[ZenothecaVocabulary]:
        """Iterate over every entry of vocabulary ``name``.

        ``limit`` stops early; a negative ``limit`` raises
        :class:`ConfigurationError` before any request, and ``limit=0``
        yields nothing without a request.
        """
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        return self._iterate(
            name,
            query=query,
            page_size=page_size,
            limit=limit,
            params=params,
        )

    async def get(self, name: str, id: str) -> ZenothecaVocabulary:
        """Return one entry of vocabulary ``name``; 404 raises ``NotFoundError``."""
        wanted = id.strip()
        if not wanted:
            raise ConfigurationError("id must be a non-empty string.")
        response = await self._client.request(
            "GET",
            f"{self._vocab_path(name)}/{quote(wanted, safe='')}",
        )
        body = self._client.parse_json(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The vocabulary route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        entry = self._client.unwrapper.item(body)
        return validate_model(
            ZenothecaVocabulary,
            entry,
            request=attached_request(response),
            response=response,
        )

    async def _iterate(
        self,
        name: str,
        *,
        query: str | None,
        page_size: int | None,
        limit: int | None,
        params: Mapping[str, Any] | None,
    ) -> AsyncIterator[ZenothecaVocabulary]:
        """Walk the pages of one vocabulary."""
        page = 1
        fetched = 0
        if limit == 0:
            return
        while True:
            got = await self.search(
                name,
                query=query,
                page=page,
                page_size=page_size,
                params=params,
            )
            index = 0
            while index < len(got.results):
                yield got.results[index]
                index += 1
                fetched += 1
                if limit is not None and fetched >= limit:
                    return
            if not got.results or (got.total is not None and fetched >= got.total):
                return
            page += 1

    def _entries(
        self,
        records: list[Any],
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> list[ZenothecaVocabulary]:
        """Validate the entries of one page against the vocabulary model."""
        return [
            validate_model(
                ZenothecaVocabulary,
                record,
                request=request,
                response=response,
            )
            for record in records
        ]

    @staticmethod
    def _query_params(
        *,
        query: str | None,
        page: int | None,
        page_size: int | None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        """Collect the query string of one vocabulary page request.

        ``size`` clamps to ``ZENODO_MAX_PAGE_SIZE`` like on the record
        search, and a ``page`` whose offset crosses the search window
        (``ZENODO_MAX_RESULT_WINDOW``) raises :class:`ConfigurationError`
        before any request.
        """
        collected: dict[str, Any] = dict(params) if params else {}
        if query is not None:
            collected["q"] = query
        size = (
            ZENODO_MAX_PAGE_SIZE
            if page_size is None
            else min(page_size, ZENODO_MAX_PAGE_SIZE)
        )
        collected["size"] = size
        effective_page = 1 if page is None else page
        max_offset = ZENODO_MAX_RESULT_WINDOW - 1
        offset = (effective_page - 1) * size
        if offset > max_offset:
            raise ConfigurationError(
                f"Requested offset {offset} exceeds the maximum offset ({max_offset})."
            )
        if page is not None:
            collected["page"] = page
        return collected

    @staticmethod
    def _vocab_path(name: str) -> str:
        wanted = name.strip()
        if not wanted or "/" in wanted:
            raise ConfigurationError(f"{name!r} is not a Zenodo vocabulary name.")
        if wanted in TOP_LEVEL_VOCABULARIES:
            return wanted
        return f"vocabularies/{quote(wanted, safe='')}"


__all__ = ["VocabulariesClient"]
