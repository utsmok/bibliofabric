"""Client for GND authority records: search, lookup, suggest, bulk JSONL."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, override
from urllib.parse import quote, urlencode

from pydantic import BaseModel, RootModel

from bibliofabric import (
    APIError,
    attached_request,
    unsupported_operation,
    validate_model,
)

from ..dialect import LOBIDGND_DIALECT
from ..models import GndResource, GndSuggestion
from .resources import LobidGndResource

_SUGGEST_FORMAT = "json:suggest"


class _SuggestList(RootModel[list[GndSuggestion]]):
    """Validation wrapper for the suggest answer, a bare JSON array."""


class AuthoritiesResource(LobidGndResource[GndResource]):
    """Client for the authority routes: ``/search`` and ``/{id}.json``.

    The records are the JSON-LD authority resources of the GND. Search
    pages by ``from``/``size``; a query reaching past record 10000 cannot
    be served upstream (Elasticsearch window), which the dialect caps.
    """

    path = "search"
    model = GndResource
    dialect = LOBIDGND_DIALECT

    exists = unsupported_operation("exists", use="get()")
    """Unsupported: a missing id answers HTTP 500 upstream, never 404."""

    @override
    def _item_path(self, id: str | int) -> str:
        normalized = self._normalize_id(str(id))
        if not normalized:
            raise ValueError(f"{type(self).__name__} requires a non-empty id.")
        return f"{quote(normalized, safe='')}.json"

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        # The GND identifier query ORs the ids of one chunk into a single
        # Elasticsearch clause.
        del field
        clauses = " OR ".join(self._normalize_id(value) for value in values)
        return {"q": f"gndIdentifier:({clauses})"}

    async def suggest(
        self,
        query: str,
        *,
        fields: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[GndSuggestion]:
        """Return autocomplete suggestions for ``query``.

        ``fields`` names the record fields the label is built from (for
        example ``["preferredName", "professionOrOccupation"]``); ``None``
        uses the standard suggestion format. The answer is a bare JSON
        array of ``{"label": ..., "id": ..., "category": ..., "image":
        ...}`` objects, where ``id`` is the ``d-nb.info`` URI.
        """
        fmt = "json:" + ",".join(fields) if fields else _SUGGEST_FORMAT
        query_params: dict[str, Any] = {"q": query, "format": fmt}
        if params is not None:
            query_params.update(params)
        response = await self._client.request("GET", self.path, params=query_params)
        body = self._client._parse_body(response)
        if not isinstance(body, list):
            raise APIError(
                "Expected a JSON array from the suggest format, got "
                f"{type(body).__name__}.",
                request=attached_request(response),
                response=response,
            )
        return validate_model(
            _SuggestList, body, request=attached_request(response), response=response
        ).root

    async def download_jsonl(
        self,
        dest: Path | str,
        *,
        query: str | None = None,
        filters: BaseModel | Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Path:
        """Stream every matching record as JSON lines into ``dest``.

        ``format=jsonl`` answers one JSON-LD record per line and ignores
        ``size``: the response holds the complete result set, so scope the
        query (for example ``q=type:Country``). Read the file with
        :func:`bibliofabric.lobidgnd.iter_gnd_jsonl`. The download goes to
        a temporary file next to ``dest`` that replaces ``dest`` only
        after the last chunk arrived, so an interrupted download leaves no
        partial file. The path is returned.
        """
        query_params: dict[str, Any] = {"format": "jsonl"}
        query_params.update(self._build_filter_params(filters))
        if query is not None:
            query_params["q"] = query
        if params is not None:
            query_params.update(params)
        path = f"{self.path}?{urlencode(query_params)}"
        return await self._client.download(
            path, dest, headers={"Accept": "application/x-jsonlines"}
        )


__all__ = ["AuthoritiesResource"]
