"""Client for GND authority records: search, lookup, suggest, bulk JSONL."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, override
from urllib.parse import quote, urlencode

from pydantic import BaseModel, RootModel

from bibliofabric import (
    APIError,
    ConfigurationError,
    attached_request,
    unsupported_operation,
    validate_model,
)

from ..dialect import LOBIDGND_DIALECT, LOBIDGND_MAX_WINDOW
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
            raise ConfigurationError(f"{type(self).__name__} requires a non-empty id.")
        return f"{quote(normalized, safe='')}.json"

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        # The GND identifier query ORs the ids of one chunk into a single
        # Elasticsearch clause.
        if field not in {"id", "gndIdentifier", "gnd_identifier"}:
            raise ConfigurationError(
                f"{type(self).__name__} can batch by 'id', 'gndIdentifier', "
                f"or 'gnd_identifier' only, got {field!r}."
            )
        clauses = " OR ".join(self._normalize_id(value) for value in values)
        return {"q": f"gndIdentifier:({clauses})"}

    @override
    def _search_params(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        """Build the query and enforce the ``from + size <= 10000`` window."""
        query_params = super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )
        offset = query_params.get("from")
        size = query_params.get("size")
        if offset is not None:
            effective_size = (
                size if size is not None else LOBIDGND_DIALECT.default_page_size
            )
            if int(offset) + int(effective_size) > LOBIDGND_MAX_WINDOW:
                raise ConfigurationError(
                    f"from ({offset}) + size ({effective_size}) exceeds the "
                    f"{LOBIDGND_MAX_WINDOW}-record window of lobid-gnd search."
                )
        return query_params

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
        all_records: bool = False,
    ) -> Path:
        """Stream every matching record as JSON lines into ``dest``.

        ``format=jsonl`` answers one JSON-LD record per line and ignores
        ``size``: the response holds the complete result set, so scope the
        query (for example ``q=type:Country``). Without ``query`` (or
        filters in ``params``) the download would stream the whole GND
        corpus, so passing ``all_records=True`` is required for that.
        Read the file with :func:`bibliofabric.lobidgnd.iter_gnd_jsonl`.
        The download goes to a temporary file next to ``dest`` that
        replaces ``dest`` only after the last chunk arrived, so an
        interrupted download leaves no partial file. The path is returned.

        Raises:
            ConfigurationError: ``query`` is blank, no filters or ``q``
                parameter scope the download, and ``all_records`` is not
                ``True``.
        """
        stripped = query.strip() if isinstance(query, str) else ""
        if query is not None and not stripped:
            raise ConfigurationError(
                "query must not be blank; omit it (or pass None) and scope "
                "the download with filters= instead."
            )
        filter_params = self._build_filter_params(filters)
        has_scope = bool(
            stripped
            or filter_params
            or (params and ("q" in params or "filter" in params))
        )
        if not has_scope and not all_records:
            raise ConfigurationError(
                "download_jsonl() without a query streams the whole GND "
                "corpus; pass query= or all_records=True to confirm."
            )
        query_params: dict[str, Any] = {"format": "jsonl", **filter_params}
        if stripped:
            query_params["q"] = stripped
        if params is not None:
            query_params.update(params)
        path = f"{self.path}?{urlencode(query_params, doseq=True)}"
        return await self._client.download(
            path, dest, headers={"Accept": "application/x-jsonlines"}
        )


__all__ = ["AuthoritiesResource"]
