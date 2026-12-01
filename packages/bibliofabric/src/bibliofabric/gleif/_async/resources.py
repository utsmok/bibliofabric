"""Resource base shared by the GLEIF resources.

GLEIF differs from the bibliofabric defaults in three ways: filters travel
as one ``filter[<key>]`` parameter per criterion (the framework default, so
no override), there are no cursors (``GLEIF_DIALECT`` pages by number), and
LEI records support a batch read through the comma-joined ``filter[lei]``
parameter. The base also carries the numbered-page walk used by the
relationship sub-routes, which are plain paths under one record.
"""

from collections.abc import Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import Resource, attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.filters import serialize_filter_params
from bibliofabric.ids import normalize_lei

from ..dialect import GLEIF_DIALECT, GLEIF_MAX_PAGE_SIZE


class GleifResource[E: BaseModel](Resource[E]):
    """Base client for GLEIF resources: ``filter[<key>]`` serialization."""

    dialect = GLEIF_DIALECT
    batch_size = 0

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Wrap every criterion into its own ``filter[<key>]`` parameter."""
        serialized = serialize_filter_params(filters)
        return {f"filter[{key}]": value for key, value in serialized.items()}

    async def _collect_path[E2: BaseModel](
        self,
        path: str,
        model: type[E2],
        *,
        limit: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[E2]:
        """Fetch every page of a numbered-paged path into ``model`` instances.

        The relationship sub-routes, ``isins``, ``field-modifications``, and
        ``lei-issuers/{id}/jurisdictions`` share this walk. It stops at
        ``limit`` records or at ``meta.pagination.total``.
        """
        if limit is not None:
            if limit < 0:
                raise ConfigurationError(f"limit must be non-negative, got {limit}.")
            if limit == 0:
                return []
        collected: list[E2] = []
        page = 1
        total: int | None = None
        while True:
            query: dict[str, Any] = {
                "page[number]": page,
                "page[size]": GLEIF_MAX_PAGE_SIZE,
                **(dict(params) if params else {}),
            }
            response = await self._client.request("GET", path, params=query)
            body = self._client._parse_body(response)
            with self._unwrap_context(response):
                records = self._unwrapper.results(body)
                total = self._unwrapper.total(body)
                pagination = (
                    ((body.get("meta") or {}).get("pagination") or {})
                    if isinstance(body, dict)
                    else {}
                )
                last_page = pagination.get("lastPage")
            for record in records:
                collected.append(
                    validate_model(
                        model,
                        record,
                        request=attached_request(response),
                        response=response,
                    )
                )
                if limit is not None and len(collected) >= limit:
                    return collected
            exhausted = not records or (total is not None and len(collected) >= total)
            if isinstance(last_page, int) and not isinstance(last_page, bool):
                exhausted = exhausted or page >= last_page
            elif records and len(records) < GLEIF_MAX_PAGE_SIZE and total is None:
                exhausted = True
            if exhausted:
                return collected
            page += 1

    async def _related_single[E2: BaseModel](
        self,
        lei: str,
        rel: str,
        model: type[E2],
        *,
        params: Mapping[str, Any] | None = None,
    ) -> E2 | None:
        """Fetch one related resource; 404 and an empty ``data`` mean ``None``.

        GLEIF answers 404 both for an unknown route and for a relation the
        record does not report; both are the same "no such relation" outcome
        for the caller.
        """
        path = f"{self._item_path(lei)}/{rel}"
        try:
            response = await self._client.request("GET", path, params=params)
        except NotFoundError:
            return None
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            record = self._unwrapper.item(body)
        if not record:
            return None
        return validate_model(
            model, record, request=attached_request(response), response=response
        )


class GleifLeiResource(GleifResource):
    """Base for resources that address records by LEI."""

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare uppercase LEI."""
        return normalize_lei(value)

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Pack one batch chunk into ``filter[lei]``.

        The API ORs the comma-joined LEIs. Only ``id`` (the LEI itself)
        batches; any other field raises :class:`ConfigurationError`.
        """
        if field != "id":
            raise ConfigurationError(
                f"{type(self).__name__} batch_get batches by the LEI only, "
                f"got field={field!r}."
            )
        return {"filter[lei]": ",".join(self._normalize_id(str(v)) for v in values)}


__all__ = ["GleifResource", "GleifLeiResource"]
