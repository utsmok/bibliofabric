"""Resource base shared by the Semantic Scholar resources.

The Academic Graph names its query parameters close to the bibliofabric
defaults: ``query`` for free text, ``limit`` for page size, ``offset`` for
paging, and ``fields`` for field selection, so the shared
:class:`SEMANTICSCHOLAR_DIALECT` needs few overrides. The other
adjustments live here: record ids keep their prefix and case
(``DOI:10.1/x``, ``ARXIV:2106.15928``) and travel percent-encoded as one
path segment on every route, ``batch_get`` is disabled because the API
batches through POST, and ``exists()`` uses ``GET`` because the gateway
answers ``HEAD`` with 405.
"""

from collections.abc import Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import (
    OnError,
    Resource,
    attached_request,
    validate_model,
)
from bibliofabric.exceptions import (
    APIError,
    ConfigurationError,
    NotFoundError,
    ValidationError,
)
from bibliofabric.paging import Page

from ..dialect import SEARCH_WINDOW_MAX, SEMANTICSCHOLAR_DIALECT


def id_path(id: str) -> str:
    """Return ``id`` percent-encoded as one segment of a URL path.

    The resource base encodes the id of ``get()`` the same way, so every
    route accepts the same id forms. An id with characters that would
    otherwise change the path, such as ``URL:https://example.org/paper``,
    stays one segment.
    """
    text = str(id).strip()
    if not text:
        raise ConfigurationError("The id must be a non-empty string.")
    return quote(text, safe="")


_SITE_URL_PREFIXES = (
    "https://www.semanticscholar.org/",
    "http://www.semanticscholar.org/",
    "https://semanticscholar.org/",
    "http://semanticscholar.org/",
)


def strip_site_url(value: str) -> str:
    """Return the id from a semanticscholar.org paper or author URL.

    The id is the last path segment: the hex id of a paper URL
    (``/paper/<slug>/<id>``) or the numeric id of an author URL
    (``/author/<slug>/<id>``). Any other value comes back stripped but
    otherwise unchanged, so prefixed ids such as ``URL:https://example.org``
    are never touched.
    """
    text = value.strip()
    for prefix in _SITE_URL_PREFIXES:
        if text.lower().startswith(prefix):
            path = text[len(prefix) :].split("?", 1)[0].split("#", 1)[0]
            segments = [segment for segment in path.split("/") if segment]
            if segments:
                return segments[-1]
    return text


def batch_records(response: httpx.Response, body: Any, route: str) -> list[Any]:
    """Return the records of a batch POST body.

    The batch routes answer a bare array that keeps the position of an
    unknown id with ``null``; those entries are dropped. A body that is
    not an array is an upstream fault and raises :class:`APIError`.
    """
    if not isinstance(body, list):
        raise APIError(
            f"POST /{route} answered without a record list.",
            body=body,
            request=attached_request(response),
            response=response,
        )
    return [record for record in body if record is not None]


async def fetch_list_page[E: BaseModel](
    client: Any,
    path: str,
    model: type[E],
    *,
    fields: Sequence[str] | None = None,
    limit: int | None = None,
    offset: int | None = None,
    query: str | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> Page[E]:
    """Fetch one ``{data, next, offset}`` page from a sub-list route.

    The citations, references, author-papers, and patent-search routes
    share this envelope. ``total`` exists only on search routes; this
    helper reports ``None`` when the envelope lacks it.
    """
    params: dict[str, Any] = dict(extra_params or {})
    if fields:
        params["fields"] = ",".join(fields)
    if limit is not None:
        params["limit"] = limit
    if offset is not None:
        params["offset"] = offset
    if query is not None:
        params["query"] = query
    response = await client.request("GET", path, params=params)
    body = client._parse_body(response)
    unwrapper = client._unwrapper
    records = unwrapper.results(body)
    results = [
        validate_model(
            model, record, request=attached_request(response), response=response
        )
        for record in records
    ]
    return Page(
        results=results,
        total=unwrapper.total(body),
        next_cursor=unwrapper.next_cursor(body),
        page=None,
        meta=unwrapper.meta(body),
    )


class SemanticScholarResource[E: BaseModel](Resource[E]):
    """Base client for Academic Graph resources: dialect and id handling."""

    dialect = SEMANTICSCHOLAR_DIALECT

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
        offset = query_params.get(self.dialect.offset_param)
        size = query_params.get(self.dialect.page_size_param)
        if (
            isinstance(offset, int)
            and isinstance(size, int)
            and offset + size >= SEARCH_WINDOW_MAX
        ):
            raise ConfigurationError(
                f"Requested offset {offset} with page size {size} reaches the "
                f"API cap: offset + limit must stay below {SEARCH_WINDOW_MAX}."
            )
        return query_params

    @override
    def _normalize_id(self, value: str) -> str:
        """Unwrap site URLs; every other id keeps its prefix and case."""
        return strip_site_url(value)

    @override
    async def batch_get(
        self,
        ids: Sequence[str],
        *,
        field: str = "id",
        select: Sequence[str] | None = None,
        batch_size: int | None = None,
        concurrency: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, E]:
        """Not supported; the API batches records only through ``batch()``."""
        raise ConfigurationError(
            f"{type(self).__name__}.batch_get is disabled; use batch(ids=...) instead."
        )

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when ``id`` exists; 404 returns ``False``.

        Uses ``GET`` because the API gateway answers ``HEAD`` with 405.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True


__all__ = [
    "SemanticScholarResource",
    "batch_records",
    "fetch_list_page",
    "id_path",
    "strip_site_url",
]
