"""Client for ``wbgetentities``: one entity, a batch of ids, or many ids."""

from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any, cast, override

import httpx

from bibliofabric import OnError, attached_request, unsupported_operation
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError

from ..dialect import ACTION_PATH, MAX_IDS_PER_REQUEST
from ..ids import normalize_wikidata_id
from ..models import Entity
from ..unwrapper import WikidataUnwrapper, is_missing, not_found_error, rejected_id
from .base import WikidataResource, join_values

_VALID_ON_ERROR = frozenset({"raise", "skip"})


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
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split the ``entities`` of a response into records and ``missing`` stubs.

    Both lists follow the order of ``ids``. Ids are resolved through the
    ``redirects`` member first, because the API keys ``entities`` by the
    redirect target. Ids absent from the body land in neither list.
    """
    entities = body.get("entities") if isinstance(body, dict) else None
    targets = redirect_targets(body)
    records: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    for id in ids:
        record = (
            entities.get(targets.get(id, id)) if isinstance(entities, dict) else None
        )
        if isinstance(record, dict):
            (missing if is_missing(record) else records).append(record)
    return records, missing


class EntitiesResource(WikidataResource[Entity]):
    """Client for the ``wbgetentities`` module.

    The API answers at most 50 ids per request (``toomanyvalues`` above 50,
    verified on 2026-11-27). :meth:`batch_get` chunks through
    :class:`~bibliofabric.Resource`; :meth:`iterate_ids` walks an
    unbounded id list one chunk at a time, in order. ``wbgetentities`` has
    no search route, so ``search()``, ``iterate()``, ``collect()``,
    ``first()``, and ``count()`` raise ``ConfigurationError``; use
    ``client.search`` for search text and ``iterate_ids()`` for id lists.
    :meth:`exists` fetches through :meth:`get` because the API has no HEAD
    route.
    """

    path = ACTION_PATH
    model = Entity
    batch_size = MAX_IDS_PER_REQUEST

    # ``wbgetentities`` has no search route; ``iterate_ids`` walks id lists.
    search = unsupported_operation("search", use="client.search.search(query=...)")
    iterate = unsupported_operation(
        "iterate", use="client.search.iterate(query=...) or iterate_ids(ids)"
    )
    collect = unsupported_operation(
        "collect", use="client.search.collect(query=...) or iterate_ids(ids)"
    )
    first = unsupported_operation("first", use="client.search.first(query=...)")
    count = unsupported_operation("count", use="client.search.count(query=...)")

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
        records, _missing = split_entities(body, chunk)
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

    def iterate_ids(
        self,
        ids: Sequence[str],
        *,
        props: Sequence[str] | None = None,
        languages: Sequence[str] | str | None = None,
        sitefilter: Sequence[str] | str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> AsyncIterator[Entity]:
        """Iterate over many ids, fetching up to 50 per request, in order.

        Ids are normalized and deduplicated first. An id the API does not
        know raises ``NotFoundError``; with ``on_error="skip"`` it is dropped
        and recorded in ``failures`` instead. ``props``, ``languages``, and
        ``sitefilter`` pass through to ``wbgetentities``. A redirect id
        yields the entity of its target.
        """
        if on_error not in _VALID_ON_ERROR:
            raise ConfigurationError(
                f"on_error must be 'raise' or 'skip', got {on_error!r}."
            )
        return self._iterate_ids(
            ids,
            props=props,
            languages=languages,
            sitefilter=sitefilter,
            on_error=on_error,
            failures=failures,
        )

    async def _iterate_ids(
        self,
        ids: Sequence[str],
        *,
        props: Sequence[str] | None,
        languages: Sequence[str] | str | None,
        sitefilter: Sequence[str] | str | None,
        on_error: OnError,
        failures: list[ValidationError] | None,
    ) -> AsyncIterator[Entity]:
        unique = list(dict.fromkeys(normalize_wikidata_id(id) for id in ids))
        extra_params: dict[str, Any] = {}
        if props:
            extra_params["props"] = join_values(props)
        if languages is not None:
            extra_params["languages"] = join_values(languages)
        if sitefilter is not None:
            extra_params["sitefilter"] = join_values(sitefilter)
        for start in range(0, len(unique), MAX_IDS_PER_REQUEST):
            unknown: list[dict[str, Any]] = []
            remaining = unique[start : start + MAX_IDS_PER_REQUEST]
            while True:
                body, response = await self._request_ids(remaining, extra_params)
                rejected = rejected_id(body) if on_error == "skip" else None
                if rejected is None or rejected not in remaining:
                    break
                # The API rejects the whole request over one unknown id.
                unknown.append({"id": rejected})
                remaining = [id for id in remaining if id != rejected]
                if not remaining:
                    break
            if remaining:
                unwrapper = cast(WikidataUnwrapper, self._client._unwrapper)
                unwrapper.results(
                    body, request=attached_request(response), response=response
                )  # raises on soft errors
                records, stubs = split_entities(body, remaining)
                unknown.extend(stubs)
            else:
                records = []
            if unknown and on_error != "skip":
                raise not_found_error(
                    str(unknown[0]["id"]),
                    request=attached_request(response),
                    response=response,
                )
            if unknown and failures is not None:
                failures.extend(
                    ValidationError(
                        f'Wikidata has no entity with the ID "{stub["id"]}".',
                        raw=stub,
                        error=not_found_error(str(stub["id"])),
                        request=attached_request(response),
                        response=response,
                    )
                    for stub in unknown
                )
            validated = self._validate_records(
                records,
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            )
            for index in range(len(validated)):
                yield validated[index]


__all__ = ["EntitiesResource"]
