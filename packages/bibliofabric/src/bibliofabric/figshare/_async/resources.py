"""Resource base shared by the Figshare resources.

Figshare differs from the bibliofabric defaults in four ways: search reads
a POST body whose keys mirror the GET query parameters, sorting travels in
the ``order`` and ``order_direction`` pair instead of one parameter, list
routes answer bare JSON arrays without totals, and filter values must keep
their native JSON types in the POST body.
"""

import logging
from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, override

import httpx
from pydantic import BaseModel

from bibliofabric import (
    OnError,
    Resource,
    attached_request,
    validate_model,
)
from bibliofabric._async.resources import _check_on_error
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.paging import Page

from ..dialect import FIGSHARE_DIALECT

logger = logging.getLogger(__name__)


def validate_records[E: BaseModel](
    records: Sequence[Any],
    model: type[E],
    *,
    resource: Resource[Any],
    on_error: OnError,
    failures: list[ValidationError] | None,
    request: httpx.Request | None,
    response: httpx.Response | None,
) -> list[E]:
    """Validate ``records`` into ``model`` under an ``on_error`` policy.

    A record of foreign shape (a non-object entry of a bare array) fails
    like any other validation failure: it raises under ``on_error="raise"``
    and is skipped into ``failures`` with a warning under ``"skip"``. A
    record that carries none of the keys the model declares fails the same
    way, through the resource's declared-key guard.
    """
    _check_on_error(on_error)
    entities: list[E] = []
    for record in records:
        try:
            resource._require_declared_key(record, request=request, response=response)
            entities.append(
                validate_model(model, record, request=request, response=response)
            )
        except ValidationError as error:
            if on_error == "skip":
                if failures is not None:
                    failures.append(error)
                logger.warning(
                    "Skipping record that failed %s validation.", model.__name__
                )
                continue
            raise
    return entities


class FigshareResource[E: BaseModel](Resource[E]):
    """Base client for Figshare resources: the shared query dialect."""

    dialect = FIGSHARE_DIALECT

    #: ``order`` fields this resource accepts; empty means no validation.
    order_fields: ClassVar[frozenset[str]] = frozenset()

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Return the filter keys with native types.

        The core default stringifies every value for query strings. Figshare
        search bodies want ``item_type`` and the id filters as integers, so
        the values pass through unchanged.
        """
        if isinstance(filters, BaseModel):
            return filters.model_dump(exclude_none=True, by_alias=True)
        if isinstance(filters, Mapping):
            return {key: value for key, value in filters.items() if value is not None}
        return {}

    @override
    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Split ``order`` and ``order_direction`` from one sort argument.

        ``sort`` takes ``"published_date"`` or ``"published_date:asc"``
        (``desc`` likewise). Figshare names the two query parameters
        ``order`` and ``order_direction`` and answers an unknown ``order``
        field with HTTP 422 deep in a harvest, so the field is checked
        against :attr:`order_fields` before any request.
        """
        return self._format_sort_with(sort, self.order_fields)

    def _format_sort_with(
        self, sort: str | Sequence[str], allowed_fields: frozenset[str]
    ) -> dict[str, str]:
        wanted = sort if isinstance(sort, str) else ",".join(sort)
        field, _, direction = wanted.partition(":")
        if allowed_fields and field not in allowed_fields:
            raise ConfigurationError(
                f"sort must use one of {sorted(allowed_fields)}, got {field!r}."
            )
        if direction and direction not in ("asc", "desc"):
            raise ConfigurationError(
                f"sort direction must be 'asc' or 'desc', got {direction!r}."
            )
        params = {"order": field}
        if direction:
            params["order_direction"] = direction
        return params

    async def _list_page[R: BaseModel](
        self,
        path: str,
        *,
        model: type[R],
        filters: BaseModel | Mapping[str, Any] | None = None,
        sort: str | None = None,
        order_fields: frozenset[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[R]:
        """Fetch one GET list page of ``path`` and validate it as ``model``.

        Figshare list routes answer bare JSON arrays, so the page carries
        no total and no cursor; ``iterate()`` stops after the answer
        repeats or runs out.
        """
        _check_on_error(on_error)
        merged_params: dict[str, Any] = dict(params) if params else {}
        if sort is not None and order_fields is not None:
            merged_params = {
                **self._format_sort_with(sort, order_fields),
                **merged_params,
            }
            sort = None
        query_params = self._search_params(
            filters=filters,
            sort=sort,
            page=page,
            page_size=page_size,
            params=merged_params or None,
        )
        response = await self._client.request("GET", path, params=query_params)
        body = self._client._parse_body(response)
        request = attached_request(response)
        if not isinstance(body, list):
            raise ValidationError(
                f"{path} answered {type(body).__name__} instead of a JSON array.",
                raw=body,
                error=ValueError("expected a JSON array"),
                model_name=model.__name__,
                request=request,
                response=response,
            )
        results = validate_records(
            body,
            model,
            resource=self,
            on_error=on_error,
            failures=failures,
            request=request,
            response=response,
        )
        effective_page = page if page is not None else self.dialect.page_start
        return Page(
            results=results,
            total=None,
            next_cursor=None,
            page=effective_page,
            meta={},
        )

    async def _validate_one[R: BaseModel](self, model: type[R], response: Any) -> R:
        """Validate one bare-object answer of ``response`` as ``model``."""
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise ValidationError(
                f"The route answered {type(body).__name__} instead of a JSON object.",
                raw=body,
                error=ValueError("expected a JSON object"),
                model_name=model.__name__,
                request=attached_request(response),
                response=response,
            )
        return validate_model(
            model, body, request=attached_request(response), response=response
        )


__all__ = ["FigshareResource"]
