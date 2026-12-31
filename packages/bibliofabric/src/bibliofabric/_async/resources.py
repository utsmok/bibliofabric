"""Generic typed resource client over a ``BaseApiClient``.

Subclass :class:`Resource` per endpoint: declare ``path``, ``model``, and
``dialect``, then override the hook methods where the API deviates from the
defaults (filter syntax, sort format, batch parameter shape, constant query
parameters, list route, id handling).
"""

import logging
from collections.abc import (
    AsyncIterator,
    Callable,
    Generator,
    Mapping,
    Sequence,
)
from contextlib import contextmanager
from http import HTTPStatus
from types import GenericAlias
from typing import Any, ClassVar, Literal, NoReturn, cast
from urllib.parse import quote

import httpx
from pydantic import (
    AliasChoices,
    AliasPath,
    BaseModel,
    TypeAdapter,
    ValidationError as PydanticValidationError,
)

from ..exceptions import (
    APIError,
    BibliofabricError,
    ConfigurationError,
    NotFoundError,
    ValidationError,
    _attach_response,
    attached_request,
    validate_model,
)
from ..filters import serialize_filter_params
from ..paging import Page, QueryDialect
from ..unwrap import ResponseUnwrapper
from ._concurrency import maybe_await, run_bounded
from .client import BaseApiClient

logger = logging.getLogger(__name__)

OnError = Literal["raise", "skip"]
_VALID_ON_ERROR = frozenset({"raise", "skip"})


def _check_on_error(on_error: OnError) -> None:
    if on_error not in _VALID_ON_ERROR:
        raise ConfigurationError(
            f"on_error must be 'raise' or 'skip', got {on_error!r}."
        )


def _effective_page_size(dialect: QueryDialect, page_size: int | None) -> int:
    """Return the page size a request sends: clamped to the dialect bounds.

    Shared by ``_search_params`` and the ``iterate()`` cap pre-check, so both
    reason about the same window.
    """
    size = (
        dialect.default_page_size
        if page_size is None
        else min(page_size, dialect.max_page_size)
    )
    if size != 0 and size < dialect.min_page_size:
        # ``0`` is count()'s zero-row page; it never clamps.
        size = dialect.min_page_size
    return size


def _iterate_page_size(
    dialect: QueryDialect,
    page_size: int | None,
    limit: int | None,
) -> int | None:
    """Resolve the initial page size for ``iterate()``, clamping defaults to ``limit``.

    Explicit caller-supplied sizes are left untouched. Unpaged dialects
    (``page_size_param is None``) stay ``None`` so ``_search_params`` does not
    raise ``ConfigurationError``. Otherwise, resolve from
    ``dialect.iterate_page_size`` (falling back to ``dialect.default_page_size``)
    and clamp to ``limit`` when ``limit`` is positive; dialect bounds
    (``min_page_size`` and ``max_page_size``) are enforced by
    ``_effective_page_size``.
    """
    if page_size is not None:
        return page_size
    if dialect.page_size_param is None:
        return None
    base = (
        dialect.iterate_page_size
        if dialect.iterate_page_size is not None
        else dialect.default_page_size
    )
    if limit is not None and limit > 0:
        return min(base, limit)
    return base


def _alias_keys(alias: object) -> tuple[str, ...]:
    """Field-name keys a pydantic alias can match in a raw record.

    Covers plain string aliases and ``AliasChoices``/``AliasPath`` (by their
    first path component, the key a flat record actually carries).
    """
    if isinstance(alias, str):
        return (alias,)
    if isinstance(alias, AliasChoices):
        return tuple(
            str(choice.path[0]) if isinstance(choice, AliasPath) else choice
            for choice in alias.choices
        )
    if isinstance(alias, AliasPath):
        return (str(alias.path[0]),)
    return ()


async def _fire_on_page(
    on_page: Callable[[int, str | None], Any] | None,
    page_number: int,
    next_cursor: str | None,
) -> None:
    """Invoke an ``on_page`` callback, awaiting its result when awaitable."""
    if on_page is None:
        return
    await maybe_await(on_page(page_number, next_cursor))


def unsupported_operation(
    name: str, *, use: str | None = None
) -> Callable[..., NoReturn]:
    """Build a method that raises :class:`ConfigurationError` when called.

    Assign it in a :class:`Resource` subclass for an inherited entry
    point the upstream route cannot serve, for example
    ``get = unsupported_operation("get", use="search() or iterate()")``.
    The message names the class and the method, and ``use`` when given.
    """
    hint = f" Use {use} instead." if use else ""

    def _unsupported(self: Any, *args: Any, **kwargs: Any) -> NoReturn:
        raise ConfigurationError(
            f"{type(self).__name__} does not support {name}(): "
            f"the upstream API has no route for it.{hint}"
        )

    return _unsupported


async def _walk_pages[E](
    fetch_page: Callable[[str | None], Any],
    validate: Callable[[Any], E | None],
    *,
    start: str | None = None,
    limit: int | None = None,
    on_page: Callable[[int, str | None], Any] | None = None,
) -> AsyncIterator[E]:
    """Walk a custom paged route, yielding validated records.

    Internal helper for resources whose paging does not fit
    :class:`QueryDialect` (a cursor in the path, a custom envelope). Pass
    ``fetch_page`` to fetch one page and return ``(records, next_cursor)``,
    where ``next_cursor`` is the state the next call resumes from, ``None``
    when the route is exhausted, and ``validate`` to turn one raw record
    into an entity, returning ``None`` to skip it. The walk stops at
    ``limit`` entities, on an empty page, or when ``next_cursor`` is
    ``None``; ``on_page(page_number, next_cursor)`` checkpoints progress.
    """
    if limit is not None and limit < 0:
        raise ConfigurationError(f"limit must be >= 0, got {limit}.")
    if limit == 0:
        return
    state = start
    page_number = 0
    fetched = 0
    while True:
        records, next_cursor = await fetch_page(state)
        page_number += 1
        for record in records:
            entity = validate(record)
            if entity is None:
                continue
            yield entity
            fetched += 1
            if limit is not None and fetched >= limit:
                return
        await _fire_on_page(on_page, page_number, next_cursor)
        if not records or next_cursor is None or next_cursor == state:
            return
        state = next_cursor


class Resource[E: BaseModel]:
    """Typed client for one API resource.

    Class attributes:

    - ``path``: endpoint path relative to the client's base URL, e.g. ``"works"``.
      Pass ``path=`` to the constructor for routes bound to a parent id,
      e.g. ``"members/297/works"``.
    - ``model``: the pydantic model a single entity validates against.
    - ``dialect``: the :class:`QueryDialect` of the API (usually shared); may
      also be overridden per instance via ``dialect=``.
    - ``batch_size``: hard cap on the ids per ``batch_get`` chunk; ``0``
      disables ``batch_get``.
    - ``search_method``: ``"GET"`` (default) or ``"POST"``. ``"POST"`` sends
      ``search()``, ``count()``, iteration, and batch chunks as a JSON body
      built by :meth:`_build_search_body` instead of a query string.
      Assign ``unsupported_operation("search")`` (or another inherited name)
      for entry points the route cannot serve.
    """

    path: str
    model: type[E]
    dialect: ClassVar[QueryDialect]
    batch_size: ClassVar[int] = 50
    search_method: ClassVar[Literal["GET", "POST"]] = "GET"
    _list_adapter: ClassVar[TypeAdapter[Any] | None] = None
    _list_adapter_model: ClassVar[type[BaseModel] | None] = None
    _declared_keys: ClassVar[frozenset[str] | None] = None
    _declared_keys_model: ClassVar[type[BaseModel] | None] = None

    def __init__(
        self,
        client: BaseApiClient,
        *,
        path: str | None = None,
        dialect: QueryDialect | None = None,
    ) -> None:
        self._client = client
        if path is not None:
            self.path = path
        if dialect is not None:
            self.__dict__["dialect"] = dialect

    # --- hooks ---------------------------------------------------------

    @property
    def _unwrapper(self) -> ResponseUnwrapper:
        """The unwrapper for this resource's responses.

        Defaults to the client's unwrapper. Override per resource when one
        endpoint speaks a different envelope than the rest of the API.
        """
        return self._client._unwrapper

    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Convert filter criteria into query parameters.

        The default delegates to
        :func:`bibliofabric.filters.serialize_filter_params`: pydantic models
        dump excluding ``None`` fields and using aliases, plain mappings skip
        ``None`` entries, booleans format as lowercase ``"true"``/``"false"``,
        and sequences join with commas. Override for APIs that encode filters
        as a single structured parameter.
        """
        return serialize_filter_params(
            filters, bool_style=self.dialect.bool_param_style
        )

    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Convert a sort request into query parameters.

        The default sends ``<sort_param>: <value>``, joining sequences with a
        comma. Override for APIs that split field and direction into separate
        parameters (e.g. ``{"sort": "score", "order": "desc"}``).
        """
        if self.dialect.sort_param is None:
            return {}
        value = sort if isinstance(sort, str) else ",".join(sort)
        return {self.dialect.sort_param: value}

    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Build the query parameters for one ``batch_get`` chunk.

        The default repeats the key once per value. Override for APIs that
        require an OR-list syntax in a single parameter.
        """
        return {field: list(values)}

    def _default_params(self) -> Mapping[str, Any]:
        """Query parameters sent with every list, ``count()``, and batch request.

        Override for APIs that need a constant parameter on list routes (for
        example Europe PMC's ``format=json``, whose default is XML). Filter
        parameters and caller-supplied ``params`` take precedence.
        """
        return {}

    def _search_path(self, query: str | None) -> str:
        """Return the list route for a search, ``count()``, or batch request.

        The default is :attr:`path`. Override for APIs that carry the query in
        the path instead of a query parameter (for example DOAJ's
        ``/search/journals/{query}``). Overriding this method makes ``query=``
        valid on a dialect whose ``query_param`` is ``None``: the guard checks
        for an override, never ``_search_path(None)``, so a subclass may map
        ``None`` or ``""`` to a wildcard and may reject ``None`` itself.
        ``query`` is ``None`` for ``count()`` without one and for batch chunks.
        """
        return self.path

    def _build_search_body(self, query_params: Mapping[str, Any]) -> Any:
        """Return the JSON body a POST search sends.

        ``query_params`` is exactly what a GET search would send as the query
        string: ``_default_params()``, the serialized filters, the page size,
        the page, offset, or cursor, the query, ``select``, ``sort``, and
        caller ``params``. The default returns the mapping unchanged, so the
        body mirrors the GET parameters. Override to nest or rename keys for
        APIs that read JSON search bodies: NIH RePORTER v2 wraps the filters
        in ``criteria`` and keeps ``offset``, ``limit``, and ``sort_field``
        at the top level, Figshare and CORE v3 take top-level keys, and
        Lens.org nests everything under ``query``.
        """
        return query_params

    async def _search_request(
        self,
        query: str | None,
        query_params: Mapping[str, Any],
        *,
        cursor: str | None = None,
    ) -> httpx.Response:
        """Send one list request for search, count, iteration, and batch chunks.

        ``query_params`` is the mapping a GET search would send as the query
        string. ``search_method="GET"`` sends it as query parameters;
        ``search_method="POST"`` sends ``_build_search_body(query_params)``
        as the JSON body with no query string. Any other value raises
        :class:`ConfigurationError`. ``cursor`` rides the
        ``dialect.cursor_header`` request header when that option is set and
        the cursor is not ``None``; it never appears as a query parameter or
        body key.
        """
        method = self.search_method
        if method not in ("GET", "POST"):
            raise ConfigurationError(
                f"{type(self).__name__} has an invalid search_method {method!r}; "
                'set search_method to "GET" or "POST".'
            )
        headers = self._cursor_headers(cursor)
        if method == "POST":
            return await self._client.request(
                "POST",
                self._search_path(query),
                json=self._build_search_body(query_params),
                headers=headers,
                retry=True,
            )
        return await self._client.request(
            "GET", self._search_path(query), params=query_params, headers=headers
        )

    def _cursor_headers(self, cursor: str | None) -> dict[str, str] | None:
        """Return the request header that carries ``cursor``, or ``None``."""
        header = self.dialect.cursor_header
        if header is not None and cursor is not None:
            return {header: cursor}
        return None

    def _next_cursor(self, response: httpx.Response, body: Any) -> str | None:
        """Return the cursor that continues the paging of one search response.

        ``search()`` and ``_iterate_cursor()`` read the next cursor through
        this hook. When ``dialect.next_cursor_header`` is set, the named
        response header carries the cursor, falling back to the body when the
        header is absent or blank. The default otherwise delegates to the
        client unwrapper's ``next_cursor``. Override for APIs that page
        through the RFC 5988 ``Link`` header instead of the body, for example
        ``parse_link_header(response.headers.get("link")).get("next")``.
        """
        header = self.dialect.next_cursor_header
        if header is not None:
            value = response.headers.get(header)
            if value:
                return value
        return self._unwrapper.next_cursor(body)

    def _batch_chunk_cap(self) -> int:
        """Return the most ids one ``batch_get`` chunk may carry.

        The default fetches a chunk as one search page, so the cap is
        ``dialect.max_page_size``. A resource whose ``_fetch_batch_chunk``
        uses a dedicated batch route overrides this with that route's limit.
        """
        return self.dialect.max_page_size

    def _batch_chunk_size(
        self,
        size: int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Return the ids per ``batch_get`` chunk for one call.

        ``size`` is the caller's ``batch_size`` under the resource's own
        ``batch_size``; the cap is :meth:`_batch_chunk_cap`. A resource
        whose route caps a chunk by the fields it asks for overrides this
        with ``select`` and ``params`` in hand.
        """
        return min(size, self._batch_chunk_cap())

    async def _fetch_batch_chunk(
        self,
        field: str,
        chunk: list[str],
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> tuple[list[dict[str, Any]], httpx.Response]:
        """Fetch raw records for one ``batch_get`` chunk.

        The default issues one search request through
        :meth:`_search_request` (a GET, or a POST body for
        ``search_method="POST"``) using :meth:`_build_batch_params` and
        unwraps records via ``self._unwrapper.results``. Override for APIs that use
        ``POST`` batch bodies (for example Semantic Scholar) or path-encoded
        batch endpoints while inheriting chunking, deduplication, concurrency,
        validation, ``on_error`` handling, and keying from :meth:`batch_get`.
        """
        query_params: dict[str, Any] = {
            **self._default_params(),
            **self._build_batch_params(field, chunk),
        }
        if self.dialect.page_size_param is not None:
            query_params[self.dialect.page_size_param] = len(chunk)
        if select is not None:
            if self.dialect.select_param is None:
                raise ConfigurationError(
                    f"{type(self).__name__} does not support field selection "
                    "(dialect.select_param is None)."
                )
            if select:
                query_params[self.dialect.select_param] = ",".join(select)
        if params is not None:
            query_params.update(params)
        response = await self._search_request(None, query_params)
        with self._unwrap_context(response):
            records = self._unwrapper.results(self._client._parse_body(response))
        return records, response

    def _normalize_id(self, value: str) -> str:
        """Canonicalize an identifier before use in paths, batches, and keys."""
        return value.strip()

    def _record_keys(self, entity: E, field: str) -> list[str]:
        """Return every normalized ``field`` value of ``entity``.

        ``batch_get`` keys each entity by whichever of these values was
        requested, so records carrying several ids (for example deduplicated
        records with many DOIs) land under the id the caller asked for.
        Raises :class:`ConfigurationError` when the record carries no value
        for ``field``; keying by a field the model does not declare is a
        subclass bug, not a data condition. Override when the values live
        somewhere other than ``entity.<field>``.
        """
        value = getattr(entity, field, None)
        if value is None:
            raise ConfigurationError(
                f"{type(self).__name__} cannot batch a {type(entity).__name__} "
                f"by {field!r}: the record carries no value for that field."
            )
        values = value if isinstance(value, list) else [value]
        return [self._normalize_id(str(item)) for item in values if item is not None]

    def _item_path(self, id: str | int) -> str:
        """Return the single-entity path for ``id``, URL-encoding it."""
        normalized = self._normalize_id(str(id))
        if not normalized:
            raise ConfigurationError(
                f"{type(self).__name__}._item_path requires a non-empty id."
            )
        return f"{self.path.rstrip('/')}/{quote(normalized, safe='')}"

    # --- operations ----------------------------------------------------

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E:
        """Fetch one entity by id; 404 raises :class:`NotFoundError`.

        A payload whose unwrapped item carries none of the keys the model
        declares (by name or alias) raises :class:`ValidationError` with the
        request and response attached, instead of validating into a model
        whose every field holds its default.
        """
        query_params: dict[str, Any] = {}
        if select is not None:
            if self.dialect.select_param is None:
                raise ConfigurationError(
                    f"{type(self).__name__} does not support field selection "
                    "(dialect.select_param is None)."
                )
            if select:
                query_params[self.dialect.select_param] = ",".join(select)
        if params is not None:
            query_params.update(params)
        response = await self._client.request(
            "GET",
            self._item_path(id),
            params=query_params or None,
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            data = self._unwrapper.item(body)
        return self._validate(
            data, request=attached_request(response), response=response
        )

    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when ``id`` exists (HTTP HEAD); 404 returns ``False``.

        APIs that do not route HEAD answer 405 or 501; the probe then falls
        back to one ``GET`` of the same path and reads its status.
        """
        try:
            await self._client.request("HEAD", self._item_path(id))
        except NotFoundError:
            return False
        except APIError as error:
            if error.status_code not in (HTTPStatus.METHOD_NOT_ALLOWED, 501):
                raise
            logger.debug(
                "%s has no HEAD route (status %s); falling back to GET for exists().",
                type(self).__name__,
                error.status_code,
            )
            try:
                await self._client.request("GET", self._item_path(id))
            except NotFoundError:
                return False
        return True

    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[E]:
        """Fetch one page of results as a typed :class:`Page`.

        ``params`` is the escape hatch for API extras (facets, ``sample``,
        ``seed``); typed wrappers for them belong on client subclasses.
        Records that fail validation raise :class:`ValidationError` by default,
        or are skipped and recorded in ``failures`` with ``on_error="skip"``.
        """
        _check_on_error(on_error)
        if page_size is not None and page_size < 1:
            raise ConfigurationError(f"page_size must be at least 1, got {page_size}.")
        query_params = self._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )
        response = await self._search_request(query, query_params, cursor=cursor)
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            results = self._validate_records(
                self._unwrapper.results(body),
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            )
            total = self._unwrapper.total(body)
            next_cursor = self._next_cursor(response, body)
            meta = self._unwrapper.meta(body)
        effective_page = page
        if (
            effective_page is None
            and cursor is None
            and (
                self.dialect.offset_param is not None
                or self.dialect.page_param is not None
            )
        ):
            effective_page = self.dialect.page_start
        return Page(
            results=results,
            total=total,
            next_cursor=next_cursor,
            page=effective_page,
            meta=meta,
        )

    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[E]:
        """Iterate over all matching entities.

        Uses cursor paging when ``dialect.cursor_param`` is set, otherwise page
        or offset paging. Stops at ``limit``, on an empty page, or when the
        unwrapper reports no next cursor. ``on_page(page_number, next_cursor)``
        checkpoints progress; passing a saved cursor back via ``cursor=``
        resumes a cursor-mode harvest. A bounded walk without an explicit
        ``page_size`` fetches ``limit``-sized pages (up to the dialect's
        ``iterate_page_size``) instead of full harvest pages. Records that
        fail validation raise :class:`ValidationError`, or are dropped and
        recorded in ``failures`` with ``on_error="skip"``; a dropped record is
        topped up from the next page, so skipping costs extra requests but
        never ends the walk early.
        """
        _check_on_error(on_error)
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        if page_size is not None and page_size < 1:
            raise ConfigurationError(f"page_size must be at least 1, got {page_size}.")
        if (
            cursor is not None
            and self.dialect.cursor_param is None
            and self.dialect.cursor_header is None
        ):
            raise ConfigurationError(
                f"{type(self).__name__} does not support cursor paging "
                "(dialect.cursor_param and dialect.cursor_header are both None)."
            )
        if (
            self.dialect.cursor_param is not None
            or self.dialect.cursor_header is not None
        ):
            return self._iterate_cursor(
                filters=filters,
                query=query,
                sort=sort,
                select=select,
                page_size=page_size,
                limit=limit,
                cursor=cursor,
                on_error=on_error,
                failures=failures,
                on_page=on_page,
                params=params,
            )
        return self._iterate_pages(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            limit=limit,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    async def collect(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[E]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        collected: list[E] = [
            entity
            async for entity in self.iterate(
                filters,
                query=query,
                sort=sort,
                select=select,
                page_size=page_size,
                limit=limit,
                cursor=cursor,
                on_error=on_error,
                failures=failures,
                on_page=on_page,
                params=params,
            )
        ]
        return collected

    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = 1,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E | None:
        """Return the first matching entity, or ``None`` when there is none.

        On a dialect without a page size parameter, the page is fetched at
        the API's natural size whatever ``page_size`` says.
        """
        if self.dialect.page_size_param is None:
            page_size = None
        results = await self.collect(
            filters,
            limit=1,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )
        return results[0] if results else None

    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Return the total number of matching entities, fetching a minimal page."""
        dialect = self.dialect
        cursor = (
            dialect.cursor_start
            if (dialect.cursor_param is not None or dialect.cursor_header is not None)
            and dialect.page_param is None
            and dialect.offset_param is None
            else None
        )
        query_params = self._search_params(
            filters=filters,
            query=query,
            page_size=(
                dialect.count_page_size if dialect.page_size_param is not None else None
            ),
            cursor=cursor,
            params=params,
        )
        response = await self._search_request(query, query_params, cursor=cursor)
        with self._unwrap_context(response):
            total = self._unwrapper.total(self._client._parse_body(response))
        if total is None:
            raise ConfigurationError(
                f"{type(self).__name__}.count() cannot report a total: the "
                "unwrapper returned none for this API. Assign "
                'count = unsupported_operation("count") to opt out.'
            )
        return total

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
        """Fetch entities for many ids in bounded, concurrent chunks.

        Ids are normalized with :meth:`_normalize_id` and deduplicated, split
        into chunks of at most ``batch_size`` (the resource's ``batch_size``
        and :meth:`_batch_chunk_cap` apply either way), fetched
        concurrently, and returned keyed by normalized id. ``concurrency``
        further caps the tasks in flight; ``None`` keeps only the client's
        limiter bound. ``params`` merges into each chunk's query parameters.
        Missing ids are absent from the result. Each entity is keyed by the
        requested ids found among :meth:`_record_keys`. Records that fail
        validation raise :class:`ValidationError` by default, or are skipped
        and recorded in ``failures`` with ``on_error="skip"``.
        """
        _check_on_error(on_error)
        if self.batch_size <= 0:
            raise ConfigurationError(
                f"{type(self).__name__}.batch_get is disabled: the upstream API "
                "has no route that returns many records by id. Call get() per id."
            )
        if isinstance(ids, str):
            raise ConfigurationError(
                "batch_get takes a sequence of ids, not a single string. "
                "Wrap the id in a list, or call get() for one id."
            )
        if batch_size is None:
            size = self.batch_size
        else:
            if batch_size <= 0:
                raise ConfigurationError(
                    f"batch_size must be positive, got {batch_size}."
                )
            size = batch_size
        size = min(size, self.batch_size)
        if concurrency is not None and concurrency <= 0:
            raise ConfigurationError(
                f"concurrency must be positive, got {concurrency}."
            )
        effective_concurrency = (
            self._client.settings.max_concurrency
            if concurrency is None
            else concurrency
        )
        effective_size = self._batch_chunk_size(size, select=select, params=params)
        keys = list(dict.fromkeys(self._normalize_id(value) for value in ids))
        if not keys:
            return {}
        chunks = [
            keys[start : start + effective_size]
            for start in range(0, len(keys), effective_size)
        ]

        async def fetch_chunk(
            chunk: list[str],
        ) -> tuple[dict[str, E], list[ValidationError]]:
            records, response = await self._fetch_batch_chunk(
                field, chunk, select=select, params=params
            )
            requested = set(chunk)
            chunk_results: dict[str, E] = {}
            chunk_failures: list[ValidationError] = []
            entities = self._validate_records(
                records,
                on_error=on_error,
                failures=chunk_failures if failures is not None else None,
                request=attached_request(response),
                response=response,
            )
            for entity in entities:
                for key in self._record_keys(entity, field):
                    if key in requested:
                        chunk_results[key] = entity
            return chunk_results, chunk_failures

        chunk_outputs = await run_bounded(fetch_chunk, chunks, effective_concurrency)
        results: dict[str, E] = {}
        for chunk_results, chunk_failures in chunk_outputs:
            results.update(chunk_results)
            if failures is not None:
                failures.extend(chunk_failures)
        return results

    # --- internals -----------------------------------------------------

    def _window_violation(self, offset: int, size: int) -> str | None:
        """Return why ``offset + size`` exceeds the offset cap, or ``None``.

        One mechanism for every page/offset cap: explicit ``search()`` calls
        raise this message, while ``iterate()`` and ``collect()`` stop
        cleanly and log it as a WARNING. Subclasses override it when the API
        caps the whole window rather than the start offset.
        """
        dialect = self.dialect
        if dialect.window_cap is not None:
            if offset + size > dialect.window_cap:
                return (
                    f"Requested offset {offset} + rows {size} exceeds the "
                    f"offset window cap of {dialect.window_cap} records; use "
                    "iterate() for deep result sets."
                )
            return None
        if dialect.max_offset is not None and offset > dialect.max_offset:
            return (
                f"Requested offset {offset} exceeds QueryDialect.max_offset "
                f"({dialect.max_offset})."
            )
        return None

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
        dialect = self.dialect
        if isinstance(filters, str):
            raise ConfigurationError(
                f"Got a string as filters ({filters!r}). Pass search text as "
                f"query={filters!r}; filters takes a filter model or a mapping."
            )
        if (
            cursor is not None
            and dialect.cursor_param is None
            and dialect.cursor_header is None
        ):
            raise ConfigurationError(
                f"{type(self).__name__} does not support cursor paging "
                "(dialect.cursor_param and dialect.cursor_header are both None)."
            )
        if page is not None and cursor is not None:
            raise ConfigurationError(
                "Pass page or cursor, not both: they address the same result "
                "window in different vocabularies."
            )
        if (
            page is not None
            and dialect.page_param is None
            and dialect.offset_param is None
        ):
            raise ConfigurationError(
                f"{type(self).__name__} does not support page/offset paging "
                "(dialect.page_param and dialect.offset_param are both None)."
            )
        if page_size is not None and dialect.page_size_param is None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support page_size "
                "(dialect.page_size_param is None)."
            )
        if (
            query is not None
            and dialect.query_param is None
            and type(self)._search_path is Resource._search_path
        ):
            raise ConfigurationError(
                f"{type(self).__name__} does not support free-text query "
                "(dialect.query_param is None and _search_path is not overridden)."
            )
        if select is not None and dialect.select_param is None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support field selection "
                "(dialect.select_param is None)."
            )
        if sort is not None and dialect.sort_param is None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support sorting "
                "(dialect.sort_param is None)."
            )
        query_params: dict[str, Any] = {
            **self._default_params(),
            **self._build_filter_params(filters),
        }
        size = _effective_page_size(dialect, page_size)
        if dialect.page_size_param is not None:
            query_params[dialect.page_size_param] = size
        if cursor is not None and dialect.cursor_param is not None:
            query_params[dialect.cursor_param] = cursor
        elif cursor is not None and dialect.cursor_header is not None:
            pass  # The cursor rides the request header; _search_request adds it.
        elif dialect.offset_param is not None or dialect.page_param is not None:
            effective_page = dialect.page_start if page is None else page
            if effective_page < dialect.page_start:
                raise ConfigurationError(
                    f"page must be >= {dialect.page_start}, got {effective_page}."
                )
            offset = (effective_page - dialect.page_start) * size
            violation = self._window_violation(offset, size)
            if violation is not None:
                raise ConfigurationError(violation)
            offset_param = dialect.offset_param
            if offset_param is not None:
                query_params[offset_param] = offset
            else:
                page_param = dialect.page_param
                assert page_param is not None  # narrowed by the elif above
                query_params[page_param] = effective_page
        if query is not None and dialect.query_param is not None:
            query_params[dialect.query_param] = query
        if select and dialect.select_param is not None:
            query_params[dialect.select_param] = ",".join(select)
        if sort is not None:
            query_params.update(self._format_sort(sort))
        if params is not None:
            query_params.update(params)
        return query_params

    def _get_list_adapter(self) -> TypeAdapter[list[E]]:
        cls = type(self)
        adapter = cls.__dict__.get("_list_adapter")
        if adapter is None or cls.__dict__.get("_list_adapter_model") is not self.model:
            list_type: Any = GenericAlias(list, (self.model,))
            adapter = TypeAdapter(list_type)
            cls._list_adapter = adapter
            cls._list_adapter_model = self.model
        return cast(TypeAdapter[list[E]], adapter)

    def _model_keys(self) -> frozenset[str]:
        """Field names and validation aliases the model can match in a record.

        Cached per subclass, like the list adapter. Empty for models that
        declare no fields, which exempts them from the foreign-record guard.
        """
        cls = type(self)
        cached = cls.__dict__.get("_declared_keys")
        if cached is None or cls.__dict__.get("_declared_keys_model") is not self.model:
            keys: set[str] = set()
            for name, field in self.model.model_fields.items():
                keys.add(name)
                keys.update(_alias_keys(field.validation_alias or field.alias))
            cls._declared_keys = frozenset(keys)
            cls._declared_keys_model = self.model
        return cast(frozenset[str], cls._declared_keys)

    def _require_declared_key(
        self,
        record: object,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> None:
        """Raise ``ValidationError`` when ``record`` has no key the model declares.

        Without the guard, a record of foreign shape validates into a model
        whose every field holds its default. Request and response are attached
        so the error names the HTTP call that produced the payload.
        """
        declared = self._model_keys()
        if not declared or not isinstance(record, dict) or record.keys() & declared:
            return
        present = ", ".join(sorted(str(key) for key in record)) or "none"
        raise ValidationError(
            f"Record contains none of the fields declared by "
            f"{self.model.__name__} (got keys: {present}).",
            raw=record,
            error=ValueError(f"no key matches the fields of {self.model.__name__}"),
            model_name=self.model.__name__,
            request=request,
            response=response,
        )

    @contextmanager
    def _unwrap_context(self, response: httpx.Response) -> Generator[None]:
        """Give an unwrapper error the request and response of its call.

        An unwrapper reads only the parsed body, so the error it raises for a
        wrong envelope (``APIError``, ``NotFoundError``, ``RateLimitError``)
        carries no HTTP context. An error raised inside the ``with`` block
        without a response gets ``response`` and its request attached.
        """
        try:
            yield
        except BibliofabricError as error:
            if error.response is None:
                _attach_response(error, response, self._client._redacted_query_params)
            raise

    def _validate(
        self,
        data: dict[str, Any],
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> E:
        self._require_declared_key(data, request=request, response=response)
        return validate_model(self.model, data, request=request, response=response)

    def _validate_records(
        self,
        records: list[dict[str, Any]],
        *,
        on_error: OnError,
        failures: list[ValidationError] | None,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> list[E]:
        """Validate a page or chunk of records.

        Uses the lazily cached ``TypeAdapter(list[E])`` on the ``on_error="raise"``
        fast path, falling back to per-record :meth:`_validate` only when
        validation fails so ``ValidationError.raw`` still carries the offending
        record.
        """
        if not records:
            return []
        if on_error == "raise":
            for record in records:
                self._require_declared_key(record, request=request, response=response)
            try:
                return self._get_list_adapter().validate_python(records)
            except PydanticValidationError:
                for record in records:
                    self._validate(record, request=request, response=response)
                raise  # pragma: no cover
        validated: list[E] = []
        for record in records:
            entity = self._parse_or_handle(
                record,
                on_error=on_error,
                failures=failures,
                request=request,
                response=response,
            )
            if entity is not None:
                validated.append(entity)
        return validated

    def _parse_or_handle(
        self,
        record: dict[str, Any],
        *,
        on_error: OnError,
        failures: list[ValidationError] | None,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> E | None:
        """Validate a record; on failure raise, or skip and record it.

        A record of foreign shape (no key the model declares) is handled like
        any other validation failure: raised, or skipped into ``failures``.
        """
        try:
            self._require_declared_key(record, request=request, response=response)
        except ValidationError as error:
            if on_error == "skip":
                if failures is not None:
                    failures.append(error)
                logger.warning(
                    "Skipping record that matches no field of %s",
                    self.model.__name__,
                )
                return None
            raise
        try:
            return self.model.model_validate(record)
        except PydanticValidationError as error:
            if on_error == "skip":
                if failures is not None:
                    failures.append(
                        ValidationError(
                            f"Failed to validate {self.model.__name__}: {error}",
                            raw=record,
                            error=error,
                            model_name=self.model.__name__,
                            request=request,
                            response=response,
                        )
                    )
                logger.warning(
                    "Skipping record that failed %s validation: %s",
                    self.model.__name__,
                    error,
                )
                return None
            return validate_model(
                self.model, record, request=request, response=response
            )

    async def _emit(
        self,
        records: list[dict[str, Any]],
        *,
        fetched: list[int],
        limit: int | None,
        on_error: OnError,
        failures: list[ValidationError] | None,
        request: httpx.Request | None,
        response: httpx.Response,
    ) -> AsyncIterator[E]:
        """Validate and yield one page's records, stopping at ``limit``.

        Shared by both iterate variants; ``fetched`` is a one-slot counter the
        generator keeps updated so the caller can decide whether the limit
        stopped the walk.
        """
        if on_error == "raise":
            batch = records[: limit - fetched[0]] if limit is not None else records
            entities = self._validate_records(
                batch,
                on_error="raise",
                failures=None,
                request=request,
                response=response,
            )
            for entity in entities:
                yield entity
                fetched[0] += 1
                if limit is not None and fetched[0] >= limit:
                    return
        else:
            for record in records:
                entity = self._parse_or_handle(
                    record,
                    on_error=on_error,
                    failures=failures,
                    request=request,
                    response=response,
                )
                if entity is None:
                    continue
                yield entity
                fetched[0] += 1
                if limit is not None and fetched[0] >= limit:
                    return

    async def _iterate_cursor(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
        query: str | None,
        sort: str | Sequence[str] | None,
        select: Sequence[str] | None,
        page_size: int | None,
        limit: int | None,
        cursor: str | None,
        on_error: OnError,
        failures: list[ValidationError] | None,
        on_page: Callable[[int, str | None], Any] | None,
        params: Mapping[str, Any] | None,
    ) -> AsyncIterator[E]:
        if limit == 0:
            return
        dialect = self.dialect
        page_size = _iterate_page_size(dialect, page_size, limit)
        current = cursor if cursor is not None else dialect.cursor_start
        page_number = 0
        fetched = 0
        while True:
            query_params = self._search_params(
                filters=filters,
                query=query,
                sort=sort,
                select=select,
                page=None,
                page_size=page_size,
                cursor=current,
                params=params,
            )
            response = await self._search_request(query, query_params, cursor=current)
            body = self._client._parse_body(response)
            with self._unwrap_context(response):
                results = self._unwrapper.results(body)
                next_cursor = self._next_cursor(response, body)
            if next_cursor == current:  # Solr-style APIs echo the cursor when exhausted
                next_cursor = None
            page_number += 1
            counter = [fetched]
            async for entity in self._emit(
                results,
                fetched=counter,
                limit=limit,
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            ):
                yield entity
            fetched = counter[0]
            stopped = limit is not None and fetched >= limit
            await _fire_on_page(on_page, page_number, next_cursor)
            if stopped or not results or next_cursor is None:
                return
            current = next_cursor

    async def _iterate_pages(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
        query: str | None,
        sort: str | Sequence[str] | None,
        select: Sequence[str] | None,
        page_size: int | None,
        limit: int | None,
        on_error: OnError,
        failures: list[ValidationError] | None,
        on_page: Callable[[int, str | None], Any] | None,
        params: Mapping[str, Any] | None,
    ) -> AsyncIterator[E]:
        if limit == 0:
            return
        page_size = _iterate_page_size(self.dialect, page_size, limit)
        has_paging = (
            self.dialect.page_param is not None or self.dialect.offset_param is not None
        )
        page = self.dialect.page_start
        fetched = 0
        seen = 0
        previous_records: list[Any] | None = None
        while True:
            if has_paging:
                size = _effective_page_size(self.dialect, page_size)
                offset = (page - self.dialect.page_start) * size
                if self._window_violation(offset, size) is not None:
                    cap = (
                        self.dialect.window_cap
                        if self.dialect.window_cap is not None
                        else self.dialect.max_offset
                    )
                    logger.warning(
                        "%s stopped at the %s-record offset cap after serving "
                        "%d records; the upstream API does not serve records "
                        "past the cap. Call count() first to know whether "
                        "results are truncated.",
                        type(self).__name__,
                        cap,
                        fetched,
                    )
                    return
            query_params = self._search_params(
                filters=filters,
                query=query,
                sort=sort,
                select=select,
                page=page if has_paging else None,
                page_size=page_size,
                params=params,
            )
            response = await self._search_request(query, query_params)
            body = self._client._parse_body(response)
            with self._unwrap_context(response):
                results = self._unwrapper.results(body)
                total = self._unwrapper.total(body)
            if (
                has_paging
                and previous_records is not None
                and results == previous_records
            ):
                logger.warning(
                    "%s stopped on page %d: the page repeats the previous "
                    "page's records, so the upstream API ignores the %s "
                    "parameter and iterating further would loop forever. "
                    "%d records were served before the stop.",
                    type(self).__name__,
                    page,
                    self.dialect.page_param or self.dialect.offset_param,
                    fetched,
                )
                return
            previous_records = results
            seen += len(results)
            counter = [fetched]
            async for entity in self._emit(
                results,
                fetched=counter,
                limit=limit,
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            ):
                yield entity
            fetched = counter[0]
            stopped = limit is not None and fetched >= limit
            await _fire_on_page(on_page, page, None)
            if (
                stopped
                or not has_paging
                or not results
                or (total is not None and seen >= total)
            ):
                return
            page += 1
