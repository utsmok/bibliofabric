"""The PMC ID Converter: resolve the identifiers of articles that are in PMC."""

from collections.abc import Mapping, Sequence
from typing import Any, cast, override

import httpx

from bibliofabric import (
    BaseApiClient,
    OnError,
    Resource,
    attached_request,
    unsupported_operation,
)
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.paging import QueryDialect

from ...config import contact_params, pmc_settings_of
from ...dialect import IDCONV_DIALECT, IDCONV_ID_TYPES, IDCONV_MAX_IDS
from ...ids import IdType, detect_id_type, normalize_id
from ...models import ArticleIds


class ArticlesResource(Resource[ArticleIds]):
    """The ``articles`` route of the ID Converter.

    ``get()`` resolves one id and ``batch_get()`` many, in chunks of at most
    :data:`~bibliofabric.pmc.dialect.IDCONV_MAX_IDS` requested concurrently.
    The id type follows the shape of each id: ``PMC1234567`` is a PMCID, a
    bare number is a PMID, ``10.1234/abc`` is a DOI, and ``NIHMS123456`` is a
    manuscript id. Pass ``field`` to ``batch_get()`` to read bare numbers as
    PMCIDs. One request takes one type, so a batch that mixes types raises
    before any request is sent.
    """

    path = ""
    model = ArticleIds
    dialect = IDCONV_DIALECT
    batch_size = IDCONV_MAX_IDS

    def __init__(
        self,
        client: BaseApiClient,
        *,
        path: str | None = None,
        dialect: QueryDialect | None = None,
    ) -> None:
        super().__init__(client, path=path, dialect=dialect)
        self._warnings: tuple[str, ...] = ()

    @property
    def last_warnings(self) -> tuple[str, ...]:
        """The warnings of the most recent answer, for example a missing ``email``."""
        return self._warnings

    @override
    def _batch_chunk_cap(self) -> int:
        """Return the converter's ceiling; 201 ids in one request answer 400."""
        return IDCONV_MAX_IDS

    @override
    def _default_params(self) -> dict[str, str]:
        """The JSON representation and the ``tool`` and ``email`` contact parameters."""
        return {"format": "json", **contact_params(pmc_settings_of(self._client))}

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, str]:
        """Join the ids with commas and name their type in ``idtype``."""
        return {"ids": ",".join(values), "idtype": field}

    @override
    def _record_keys(self, entity: ArticleIds, field: str) -> list[str]:
        """Key a record by the id the converter echoed.

        The converter echoes every requested id as ``requested-id``, so the
        key is the id the caller sent, whatever id type ``field`` names.
        """
        del field
        requested = entity.requested_id
        if not requested:
            raise ConfigurationError(
                f"{type(self).__name__} cannot key a {type(entity).__name__} "
                "without a requested id."
            )
        return [requested.strip()]

    @override
    async def _fetch_batch_chunk(
        self,
        field: str,
        chunk: list[str],
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> tuple[list[dict[str, Any]], httpx.Response]:
        """Fetch one chunk and drop the records the converter could not resolve.

        A miss comes back as a record whose ``pmcid`` echoes the request and
        whose ``errmsg`` says why; leaving it out makes the id absent from
        the result, as in every ``batch_get``.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support field selection."
            )
        query_params: dict[str, str] = {
            **self._default_params(),
            **self._build_batch_params(field, chunk),
        }
        if params:
            query_params.update(params)
        response = await self._client.request("GET", self.path, params=query_params)
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            records = self._unwrapper.results(body)
        self._warnings = _warnings_of(body)
        return [record for record in records if not record.get("errmsg")], response

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        versions: bool = False,
        show_aiid: bool = False,
        params: Mapping[str, Any] | None = None,
    ) -> ArticleIds:
        """Resolve one id to every identifier PMC holds for the article.

        Args:
            id: A PMCID (``PMC1234567`` or its ``pmc.ncbi.nlm.nih.gov`` URL), a
                PMID (a bare number or its ``pubmed.ncbi.nlm.nih.gov`` URL), a
                DOI, or a manuscript id. A bare number is a PMID, as upstream.
            versions: Ask for the list of article versions.
            show_aiid: Ask for the article instance id of the version shown.
            params: Extra query parameters.

        Raises:
            ConfigurationError: The shape of ``id`` matches no id type, or
                ``select`` is set.
            NotFoundError: The article is not in PMC, or the id is unknown.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support field selection."
            )
        requested = str(id)
        id_type = detect_id_type(requested)
        query: dict[str, Any] = {
            **self._default_params(),
            "ids": normalize_id(requested, id_type),
            "idtype": id_type,
            **_version_params(versions=versions, show_aiid=show_aiid),
            **(params or {}),
        }
        response = await self._client.request("GET", self.path, params=query)
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            record = self._unwrapper.item(body)
        self._warnings = _warnings_of(body)
        article = self._validate(
            record, request=attached_request(response), response=response
        )
        if article.errmsg:
            raise NotFoundError(
                f"PMC ID Converter did not resolve {requested!r}: {article.errmsg}",
                response=response,
                body=body,
            )
        return article

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when ``id`` resolves to an article in PMC."""
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

    @override
    async def batch_get(
        self,
        ids: Sequence[str],
        *,
        field: str | None = None,
        select: Sequence[str] | None = None,
        batch_size: int | None = None,
        concurrency: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
        versions: bool = False,
        show_aiid: bool = False,
    ) -> dict[str, ArticleIds]:
        """Resolve many ids, chunked at 200 and requested concurrently.

        Args:
            ids: Ids of one type, each in any spelling its type accepts.
            field: The id type (``pmcid``, ``pmid``, ``doi``, or ``mid``);
                ``None`` reads it from the shape of the ids.
            select: Not supported; the converter has no field selection.
            batch_size: Ids per request, at most 200.
            concurrency: Requests in flight; ``None`` keeps the client bound.
            on_error: ``raise`` a validation error, or ``skip`` the record.
            failures: List that receives skipped records' errors.
            params: Extra query parameters.
            versions: Ask for the list of article versions.
            show_aiid: Ask for the article instance id.

        Returns:
            The resolved articles keyed by the normalized id that was asked
            for; an id the converter could not resolve is absent.

        Raises:
            ConfigurationError: ``ids`` is one string, names an unknown
                ``field``, or mixes id types.
        """
        if isinstance(ids, str):
            raise ConfigurationError(
                "batch_get takes a sequence of ids, not a single string. "
                "Wrap the id in a list, or call get() for one id."
            )
        kind, normalized = _normalize_batch(ids, field)
        extra = _version_params(versions=versions, show_aiid=show_aiid)
        if params:
            extra = {**extra, **params}
        return await super().batch_get(
            normalized,
            field=kind,
            select=select,
            batch_size=batch_size,
            concurrency=concurrency,
            on_error=on_error,
            failures=failures,
            params=extra or None,
        )

    search = unsupported_operation("search", use="batch_get()")
    """The converter has no search; it resolves ids that are given."""
    iterate = unsupported_operation("iterate", use="batch_get()")
    collect = unsupported_operation("collect", use="batch_get()")
    first = unsupported_operation("first", use="get()")
    count = unsupported_operation("count")


def _normalize_batch(ids: Sequence[str], field: str | None) -> tuple[IdType, list[str]]:
    """Return the id type of a batch and its ids in the spelling that is sent."""
    if field is not None and field not in IDCONV_ID_TYPES:
        raise ConfigurationError(
            f"field must be one of {sorted(IDCONV_ID_TYPES)}, got {field!r}."
        )
    declared = cast("IdType", field) if field is not None else None
    kinds: set[IdType] = set()
    normalized: list[str] = []
    for value in ids:
        kind = declared or detect_id_type(value)
        kinds.add(kind)
        normalized.append(normalize_id(value, kind))
    if len(kinds) > 1:
        raise ConfigurationError(
            "The PMC ID Converter takes one id type per request; the ids mix "
            f"{', '.join(sorted(kinds))}. Send one call per type."
        )
    return next(iter(kinds), "pmcid"), normalized


def _version_params(*, versions: bool, show_aiid: bool) -> dict[str, str]:
    """Return the ``versions`` and ``showaiid`` parameters that are set."""
    params: dict[str, str] = {}
    if versions:
        params["versions"] = "yes"
    if show_aiid:
        params["showaiid"] = "yes"
    return params


def _warnings_of(body: Any) -> tuple[str, ...]:
    """Return the ``request.warnings`` of an answer."""
    request = body.get("request") if isinstance(body, dict) else None
    warnings = request.get("warnings") if isinstance(request, dict) else None
    if not isinstance(warnings, list):
        return ()
    return tuple(str(warning) for warning in warnings)


__all__ = ["ArticlesResource"]
