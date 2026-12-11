"""Clients for the Wikibase REST entity routes (items and properties)."""

from typing import Any

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError
from bibliofabric.paging import Page

from ..dialect import REST_PREFIX
from ..ids import normalize_wikidata_id
from ..models import (
    RestItem,
    RestProperty,
    RestSearchResult,
    RestSitelink,
    RestTermResponse,
)


async def _rest_search_page(
    client: BaseApiClient,
    route: str,
    query: str,
    *,
    language: str,
    page_size: int | None,
    offset: int | None,
) -> Page[RestSearchResult]:
    """Fetch one REST search or suggest page.

    The route pages by ``offset`` rows of ``limit`` rows each; the answer
    carries no total, so ``Page.total`` is ``None`` and the envelope rest
    lands in ``Page.meta``.
    """
    if not query.strip():
        raise ConfigurationError("The search text must be non-empty.")
    request_params: dict[str, Any] = {"q": query, "language": language}
    if page_size is not None:
        request_params["limit"] = page_size
    if offset is not None:
        request_params["offset"] = offset
    response = await client.request(
        "GET", f"{REST_PREFIX}/{route}", params=request_params
    )
    body = client._parse_body(response)
    results = body.get("results") if isinstance(body, dict) else None
    records = [record for record in results or [] if isinstance(record, dict)]
    validated = [
        validate_model(
            RestSearchResult,
            record,
            request=attached_request(response),
            response=response,
        )
        for record in records
    ]
    meta = (
        {key: value for key, value in body.items() if key != "results"}
        if isinstance(body, dict)
        else {}
    )
    return Page(results=validated, meta=meta)


def _entity_segment(id: str) -> tuple[str, str]:
    """Return the REST segment for an entity id (``items`` or ``properties``)."""
    normalized = normalize_wikidata_id(id)
    kind = normalized[0]
    if kind == "Q":
        return "items", normalized
    if kind == "P":
        return "properties", normalized
    raise ConfigurationError(
        f"The REST entity routes serve items and properties; {normalized!r} "
        "must be fetched through the Action API (wbgetentities)."
    )


def _item_segment(id: str) -> str:
    """Return the normalized id of an item for the item routes.

    A property id raises ``ConfigurationError``; the item routes never serve
    properties.
    """
    segment, normalized = _entity_segment(id)
    if segment != "items":
        raise ConfigurationError(
            f"The item routes serve items; {normalized!r} belongs to the "
            "property routes."
        )
    return normalized


def _property_segment(id: str) -> str:
    """Return the normalized id of a property for the property routes.

    An item id raises ``ConfigurationError``; the property routes never
    serve items.
    """
    segment, normalized = _entity_segment(id)
    if segment != "properties":
        raise ConfigurationError(
            f"The property routes serve properties; {normalized!r} belongs "
            "to the item routes."
        )
    return normalized


class ItemsResource:
    """Client for the REST item routes under ``/entities/items``.

    The REST payload differs from ``wbgetentities``: labels and descriptions
    are language-to-string maps, aliases are language-to-list-of-strings
    maps, and each term route answers one language with a fallback chain.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource client on a ``WikidataClient``."""
        self._client = client

    async def get(self, id: str) -> RestItem:
        """Return the full REST item for ``id``.

        A property or lexeme id raises ``ConfigurationError``: the item
        routes never serve other entity kinds. The ``_fields`` parameter the
        OpenAPI document lists is rejected by the live API with
        ``invalid-query-parameter``, so full
        payloads are the only option.
        """
        normalized = _item_segment(id)
        response = await self._client.request(
            "GET", f"{REST_PREFIX}/entities/items/{normalized}"
        )
        return validate_model(
            RestItem,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def _term(self, id: str, part: str, language: str) -> RestTermResponse:
        normalized = _item_segment(id)
        # The fallback routes answer 307 when another language serves the
        # term, so this request follows redirects.
        response = await self._client.request(
            "GET",
            f"{REST_PREFIX}/entities/items/{normalized}/{part}/{language}",
            follow_redirects=True,
        )
        body = self._client._parse_body(response)
        if isinstance(body, str):
            # The fallback target answers the plain value string.
            body = {"language": language, "value": body}
        return validate_model(
            RestTermResponse,
            body,
            request=attached_request(response),
            response=response,
        )

    async def label(self, id: str, language: str) -> RestTermResponse:
        """Return the item label in ``language`` (no fallback chain)."""
        return await self._term(id, "labels", language)

    async def label_with_fallback(self, id: str, language: str) -> str:
        """Return the item label in ``language`` or a fallback language.

        The fallback route answers 307 and the redirect target answers the
        plain value string, so this method returns ``str``.
        """
        return await self._term_value(id, "labels_with_language_fallback", language)

    async def description(self, id: str, language: str) -> RestTermResponse:
        """Return the item description in ``language`` (no fallback chain)."""
        return await self._term(id, "descriptions", language)

    async def description_with_fallback(self, id: str, language: str) -> str:
        """Return the item description in ``language`` or a fallback language."""
        return await self._term_value(
            id, "descriptions_with_language_fallback", language
        )

    async def _term_value(self, id: str, part: str, language: str) -> str:
        term = await self._term(id, part, language)
        return term.value

    async def sitelink(self, id: str, site: str) -> RestSitelink:
        """Return one site link of an item."""
        normalized = _item_segment(id)
        response = await self._client.request(
            "GET", f"{REST_PREFIX}/entities/items/{normalized}/sitelinks/{site}"
        )
        return validate_model(
            RestSitelink,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def search(
        self,
        query: str,
        *,
        language: str = "en",
        page_size: int | None = None,
        offset: int | None = None,
    ) -> Page[RestSearchResult]:
        """Search items through the REST route ``/search/items``.

        Unlike the Action API search on
        :attr:`~bibliofabric.WikidataClient.entities`, this route answers
        one page only: ``page_size=`` maps to the ``limit`` parameter,
        ``offset=`` is the row index, and ``Page.total`` is ``None``
        because the answer carries no total.
        """
        return await _rest_search_page(
            self._client,
            "search/items",
            query,
            language=language,
            page_size=page_size,
            offset=offset,
        )

    async def suggest(
        self,
        query: str,
        *,
        language: str = "en",
        page_size: int | None = None,
        offset: int | None = None,
    ) -> Page[RestSearchResult]:
        """Suggest items through the REST route ``/suggest/items``.

        The suggester answers the same result shape as ``/search/items``
        and matches aliases too.
        """
        return await _rest_search_page(
            self._client,
            "suggest/items",
            query,
            language=language,
            page_size=page_size,
            offset=offset,
        )


class PropertiesResource:
    """Client for the REST property routes under ``/entities/properties``."""

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource client on a ``WikidataClient``."""
        self._client = client

    async def get(self, id: str) -> RestProperty:
        """Return the full REST property for ``id``.

        An item or lexeme id raises ``ConfigurationError``: the property
        routes never serve other entity kinds.
        """
        normalized = _property_segment(id)
        response = await self._client.request(
            "GET", f"{REST_PREFIX}/entities/properties/{normalized}"
        )
        return validate_model(
            RestProperty,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def datatypes(self) -> dict[str, str]:
        """Return ``/property-data-types``: data type id to value type id."""
        response = await self._client.request(
            "GET", f"{REST_PREFIX}/property-data-types"
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The property-data-types route answered "
                f"{type(body).__name__} instead of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        return {
            key: value
            for key, value in body.items()
            if isinstance(key, str) and isinstance(value, str)
        }

    async def search(
        self,
        query: str,
        *,
        language: str = "en",
        page_size: int | None = None,
        offset: int | None = None,
    ) -> Page[RestSearchResult]:
        """Search properties through the REST route ``/search/properties``.

        ``page_size=`` maps to the ``limit`` parameter and ``offset=`` is
        the row index; ``Page.total`` is ``None`` because the answer
        carries no total.
        """
        return await _rest_search_page(
            self._client,
            "search/properties",
            query,
            language=language,
            page_size=page_size,
            offset=offset,
        )

    async def suggest(
        self,
        query: str,
        *,
        language: str = "en",
        page_size: int | None = None,
        offset: int | None = None,
    ) -> Page[RestSearchResult]:
        """Suggest properties through the REST route ``/suggest/properties``."""
        return await _rest_search_page(
            self._client,
            "suggest/properties",
            query,
            language=language,
            page_size=page_size,
            offset=offset,
        )


__all__ = ["ItemsResource", "PropertiesResource"]
