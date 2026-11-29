"""Client for the Semantic Scholar snippet-search route."""

from collections.abc import Mapping, Sequence
from typing import Any

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError

from ..models import SnippetSearchResult


class SnippetsResource:
    """Client for the ``/snippet/search`` route.

    Snippet search needs an API key with snippet access; keyless
    requests answered HTTP 429 on the anonymous pool on 2026-11-27 and
    2026-11-28.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def search(
        self,
        query: str,
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> SnippetSearchResult:
        """Return the snippets that match ``query`` best.

        Each match carries the snippet text, its annotations, a
        ``score``, and a minimal paper record. ``select`` picks parts of
        the snippet, such as ``snippet.text`` or
        ``snippet.annotations.sentences``. The default page size is 10 and
        the API maximum is 1000. ``params`` adds query parameters the
        method does not name, such as ``paperIds``, ``authors``,
        ``year``, or ``venue``.
        """
        text = query.strip()
        if not text:
            raise ConfigurationError("query must be a non-empty string.")
        query_params: dict[str, Any] = {"query": text, **(params or {})}
        if select:
            query_params["fields"] = ",".join(select)
        if page_size is not None:
            query_params["limit"] = page_size
        response = await self._client.request(
            "GET", "snippet/search", params=query_params
        )
        body = self._client._parse_body(response)
        return validate_model(
            SnippetSearchResult,
            body,
            request=attached_request(response),
            response=response,
        )


__all__ = ["SnippetsResource"]
