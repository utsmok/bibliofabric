"""Client for the VIAF AutoSuggest route."""

import httpx

from bibliofabric import APIError, BaseApiClient, validate_model
from bibliofabric.exceptions import ConfigurationError

from ..models import ViafSuggestion

#: Keys of one AutoSuggest hit; every other key is an authority-source code.
_KNOWN_KEYS = frozenset(
    {
        "query",
        "result",
        "term",
        "displayForm",
        "nametype",
        "viafid",
        "score",
        "recordID",
    }
)


class SuggestResource:
    """Client for ``GET /viaf/AutoSuggest``, the fast name lookup.

    The route answers JSON regardless of the client's default ``Accept``
    header, so this resource sends ``Accept: application/json`` per call.
    """

    path = "AutoSuggest"

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    def _parse(self, response: httpx.Response) -> list[ViafSuggestion]:
        """Parse one AutoSuggest answer; every unknown key is a source id."""
        try:
            body = response.json()
        except ValueError as error:
            raise APIError(
                f"VIAF answered AutoSuggest with invalid JSON: {error}",
                response=response,
            ) from error
        hits = body.get("result") if isinstance(body, dict) else None
        if hits is None:
            return []
        if not isinstance(hits, list):
            raise APIError(
                "VIAF answered AutoSuggest with a result that is not a list.",
                response=response,
            )
        suggestions: list[ViafSuggestion] = []
        for hit in hits:
            if not isinstance(hit, dict):
                raise APIError(
                    f"VIAF answered an AutoSuggest hit that is not an object: {hit!r}",
                    response=response,
                )
            known = {key: value for key, value in hit.items() if key in _KNOWN_KEYS}
            source_ids = {
                key: value for key, value in hit.items() if key not in _KNOWN_KEYS
            }
            suggestions.append(
                validate_model(
                    ViafSuggestion,
                    {**known, "source_ids": source_ids},
                    request=response.request,
                    response=response,
                )
            )
        return suggestions

    def __repr__(self) -> str:
        return f"{type(self).__name__}()"

    async def clusters(
        self,
        query: str,
        *,
        params: dict[str, str] | None = None,
    ) -> list[ViafSuggestion]:
        """Return the AutoSuggest hits for one name string.

        The route matches on the leading words of a display form, so
        ``"austen"`` and ``"Austen, Jane, 1775-1817"`` match while inverted
        or quoted strings answer no hits. The answer carries no total and
        is not paged; the list holds at most 10 hits. Each hit's
        authority-source ids (``lc``, ``dnb``, ``bnf``, ...) land in
        :attr:`ViafSuggestion.source_ids`.
        """
        text = query.strip()
        if not text:
            raise ConfigurationError("Pass a non-empty query string.")
        response = await self._client.request(
            "GET",
            self.path,
            params={"query": text, **(params or {})},
            headers={"Accept": "application/json"},
        )
        return self._parse(response)


__all__ = ["SuggestResource"]
