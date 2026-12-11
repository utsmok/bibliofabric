"""Client for the Zenodo vocabularies endpoints."""

from collections.abc import AsyncIterator, Callable, Mapping
from typing import Any
from urllib.parse import quote

from bibliofabric import BaseApiClient, OnError, Page, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError
from bibliofabric.paging import QueryDialect

from ..dialect import TOP_LEVEL_VOCABULARIES, ZENODO_DIALECT
from ..models import ZenodoVocabulary
from .resources import ZenodoResource


class _VocabularyEntries(ZenodoResource[ZenodoVocabulary]):
    """Resource view of one vocabulary route; ``path`` is bound per name."""

    path = "vocabularies"
    model = ZenodoVocabulary
    batch_size = 0


class VocabulariesResource:
    """Client for the vocabulary routes.

    A vocabulary is a reference list. Most live under ``/vocabularies/{name}``
    (``resourcetypes``, ``licenses``, ``languages``, ``communitytypes``).
    The four large ones have their own top-level routes, which the client
    picks for these names: ``funders``, ``awards``, ``affiliations``, and
    ``subjects`` (``/funders`` and so on). Unknown names answer 404. Entries
    page like a search (``size``, ``page``, ``q``), so every method binds the
    vocabulary name to the path of a private resource view and rides the
    shared resource rails.

    Raises:
        ConfigurationError: ``name`` or ``id`` is blank, or a page would
            cross the Elasticsearch ``max_result_window`` of 10,000 entries.
    """

    def __init__(
        self, client: BaseApiClient, *, dialect: QueryDialect | None = None
    ) -> None:
        self._client = client
        self._dialect = dialect if dialect is not None else ZENODO_DIALECT

    def _scoped(self, name: str) -> _VocabularyEntries:
        """Return a resource view bound to vocabulary ``name``."""
        return _VocabularyEntries(
            self._client, path=self._vocab_path(name), dialect=self._dialect
        )

    async def search(
        self,
        name: str,
        filters: Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[ZenodoVocabulary]:
        """Fetch one page of the entries of vocabulary ``name``."""
        return await self._scoped(name).search(
            filters,
            query=query,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    def iterate(
        self,
        name: str,
        filters: Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[ZenodoVocabulary]:
        """Iterate over every entry of vocabulary ``name``.

        ``limit`` stops early; a negative ``limit`` raises
        :class:`ConfigurationError` before any request, and ``limit=0``
        yields nothing without a request.
        """
        return self._scoped(name).iterate(
            filters,
            query=query,
            page_size=page_size,
            limit=limit,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    async def collect(
        self,
        name: str,
        filters: Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[ZenodoVocabulary]:
        """Collect every entry of vocabulary ``name``, bounded by ``limit``."""
        return await self._scoped(name).collect(
            filters,
            query=query,
            page_size=page_size,
            limit=limit,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def first(
        self,
        name: str,
        filters: Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> ZenodoVocabulary | None:
        """Return the first entry of vocabulary ``name``, or ``None``."""
        return await self._scoped(name).first(
            filters,
            query=query,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def count(
        self,
        name: str,
        filters: Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Return the number of entries of vocabulary ``name``."""
        return await self._scoped(name).count(filters, query=query, params=params)

    async def get(self, name: str, id: str) -> ZenodoVocabulary:
        """Return one entry of vocabulary ``name``; 404 raises ``NotFoundError``."""
        wanted = id.strip()
        if not wanted:
            raise ConfigurationError("id must be a non-empty string.")
        response = await self._client.request(
            "GET",
            f"{self._vocab_path(name)}/{quote(wanted, safe='')}",
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The vocabulary route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        entry = self._client._unwrapper.item(body)
        return validate_model(
            ZenodoVocabulary,
            entry,
            request=attached_request(response),
            response=response,
        )

    def _vocab_path(self, name: str) -> str:
        """Return the route of vocabulary ``name``, URL-encoding it.

        The four large vocabularies route to their top-level path
        (``funders`` and so on); anything else goes under
        ``vocabularies/``. A name that carries a ``/`` would address a
        different route, so it raises before any request.
        """
        wanted = name.strip()
        if not wanted or "/" in wanted:
            raise ConfigurationError(f"{name!r} is not a Zenodo vocabulary name.")
        if wanted in TOP_LEVEL_VOCABULARIES:
            return wanted
        return f"vocabularies/{quote(wanted, safe='')}"


__all__ = ["VocabulariesResource"]
