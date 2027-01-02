"""Client for ``wbgetentities`` and ``wbsearchentities``: entities and search."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, cast, override

import httpx
from pydantic import BaseModel

from bibliofabric import BaseApiClient, OnError, attached_request
from bibliofabric._async.resources import _check_on_error
from bibliofabric.concurrency import run_chunks
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.paging import Page, QueryDialect

from ..dialect import ACTION_PATH, MAX_IDS_PER_REQUEST, WIKIDATA_DIALECT
from ..ids import normalize_wikidata_id
from ..models import Entity, EntitySearchResult
from ..unwrapper import WikidataUnwrapper, is_missing, not_found_error, rejected_id
from .base import WikidataResource, join_values


def redirect_targets(body: Any) -> dict[str, str]:
    """Return the ``from -> to`` pairs of a ``wbgetentities`` redirects member.

    With ``redirects=yes`` (the default) the API keys ``entities`` by the
    redirect target, so requested ids must be mapped through this member to
    find their records.
    """
    redirects = body.get("redirects") if isinstance(body, dict) else None
    targets: dict[str, str] = {}
    if isinstance(redirects, list):
        for entry in redirects:
            if not isinstance(entry, dict):
                continue
            source = entry.get("from")
            target = entry.get("to")
            if isinstance(source, str) and isinstance(target, str):
                targets[source] = target
    return targets


def split_entities(
    body: Any, ids: Sequence[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """Split the ``entities`` of a response into records, ``missing`` stubs, and omitted ids.

    All three lists follow the order of ``ids``. Ids are resolved through
    the ``redirects`` member first, because the API keys ``entities`` by the
    redirect target. Ids absent from the body land in the third list.
    """
    entities = body.get("entities") if isinstance(body, dict) else None
    targets = redirect_targets(body)
    records: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    omitted: list[str] = []
    for id in ids:
        record = (
            entities.get(targets.get(id, id)) if isinstance(entities, dict) else None
        )
        if isinstance(record, dict):
            (missing if is_missing(record) else records).append(record)
        else:
            omitted.append(id)
    return records, missing, omitted


class _EntitySearchView(WikidataResource[EntitySearchResult]):
    """``wbsearchentities`` as a framework resource.

    Search records validate against :class:`EntitySearchResult`, while
    entity records validate against ``Entity``; separate views keep one
    model per view so the framework paging machinery is reused unchanged.
    """

    model = EntitySearchResult

    @override
    def _default_params(self) -> Mapping[str, Any]:
        return {
            "action": "wbsearchentities",
            "format": "json",
            "language": "en",
            "uselang": "en",
        }

    def _query_params(
        self,
        *,
        language: str | None = None,
        uselang: str | None = None,
        entity_type: str | None = None,
        strict_language: bool | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Merge the ``wbsearchentities`` extras into one params mapping."""
        query_params: dict[str, Any] = {}
        if language is not None:
            query_params["language"] = language
        if uselang is not None:
            query_params["uselang"] = uselang
        if entity_type is not None:
            query_params["type"] = entity_type
        if strict_language is not None:
            query_params["strictlanguage"] = "true" if strict_language else "false"
        if params is not None:
            query_params.update(params)
        return query_params or None

    @override
    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        language: str | None = None,
        uselang: str | None = None,
        entity_type: str | None = None,
        strict_language: bool | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[EntitySearchResult]:
        """Search entities by label and alias in ``language``."""
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=self._query_params(
                language=language,
                uselang=uselang,
                entity_type=entity_type,
                strict_language=strict_language,
                params=params,
            ),
        )

    @override
    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        language: str | None = None,
        uselang: str | None = None,
        entity_type: str | None = None,
        strict_language: bool | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[EntitySearchResult]:
        """Iterate over search hits, one ``continue`` offset page at a time."""
        return super().iterate(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            limit=limit,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=self._query_params(
                language=language,
                uselang=uselang,
                entity_type=entity_type,
                strict_language=strict_language,
                params=params,
            ),
        )

    @override
    async def collect(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        language: str | None = None,
        uselang: str | None = None,
        entity_type: str | None = None,
        strict_language: bool | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[EntitySearchResult]:
        """Collect :meth:`iterate` output into a list, optionally bounded."""
        return await super().collect(
            filters,
            limit=limit,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=self._query_params(
                language=language,
                uselang=uselang,
                entity_type=entity_type,
                strict_language=strict_language,
                params=params,
            ),
        )

    @override
    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        language: str | None = None,
        uselang: str | None = None,
        entity_type: str | None = None,
        strict_language: bool | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> EntitySearchResult | None:
        """Return the first search hit, or ``None`` when there is none."""
        return await super().first(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=self._query_params(
                language=language,
                uselang=uselang,
                entity_type=entity_type,
                strict_language=strict_language,
                params=params,
            ),
        )


class _EntityGetView(WikidataResource[Entity]):
    """``wbgetentities`` as a framework resource: get, batch, and id walks."""

    path = ACTION_PATH
    model = Entity
    batch_size = MAX_IDS_PER_REQUEST

    @override
    def _record_keys(self, entity: Entity, field: str) -> list[str]:
        """Return the entity id plus the redirect id it answered for.

        A redirected record carries its target as ``id``; the annotation set
        in :meth:`_fetch_batch_chunk` lets :meth:`batch_get` key it under the
        requested id as well.
        """
        keys = super()._record_keys(entity, field)
        redirected_from = (entity.model_extra or {}).get("_redirected_from")
        if isinstance(redirected_from, str):
            keys.append(self._normalize_id(redirected_from))
        return keys

    @override
    def _default_params(self) -> Mapping[str, Any]:
        return {"action": "wbgetentities", "format": "json"}

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        return {"ids": "|".join(values)}

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Entity:
        """Fetch one entity; 404 (``no-such-entity``) raises ``NotFoundError``.

        Args:
            id: Entity id (``Q42``), a URL form, or a ``wbformatentities``
                formatted link.
            select: Pass entity parts as ``select=`` (``labels``,
                ``descriptions``, ``aliases``, ``claims``, ``sitelinks``,
                ``info``, ``datatype``); they map to ``wbgetentities``'s
                ``props``.
            params: Raw ``wbgetentities`` extras: ``languages`` (iterable of
                language codes or a string), ``sitefilter``, ``redirects``
                (``"yes"``/``"no"``, default ``yes``), ``uselang``.
        """
        query_params: dict[str, Any] = {
            **self._default_params(),
            "ids": normalize_wikidata_id(str(id)),
        }
        if select is not None:
            query_params["props"] = join_values(select)
        if params is not None:
            for key, value in params.items():
                query_params[key] = join_values(value) if value is not None else value
        response = await self._client.request("GET", ACTION_PATH, params=query_params)
        body = self._client._parse_body(response)
        unwrapper = cast(WikidataUnwrapper, self._client._unwrapper)
        data = unwrapper.item(
            body, request=attached_request(response), response=response
        )
        return self._validate(
            data, request=attached_request(response), response=response
        )

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the entity exists, ``False`` when it does not.

        ``wbgetentities`` has no HEAD route, so this fetches the entity and
        maps ``NotFoundError`` to ``False``.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

    @override
    async def _fetch_batch_chunk(
        self,
        field: str,
        chunk: list[str],
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> tuple[list[dict[str, Any]], httpx.Response]:
        """Fetch one id chunk.

        An id that the API answers with a ``missing`` stub (a deleted item,
        an unknown lexeme or property) is absent from the result, as the
        :meth:`batch_get` contract says. An id that makes the API reject the
        whole request (``no-such-entity``) raises ``NotFoundError``. A
        redirect id answers with the record of its target, keyed through the
        ``redirects`` member, and stays in the result.
        """
        extra_params: dict[str, Any] = {}
        if select:
            extra_params["props"] = join_values(select)
        body, response = await self._request_ids(chunk, extra_params)
        unwrapper = cast(WikidataUnwrapper, self._client._unwrapper)
        unwrapper.results(
            body, request=attached_request(response), response=response
        )  # raises on soft errors
        records, _missing, _omitted = split_entities(body, chunk)
        redirected_by_target: dict[str, str] = {
            target: source for source, target in redirect_targets(body).items()
        }
        for record in records:
            source = redirected_by_target.get(str(record.get("id", "")))
            if source is not None:
                record["_redirected_from"] = source
        return records, response

    async def _request_ids(
        self, ids: Sequence[str], extra_params: Mapping[str, Any]
    ) -> tuple[Any, httpx.Response]:
        """GET ``wbgetentities`` for ``ids``; soft errors are not raised here."""
        response = await self._client.request(
            "GET",
            ACTION_PATH,
            params={**self._default_params(), **extra_params, "ids": "|".join(ids)},
        )
        return self._client._parse_body(response), response

    @staticmethod
    def _strip_redirect_marker(entity: Entity) -> Entity:
        """Remove the internal redirect annotation from the entity surface.

        ``_redirected_from`` exists only so :meth:`batch_get` can key a
        redirected record under the requested id; it must not read as API
        data in ``model_extra``.
        """
        if entity.__pydantic_extra__ is not None:
            entity.__pydantic_extra__.pop("_redirected_from", None)
        return entity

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
    ) -> dict[str, Entity]:
        """Fetch entities for many ids in bounded, concurrent chunks.

        Keying and chunking come from the framework; the redirect marker
        used for keying is stripped from the returned entities.
        """
        result = await super().batch_get(
            ids,
            field=field,
            select=select,
            batch_size=batch_size,
            concurrency=concurrency,
            on_error=on_error,
            failures=failures,
            params=params,
        )
        return {
            key: self._strip_redirect_marker(entity) for key, entity in result.items()
        }

    @staticmethod
    def _missing_validation_error(
        stub: dict[str, Any], response: httpx.Response
    ) -> ValidationError:
        """Build the ``ValidationError`` recorded for a skipped missing entity."""
        entity_id = str(stub["id"])
        return ValidationError(
            f'Wikidata has no entity with the ID "{entity_id}".',
            raw=stub,
            error=not_found_error(entity_id),
            request=attached_request(response),
            response=response,
        )

    async def _fetch_ids_once(
        self,
        chunk: list[str],
        *,
        extra_params: Mapping[str, Any],
        on_error: OnError,
        collect_failures: bool,
    ) -> tuple[list[Entity], list[ValidationError], str | None]:
        """Request one id chunk once, returning entities, failures, and any rejected id."""
        body, response = await self._request_ids(chunk, extra_params)
        rejected = rejected_id(body) if on_error == "skip" else None
        if rejected is not None and rejected in chunk:
            chunk_failures = (
                [self._missing_validation_error({"id": rejected}, response)]
                if collect_failures
                else []
            )
            return [], chunk_failures, rejected

        unwrapper = cast(WikidataUnwrapper, self._client._unwrapper)
        unwrapper.results(
            body, request=attached_request(response), response=response
        )  # raises on soft errors
        records, stubs, omitted = split_entities(body, chunk)
        unknown: list[dict[str, Any]] = [
            *stubs,
            *({"id": entity_id} for entity_id in omitted),
        ]
        if unknown and on_error != "skip":
            raise not_found_error(
                str(unknown[0]["id"]),
                request=attached_request(response),
                response=response,
            )
        chunk_failures = (
            [self._missing_validation_error(stub, response) for stub in unknown]
            if unknown and collect_failures
            else []
        )
        validated = self._validate_records(
            records,
            on_error=on_error,
            failures=chunk_failures if collect_failures else None,
            request=attached_request(response),
            response=response,
        )
        return validated, chunk_failures, None

    async def _bisect_ids(
        self,
        ids: list[str],
        *,
        extra_params: Mapping[str, Any],
        on_error: OnError,
        collect_failures: bool,
        effective_concurrency: int,
    ) -> tuple[list[Entity], list[ValidationError]]:
        """Resolve ``ids`` by bisecting failing sub-chunks through ``run_chunks``."""
        mid = len(ids) // 2
        slots: list[list[str] | tuple[list[Entity], list[ValidationError]]] = [
            part for part in (ids[:mid], ids[mid:]) if part
        ]

        async def probe(
            subchunk: list[str],
        ) -> tuple[list[Entity], list[ValidationError], str | None]:
            return await self._fetch_ids_once(
                subchunk,
                extra_params=extra_params,
                on_error=on_error,
                collect_failures=collect_failures,
            )

        while True:
            pending_indices: list[int] = []
            pending_chunks: list[list[str]] = []
            for idx, slot in enumerate(slots):
                if isinstance(slot, list):
                    pending_indices.append(idx)
                    pending_chunks.append(slot)
            if not pending_chunks:
                break
            outcomes = await run_chunks(
                probe,
                pending_chunks,
                concurrency=effective_concurrency,
                default_concurrency=self._client.settings.max_concurrency,
            )
            outcome_by_index = dict(zip(pending_indices, outcomes, strict=True))
            next_slots: list[
                list[str] | tuple[list[Entity], list[ValidationError]]
            ] = []
            for idx, slot in enumerate(slots):
                if not isinstance(slot, list):
                    next_slots.append(slot)
                    continue
                entities, sub_failures, rejected = outcome_by_index[idx]
                if rejected is None:
                    next_slots.append((entities, sub_failures))
                    continue
                if sub_failures:
                    next_slots.append(([], sub_failures))
                remaining = [entity_id for entity_id in slot if entity_id != rejected]
                if remaining:
                    split = len(remaining) // 2
                    next_slots.extend(
                        part for part in (remaining[:split], remaining[split:]) if part
                    )
            slots = next_slots

        all_entities: list[Entity] = []
        all_failures: list[ValidationError] = []
        for slot in slots:
            if not isinstance(slot, list):
                entities, sub_failures = slot
                all_entities.extend(entities)
                all_failures.extend(sub_failures)
        return all_entities, all_failures

    async def _fetch_chunk(
        self,
        chunk: list[str],
        *,
        extra_params: Mapping[str, Any],
        on_error: OnError,
        collect_failures: bool,
        effective_concurrency: int,
    ) -> tuple[list[Entity], list[ValidationError]]:
        """Fetch one chunk, retrying once on a single unknown id and bisecting after."""
        entities, chunk_failures, rejected = await self._fetch_ids_once(
            chunk,
            extra_params=extra_params,
            on_error=on_error,
            collect_failures=collect_failures,
        )
        if rejected is None:
            return entities, chunk_failures

        remaining = [entity_id for entity_id in chunk if entity_id != rejected]
        if not remaining:
            return [], chunk_failures

        # First no-such-entity: strip the single rejected id and retry once.
        entities, retry_failures, rejected = await self._fetch_ids_once(
            remaining,
            extra_params=extra_params,
            on_error=on_error,
            collect_failures=collect_failures,
        )
        chunk_failures.extend(retry_failures)
        if rejected is None:
            return entities, chunk_failures

        remaining = [entity_id for entity_id in remaining if entity_id != rejected]
        if not remaining:
            return [], chunk_failures

        # Second no-such-entity in the same chunk: bisect remaining ids.
        bisected_entities, bisected_failures = await self._bisect_ids(
            remaining,
            extra_params=extra_params,
            on_error=on_error,
            collect_failures=collect_failures,
            effective_concurrency=effective_concurrency,
        )
        chunk_failures.extend(bisected_failures)
        return bisected_entities, chunk_failures

    async def _iterate_ids(
        self,
        ids: Sequence[str],
        *,
        select: Sequence[str] | None,
        languages: Sequence[str] | str | None,
        sitefilter: Sequence[str] | str | None,
        concurrency: int | None,
        on_error: OnError,
        failures: list[ValidationError] | None,
    ) -> AsyncIterator[Entity]:
        unique = list(dict.fromkeys(normalize_wikidata_id(id) for id in ids))
        extra_params: dict[str, Any] = {}
        if select:
            extra_params["props"] = join_values(select)
        if languages is not None:
            extra_params["languages"] = join_values(languages)
        if sitefilter is not None:
            extra_params["sitefilter"] = join_values(sitefilter)
        effective_concurrency = (
            self._client.settings.max_concurrency
            if concurrency is None
            else concurrency
        )
        chunks = [
            unique[start : start + MAX_IDS_PER_REQUEST]
            for start in range(0, len(unique), MAX_IDS_PER_REQUEST)
        ]
        collect_failures = failures is not None

        async def fetch_chunk(
            chunk: list[str],
        ) -> tuple[list[Entity], list[ValidationError]]:
            return await self._fetch_chunk(
                chunk,
                extra_params=extra_params,
                on_error=on_error,
                collect_failures=collect_failures,
                effective_concurrency=effective_concurrency,
            )

        for window_start in range(0, len(chunks), effective_concurrency):
            window = chunks[window_start : window_start + effective_concurrency]
            window_outputs = await run_chunks(
                fetch_chunk,
                window,
                concurrency=effective_concurrency,
                default_concurrency=self._client.settings.max_concurrency,
            )
            for validated, chunk_failures in window_outputs:
                if failures is not None and chunk_failures:
                    failures.extend(chunk_failures)
                for index in range(len(validated)):
                    yield self._strip_redirect_marker(validated[index])


class EntitiesResource:
    """Client for the ``wbgetentities`` and ``wbsearchentities`` modules.

    ``get()``, ``exists()``, ``batch_get()``, and ``iterate_ids()`` read
    entities; ``search()``, ``iterate()``, ``collect()``, and ``first()``
    search them by label and alias. The API answers at most 50 ids per
    request (``toomanyvalues`` above 50), so
    :meth:`batch_get` chunks, and :meth:`iterate_ids` walks an unbounded id
    list one chunk at a time, in order. ``count()`` raises
    ``ConfigurationError`` because search answers carry no total, and
    :meth:`exists` fetches through :meth:`get` because the API has no HEAD
    route.
    """

    path = ACTION_PATH
    dialect: QueryDialect = WIKIDATA_DIALECT
    batch_size = MAX_IDS_PER_REQUEST

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource on a ``WikidataClient``."""
        self._client = client
        self._get_view = _EntityGetView(client)
        self._search_view = _EntitySearchView(client)

    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Not supported: ``wbsearchentities`` reports no total."""
        raise ConfigurationError(
            "Wikidata search does not report a total, so count() is not supported."
        )

    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        language: str | None = None,
        uselang: str | None = None,
        entity_type: str | None = None,
        strict_language: bool | None = None,
        page: int | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[EntitySearchResult]:
        """Search entities by label and alias in ``language``.

        Args:
            query: The search text.
            language: Code to search in (default ``en``).
            uselang: Language of the result labels (default ``en``).
            entity_type: ``item``, ``property``, or ``lexeme``.
            strict_language: Search only in ``language``.
            params: Raw ``wbsearchentities`` extras, for example
                ``{"continue": 10}``.

        Returns:
            One page of :class:`~bibliofabric.wikidata.EntitySearchResult`
            records. The response carries no total, so ``Page.total`` is
            ``None``.
        """
        return await self._search_view.search(
            filters,
            query=query,
            language=language,
            uselang=uselang,
            entity_type=entity_type,
            strict_language=strict_language,
            page=page,
            page_size=page_size,
            params=params,
        )

    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        language: str | None = None,
        uselang: str | None = None,
        entity_type: str | None = None,
        strict_language: bool | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[EntitySearchResult]:
        """Iterate over search hits, one ``continue`` offset page at a time.

        Accepts the same search parameters as :meth:`search`. The API
        reports no total; iteration stops on an empty page or at ``limit``.
        """
        return self._search_view.iterate(
            filters,
            query=query,
            language=language,
            uselang=uselang,
            entity_type=entity_type,
            strict_language=strict_language,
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
        language: str | None = None,
        uselang: str | None = None,
        entity_type: str | None = None,
        strict_language: bool | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[EntitySearchResult]:
        """Collect :meth:`iterate` output into a list, optionally bounded."""
        return await self._search_view.collect(
            filters,
            limit=limit,
            query=query,
            language=language,
            uselang=uselang,
            entity_type=entity_type,
            strict_language=strict_language,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        language: str | None = None,
        uselang: str | None = None,
        entity_type: str | None = None,
        strict_language: bool | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> EntitySearchResult | None:
        """Return the first search hit, or ``None`` when there is none."""
        return await self._search_view.first(
            filters,
            query=query,
            language=language,
            uselang=uselang,
            entity_type=entity_type,
            strict_language=strict_language,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Entity:
        """Fetch one entity; 404 (``no-such-entity``) raises ``NotFoundError``.

        Args:
            id: Entity id (``Q42``), a URL form, or a ``wbformatentities``
                formatted link.
            select: Pass entity parts as ``select=`` (``labels``,
                ``descriptions``, ``aliases``, ``claims``, ``sitelinks``,
                ``info``, ``datatype``); they map to ``wbgetentities``'s
                ``props``.
            params: Raw ``wbgetentities`` extras: ``languages`` (iterable of
                language codes or a string), ``sitefilter``, ``redirects``
                (``"yes"``/``"no"``, default ``yes``), ``uselang``.
        """
        return await self._get_view.get(id, select=select, params=params)

    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the entity exists, ``False`` when it does not.

        ``wbgetentities`` has no HEAD route, so this fetches the entity and
        maps ``NotFoundError`` to ``False``.
        """
        return await self._get_view.exists(id)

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
    ) -> dict[str, Entity]:
        """Fetch entities for many ids in bounded, concurrent chunks.

        Ids are normalized and deduplicated, split into chunks of at most 50
        (the Action API's ``toomanyvalues`` limit), fetched concurrently, and
        returned keyed by normalized id. An id the API answers with a
        ``missing`` stub is absent from the result; a redirect id is keyed
        under the requested id and answers the entity of its target.
        """
        return await self._get_view.batch_get(
            ids,
            field=field,
            select=select,
            batch_size=batch_size,
            concurrency=concurrency,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    def iterate_ids(
        self,
        ids: Sequence[str],
        *,
        select: Sequence[str] | None = None,
        languages: Sequence[str] | str | None = None,
        sitefilter: Sequence[str] | str | None = None,
        concurrency: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> AsyncIterator[Entity]:
        """Iterate over many ids, fetching up to 50 per request, in order.

        Ids are normalized and deduplicated first. Chunks run in bounded
        windows of ``concurrency`` (or ``settings.max_concurrency`` when
        ``None``), yielding entities in input order and stopping before
        later windows if iteration breaks early. An id the API does not
        know raises ``NotFoundError``; this covers ids the API answers with
        a ``missing`` stub and ids a successful response omits. With
        ``on_error="skip"`` such an id is dropped and recorded in
        ``failures`` instead; if a chunk hits a second ``no-such-entity``
        error, the remaining ids are bisected concurrently until each
        sub-chunk resolves. ``select``, ``languages``, and ``sitefilter``
        pass through to ``wbgetentities``. A redirect id yields the entity
        of its target.
        """
        _check_on_error(on_error)
        if concurrency is not None and concurrency <= 0:
            raise ConfigurationError(
                f"concurrency must be positive, got {concurrency}."
            )
        return self._get_view._iterate_ids(
            ids,
            select=select,
            languages=languages,
            sitefilter=sitefilter,
            concurrency=concurrency,
            on_error=on_error,
            failures=failures,
        )


__all__ = ["EntitiesResource"]
