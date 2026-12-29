"""Resource base shared by the Semantic Scholar resources.

The Academic Graph names its query parameters close to the bibliofabric
defaults: ``query`` for free text, ``limit`` for page size, ``offset``
for paging, and ``fields`` for field selection, so the shared
:class:`SEMANTICSCHOLAR_DIALECT` needs few overrides. The other
adjustments live here: record ids keep their prefix and case
(``DOI:10.1/x``, ``ARXIV:2106.15928``) and travel percent-encoded as one
path segment on every route, ``batch_get`` posts ``{path}/batch`` bodies
(the API batches records only through POST), and ``exists()`` uses
``GET`` because the gateway answers ``HEAD`` with 405.
"""

import logging
from collections.abc import Mapping, Sequence
from http import HTTPStatus
from typing import Any, ClassVar, override
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import (
    Resource,
    attached_request,
    validate_model,
)
from bibliofabric.exceptions import (
    APIError,
    ConfigurationError,
    NotFoundError,
)
from bibliofabric.paging import Page

from ..dialect import SEARCH_WINDOW_MAX, SEMANTICSCHOLAR_DIALECT

logger = logging.getLogger(__name__)

#: ``POST /paper/batch`` answers 400 with this message when every id of the
#: call is unknown.
NO_VALID_IDS_MESSAGE = "no valid paper ids given"

#: Words of a 400 message that blame the size of the call.
_SIZE_CAP_MARKERS = ("too large", "too big", "size", "exceed", "10 mb")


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


def request_fields(
    select: Sequence[str] | None, params: Mapping[str, Any] | None
) -> list[str]:
    """Return the fields one call asks for: ``select``, else ``params[fields]``."""
    if select:
        return [field.strip() for field in select]
    fields = (params or {}).get("fields")
    if isinstance(fields, str):
        return [field.strip() for field in fields.split(",")]
    return []


def _error_text(error: APIError) -> str:
    """Return the message of an error body in lower case."""
    body = error.body
    if isinstance(body, str):
        return body.lower()
    if isinstance(body, dict):
        return " ".join(str(value) for value in body.values()).lower()
    return error.response.text.lower() if error.response is not None else ""


def _blames_size(status: HTTPStatus, text: str) -> bool:
    """Return whether an error status or message blames the size of the call."""
    if status == HTTPStatus.REQUEST_ENTITY_TOO_LARGE:
        return True
    return status == HTTPStatus.BAD_REQUEST and any(
        marker in text for marker in _SIZE_CAP_MARKERS
    )


async def fetch_list_page[E: BaseModel](
    client: Any,
    path: str,
    model: type[E],
    *,
    select: Sequence[str] | None = None,
    page_size: int | None = None,
    offset: int | None = None,
    query: str | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> Page[E]:
    """Fetch one ``{data, next, offset}`` page from a sub-list route.

    The citations, references, author-papers, and patent-search routes
    share this envelope. ``select`` travels as the API's ``fields``
    parameter and ``page_size`` as ``limit``. ``total`` exists only on
    search routes; this helper reports ``None`` when the envelope lacks it.
    """
    params: dict[str, Any] = dict(extra_params or {})
    if select:
        params["fields"] = ",".join(select)
    if page_size is not None:
        params["limit"] = page_size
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
    """Base client for Academic Graph resources: dialect and id handling.

    ``batch_get`` sends the records of each chunk as one
    ``POST {path}/batch`` body of ``{"ids": [...]}``. The record model has
    no ``id`` field, so ``id_field`` names the field the results are
    keyed by (``paper_id``, ``author_id``); ``batch_get(field="id")``
    resolves it through :meth:`_record_keys`. A chunk the route refuses
    for its size is asked again in halves.
    """

    dialect = SEMANTICSCHOLAR_DIALECT
    id_field: ClassVar[str] = "id"

    @override
    def _batch_chunk_cap(self) -> int:
        """Cap ``batch_get`` chunks at the POST route's id limit.

        The search dialect caps pages at 100 records, but the POST batch
        route accepts far more ids per call; ``batch_size`` (500 papers,
        1000 authors) is the API limit.
        """
        return self.batch_size

    @override
    def _window_violation(self, offset: int, size: int) -> str | None:
        """Return the cap message when ``offset + size`` reaches the window.

        The Academic Graph search routes answer HTTP 400 with
        ``offset + limit must be < 10000``, so the whole window is checked,
        not the start offset alone. An explicit ``search(page=...)`` past
        the cap raises; ``iterate()`` and ``collect()`` stop cleanly with a
        warning before the failing page.
        """
        if offset + size >= SEARCH_WINDOW_MAX:
            return (
                f"Semantic Scholar caps {self._search_path(None)} at "
                f"offset + page size < {SEARCH_WINDOW_MAX} "
                f"(requested {offset} + {size}); narrow the filters or use "
                "the bulk token route where the API provides one "
                "(papers: iterate()/bulk_iterate())."
            )
        if self.dialect.max_offset is not None and offset > self.dialect.max_offset:
            return (
                f"Requested offset {offset} exceeds QueryDialect.max_offset "
                f"({self.dialect.max_offset})."
            )
        return None

    @override
    def _normalize_id(self, value: str) -> str:
        """Unwrap site URLs; every other id keeps its prefix and case."""
        return strip_site_url(value)

    @override
    def _record_keys(self, entity: E, field: str) -> list[str]:
        """Key records by ``id_field`` when the caller leaves ``field="id"``."""
        return super()._record_keys(entity, self.id_field if field == "id" else field)

    @override
    async def _fetch_batch_chunk(
        self,
        field: str,
        chunk: list[str],
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> tuple[list[dict[str, Any]], httpx.Response]:
        """POST one ``{path}/batch`` chunk; ``field`` only rides along.

        The route answers a bare array; ``batch_get`` owns deduplication,
        chunking, concurrency, validation, and keying. ``select`` travels
        as the API's ``fields`` query parameter, and ``params`` merges
        into the query string of each chunk. ``field`` is not sent: the
        POST body carries ids, and ``batch_get`` keys the results through
        :meth:`_record_keys`.

        An answer that blames the size of the call (HTTP 413, or a 400
        whose message names the size cap) splits the chunk in two and asks
        again, down to single ids; the records come back in the order of
        the chunk. A 400 ``no valid paper ids given`` means every id of
        the chunk is unknown, and the chunk yields no records.
        """
        if not all(item.strip() for item in chunk):
            raise ConfigurationError("Each id must be a non-empty string.")
        try:
            return await self._post_batch(chunk, select=select, params=params)
        except APIError as error:
            response = error.response
            assert response is not None  # a mapped status error carries its response
            text = _error_text(error)
            if (
                response.status_code == HTTPStatus.BAD_REQUEST
                and NO_VALID_IDS_MESSAGE in text
            ):
                logger.debug(
                    "POST /%s/batch: every id of a %d-id chunk is unknown.",
                    self.path,
                    len(chunk),
                )
                return [], response
            status = HTTPStatus(response.status_code)
            if len(chunk) == 1 or not _blames_size(status, text):
                raise
            logger.debug(
                "POST /%s/batch answered %d for %d ids; asking again in two halves.",
                self.path,
                response.status_code,
                len(chunk),
            )
            middle = len(chunk) // 2
            head, _ = await self._fetch_batch_chunk(
                field, chunk[:middle], select=select, params=params
            )
            tail, tail_response = await self._fetch_batch_chunk(
                field, chunk[middle:], select=select, params=params
            )
            return [*head, *tail], tail_response

    async def _post_batch(
        self,
        chunk: list[str],
        *,
        select: Sequence[str] | None,
        params: Mapping[str, Any] | None,
    ) -> tuple[list[dict[str, Any]], httpx.Response]:
        """Send one ``POST {path}/batch`` for ``chunk`` and return its records."""
        query_params: dict[str, Any] = dict(params or {})
        if select is not None:
            if self.dialect.select_param is None:
                raise ConfigurationError(
                    f"{type(self).__name__} does not support field selection "
                    "(dialect.select_param is None)."
                )
            if select:
                query_params[self.dialect.select_param] = ",".join(select)
        response = await self._client.request(
            "POST",
            f"{self.path}/batch",
            params=query_params or None,
            json={"ids": chunk},
            retry=True,
        )
        body = self._client._parse_body(response)
        records = batch_records(response, body, f"{self.path}/batch")
        return records, response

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
