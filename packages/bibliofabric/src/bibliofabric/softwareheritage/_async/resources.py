"""Resource base shared by the Software Heritage resources.

The archive API pages every list route through RFC 5988 ``Link`` headers: the
``next`` relation carries the absolute URL of the following page, with its
query parameters already set. The base reads it in ``_next_cursor``; list
routes walk it with ``_walk_pages``, passing that URL back as the cursor.
"""

from collections.abc import Callable
from typing import Any, override

import httpx
from pydantic import BaseModel

from bibliofabric import OnError, attached_request, validate_model
from bibliofabric._async.resources import Resource, _check_on_error
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.paging import parse_link_header

from ..dialect import SWH_DIALECT


class SoftwareHeritageResource[E: BaseModel](Resource[E]):
    """Base for Software Heritage resources: Link-header paging, no envelope."""

    dialect = SWH_DIALECT

    @override
    def _next_cursor(self, response: httpx.Response, body: Any) -> str | None:
        """Return the next-page URL of the RFC 5988 ``Link`` header."""
        del body
        return parse_link_header(response.headers.get("link")).get("next")

    def _check_limit(self, limit: int | None, *, cap: int, name: str = "limit") -> None:
        """Reject a page-size-like ``limit`` above the upstream cap."""
        if limit is not None and not 0 < limit <= cap:
            raise ConfigurationError(
                f"{name} must be between 1 and {cap}, got {limit}."
            )

    @staticmethod
    def _check_list_error(on_error: OnError) -> None:
        """Validate an ``on_error`` argument of a custom list method."""
        _check_on_error(on_error)

    async def _get_one[M: BaseModel](
        self, path: str, model: type[M], *, params: dict[str, Any] | None = None
    ) -> M:
        """Fetch one object route and validate its body against ``model``."""
        response = await self._client.request("GET", path, params=params)
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            data = self._unwrapper.item(body)
        return validate_model(
            model, data, request=attached_request(response), response=response
        )

    async def _get_list[M: BaseModel](
        self,
        path: str,
        model: type[M],
        *,
        params: dict[str, Any] | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> list[M]:
        """Fetch one list route and validate every record against ``model``.

        With ``on_error="skip"``, records that fail validation are dropped and
        appended to ``failures`` when the caller passed a list.
        """
        self._check_list_error(on_error)
        response = await self._client.request("GET", path, params=params)
        body = self._client._parse_body(response)
        if not isinstance(body, list):
            raise ConfigurationError(
                f"{type(self).__name__} expected a list answer from {path}, got "
                f"{type(body).__name__}."
            )
        validated: list[M] = []
        for record in body:
            try:
                validated.append(
                    validate_model(
                        model,
                        record,
                        request=attached_request(response),
                        response=response,
                    )
                )
            except ValidationError as error:
                if on_error == "skip":
                    if failures is not None:
                        failures.append(error)
                    continue
                raise
        return validated

    def _record_validator[M: BaseModel](
        self,
        model: type[M],
        response: httpx.Response,
        on_error: OnError,
        failures: list[ValidationError] | None,
    ) -> Callable[[Any], M | None]:
        """Build the per-record validator a ``_walk_pages`` walk uses.

        Validation errors raised with ``on_error="raise"`` carry the request of
        the page they came from; with ``on_error="skip"`` the record is dropped
        and appended to ``failures``.
        """
        request = attached_request(response)

        def _validate(record: Any) -> M | None:
            try:
                return validate_model(model, record, request=request, response=response)
            except ValidationError as error:
                if on_error == "skip":
                    if failures is not None:
                        failures.append(error)
                    return None
                raise

        return _validate


__all__ = ["SoftwareHeritageResource"]
