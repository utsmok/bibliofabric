"""Resource base shared by the NIH RePORTER resources.

Both routes are POST searches. The filters travel inside the ``criteria``
object of the JSON body, while ``offset``, ``limit``, ``include_fields``,
``exclude_fields``, ``sort_field``, and ``sort_order`` stay at the top
level. Filter values are JSON arrays and objects, never joined strings.
"""

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, override

from pydantic import BaseModel

from bibliofabric import ConfigurationError, Resource

from ..dialect import PAYLOAD_TOP_LEVEL_KEYS


class NihReporterResource[E: BaseModel](Resource[E]):
    """Base client for NIH RePORTER resources: POST bodies and criteria.

    ``get()`` and ``exists()`` are disabled on every resource: the API has
    no single-record route. ``batch_get()`` reads through the search route,
    mapping the record field to its criteria key (``appl_id`` to
    ``appl_ids``, and so on).
    """

    search_method = "POST"
    batch_size = 500
    #: Maps the record field name of ``batch_get(field=...)`` to the
    #: criteria key that carries the ids.
    _batch_criteria_keys: ClassVar[dict[str, str]] = {}

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Serialize criteria as native JSON, not as joined query strings.

        Array values stay arrays and booleans stay booleans, because the
        body is JSON.
        """
        if filters is None:
            return {}
        if isinstance(filters, BaseModel):
            return filters.model_dump(by_alias=True, exclude_none=True, mode="json")
        return {key: value for key, value in filters.items() if value is not None}

    @override
    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Split ``"field"`` or ``"field:asc|desc"`` into ``sort_field`` and
        ``sort_order``.

        The route sorts on one field only, so a sequence longer than one
        raises :class:`ConfigurationError`.
        """
        if isinstance(sort, str):
            field = sort
        else:
            if len(sort) > 1:
                raise ConfigurationError(
                    "NIH RePORTER sorts on one field; pass a single sort value."
                )
            field = sort[0] if sort else ""
        field_value, _, order = field.partition(":")
        if not field_value:
            raise ConfigurationError(f"sort must name a field, got {sort!r}.")
        body: dict[str, str] = {"sort_field": field_value}
        if order:
            if order not in ("asc", "desc"):
                raise ConfigurationError(
                    f"sort order must be asc or desc, got {order!r}."
                )
            body["sort_order"] = order
        return body

    @override
    def _build_search_body(self, query_params: Mapping[str, Any]) -> Any:
        """Move every non paging key of the query into ``criteria``."""
        body = dict(query_params)
        body["criteria"] = {
            key: body.pop(key)
            for key in list(body)
            if key not in PAYLOAD_TOP_LEVEL_KEYS
        }
        return body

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
        """Build the query parameters with ``include_fields`` as a list.

        ``select=`` fills ``include_fields``, which the body carries as a
        JSON array of the CamelCase field names of the routes (``ApplId``,
        ``ProjectNum``). ``exclude_fields=`` has no typed argument; pass it
        through ``params={"exclude_fields": [...]}``.
        """
        query_params = super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=None,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )
        if select is not None:
            query_params["include_fields"] = list(select)
        return query_params

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Send batch ids under the plural criteria key of the route.

        Unknown fields raise instead of travelling as criteria keys, because
        the API silently ignores unknown criteria and would answer with
        unfiltered records.
        """
        try:
            key = self._batch_criteria_keys[field]
        except KeyError:
            raise ConfigurationError(
                f"{type(self).__name__} batches by "
                f"{sorted(self._batch_criteria_keys)}, not {field!r}."
            ) from None
        return {key: list(values)}


__all__ = ["NihReporterResource"]
