"""Works resources: the top-level ``/works`` route and parent-scoped works."""

from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

from pydantic import BaseModel

from bibliofabric import BaseApiClient, OnError, validate_model
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.ids import is_doi, normalize_doi
from bibliofabric.paging import Page

from ..dialect import CrossrefDialect
from ..models import Work, WorkAgency
from ..models.base import UpdateTo
from .dialect import CrossrefResource

#: Crossref caps facet value counts at 1000 and ``sample`` at 100.
MAX_FACET_COUNT = 1000
MAX_SAMPLE = 100

#: Default Crossmark ``updated-by`` types followed by ``latest_version()``.
DEFAULT_VERSION_UPDATE_TYPES: tuple[str, ...] = ("new_version", "new_edition")


def _update_timestamp(entry: UpdateTo) -> float:
    """Return a sortable millisecond timestamp for an ``updated-by`` entry."""
    updated = entry.updated
    if updated is None:
        return 0.0
    if updated.timestamp is not None:
        return float(updated.timestamp)
    parts = updated.date_parts[0] if updated.date_parts else []
    stamp = 0.0
    for index, part in enumerate(parts[:3]):
        stamp += (part or 0) * (10_000**2, 100, 1)[index]
    return stamp


def scoped_works(
    parent: CrossrefResource[Any], key: str, build: Callable[[], "WorksResource"]
) -> "WorksResource":
    """Return the cached works resource for one parent-scoped route.

    Parent resources are ``cached_property`` singletons on the client, so the
    cache rides on the parent instance: repeated ``parent.works(id)`` calls
    return the same resource object instead of rebuilding it (and refetching
    parent state, such as a funder's id list) on every call.
    """
    cache = parent.__dict__.setdefault("_scoped_works", {})
    resource = cache.get(key)
    if resource is None:
        resource = build()
        cache[key] = resource
    return resource


class WorksResource(CrossrefResource[Work]):
    """Typed client for the Crossref ``/works`` route.

    ``WorksResource(client)`` serves ``/works``. Parent routes construct it
    with ``path=`` (``WorksResource(client, path="members/297/works")``);
    scoped instances serve the full list API (``search``, ``iterate``,
    ``collect``, ``first``, ``count``, ``batch_get``, ``batch_get_by_doi``,
    ``facets``, ``sample``) and refuse the single-work methods (``get``,
    ``exists``, ``agency``, ``latest_version``): Crossref serves those only
    at ``/works/{doi}``.
    """

    path = "works"
    model = Work
    dialect = CrossrefDialect
    supports_filter = True
    batch_size = 50

    def __init__(self, client: BaseApiClient, *, path: str | None = None) -> None:
        super().__init__(client, path=path)
        self._top_level = path is None

    def _normalize_id(self, value: str | int) -> str:
        """Return the bare lowercase DOI (DOIs are case-insensitive)."""
        return normalize_doi(str(value))

    def _require_top_level(self, name: str) -> None:
        """Reject single-work methods on parent-scoped routes."""
        if not self._top_level:
            raise ConfigurationError(
                f"{type(self).__name__} bound to {self.path!r} does not support "
                f"{name}(): Crossref serves single works only at /works/{{doi}}. "
                f"Use client.works.{name}() or the scoped list methods."
            )

    # --- single-work operations (top level only) ------------------------

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Work:
        """Fetch one work by DOI; 404 raises :class:`NotFoundError`."""
        self._require_top_level("get")
        return await super().get(id, select=select, params=params)

    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the DOI exists (HTTP HEAD); 404 returns ``False``."""
        self._require_top_level("exists")
        return await super().exists(id)

    async def agency(self, doi: str) -> WorkAgency:
        """Look up the DOI registration agency for a work."""
        self._require_top_level("agency")
        response = await self._client.request("GET", f"{self._item_path(doi)}/agency")
        data = self._client._unwrapper.item(self._client._parse_body(response))
        return validate_model(
            WorkAgency, data, request=response.request, response=response
        )

    async def latest_version(
        self,
        doi: str,
        update_types: Collection[str] | None = DEFAULT_VERSION_UPDATE_TYPES,
    ) -> Work:
        """Resolve a DOI to the newest record in its Crossmark update chain.

        Older records of an update chain carry ``updated-by`` entries naming
        the works that updated them, each with a ``type`` and a timestamp or
        date parts. By default only ``("new_version", "new_edition")`` entries
        are followed so retractions and corrections are not mistaken for newer
        versions; pass ``update_types=None`` to follow all Crossmark updates.
        A DOI without matching update data is returned unchanged.
        """
        self._require_top_level("latest_version")
        allowed = set(update_types) if update_types is not None else None
        work = await self.get(doi)
        seen = {self._normalize_id(doi)}
        if work.doi:
            seen.add(self._normalize_id(work.doi))
        while work.updated_by:
            candidates = (
                [entry for entry in work.updated_by if entry.type in allowed]
                if allowed is not None
                else work.updated_by
            )
            if not candidates:
                break
            newest = max(candidates, key=_update_timestamp)
            target = newest.doi
            if not target or self._normalize_id(target) in seen:
                break
            seen.add(self._normalize_id(target))
            work = await self.get(target)
            if work.doi:
                seen.add(self._normalize_id(work.doi))
        return work

    # --- list operations -------------------------------------------------

    async def batch_get(
        self,
        ids: Sequence[str],
        *,
        field: str = "doi",
        select: Sequence[str] | None = None,
        batch_size: int | None = None,
        concurrency: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Work]:
        """Fetch many works in bounded, concurrent chunks.

        Crossref has no ``id`` filter for works, so ``field`` defaults to
        ``doi``. ``batch_get_by_doi()`` makes the same requests and also
        rejects a DOI without the ``10.<prefix>/<suffix>`` shape before any
        request.
        """
        return await super().batch_get(
            ids,
            field=field,
            select=select,
            batch_size=batch_size,
            concurrency=concurrency,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def batch_get_by_doi(
        self,
        dois: Sequence[str],
        *,
        select: Sequence[str] | None = None,
        batch_size: int | None = None,
        concurrency: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> dict[str, Work]:
        """Fetch many works by DOI in bounded, concurrent filter batches.

        Uses Crossref's repeated-key OR syntax (``filter=doi:a,doi:b``) with
        up to 50 DOIs per request. Returns a dict keyed by bare lowercase
        DOI; DOIs not found are absent.

        Raises:
            ConfigurationError: a DOI does not have the ``10.<prefix>/<suffix>``
                shape Crossref accepts. Crossref rejects the whole filter
                batch over one malformed DOI, so the client refuses to send
                the request.
        """
        malformed = sorted({str(doi) for doi in dois if not is_doi(str(doi))})
        if malformed:
            raise ConfigurationError(
                "batch_get_by_doi: Crossref rejects the whole batch over one "
                "malformed DOI. These values do not have the DOI shape "
                f"10.<prefix>/<suffix>: {', '.join(malformed)}."
            )
        return await self.batch_get(
            dois,
            field="doi",
            select=select,
            batch_size=batch_size,
            concurrency=concurrency,
            on_error=on_error,
            failures=failures,
        )

    async def facets(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        fields: str | Sequence[str] = ("*",),
        count: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, dict[str, int]]:
        """Return approximate facet counts for a filter set.

        Requests the given facet names (``*`` for all, a single name as a
        plain string) with ``rows=0``, and
        returns ``{facet_name: {value: count}}``. ``count`` caps the values
        per facet (Crossref allows up to 1000); the API also reports a
        ``value-count`` per facet, which this helper drops.
        """
        if isinstance(fields, str):
            fields = (fields,)
        if count is not None and not 1 <= count <= MAX_FACET_COUNT:
            raise ConfigurationError(
                f"Facet count must be between 1 and {MAX_FACET_COUNT}, got {count}."
            )
        query_params = self._search_params(
            filters=filters, query=query, page=1, page_size=0, params=params
        )
        query_params["facet"] = self._facet_param(fields, count)
        page = await self._request_page(query_params, page=1)
        raw = page.meta.get("facets") or {}
        return {
            str(name): {
                str(value): int(total)
                for value, total in entry.get("values", {}).items()
                if isinstance(total, int | float)
            }
            for name, entry in raw.items()
            if isinstance(entry, dict)
        }

    async def sample(
        self,
        sample_size: int = 100,
        *,
        filters: BaseModel | Mapping[str, Any] | None = None,
        query: str | None = None,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Work]:
        """Fetch up to ``sample_size`` random works (Crossref caps at 100).

        ``sample`` cannot be combined with ``rows`` or ``offset``, so the
        returned page is a random draw, not the head of the result set.
        """
        if not 1 <= sample_size <= MAX_SAMPLE:
            raise ConfigurationError(
                f"The Crossref API caps sample at 100 works, got "
                f"sample_size={sample_size}."
            )
        query_params = self._search_params(
            filters=filters, query=query, select=select, params=params
        )
        query_params.pop(self.dialect.page_size_param or "", None)
        query_params.pop(self.dialect.offset_param or "", None)
        query_params["sample"] = sample_size
        return await self._request_page(query_params, page=None)


__all__ = ["WorksResource"]
