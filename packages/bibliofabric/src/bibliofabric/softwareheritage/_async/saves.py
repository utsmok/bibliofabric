"""Client for the save request routes of the archive API."""

from collections.abc import AsyncIterator, Callable
from typing import Any

from bibliofabric import OnError, Page, unsupported_operation
from bibliofabric._async.resources import _walk_pages
from bibliofabric.exceptions import ConfigurationError, ValidationError

from ..dialect import VISIT_TYPES
from ..ids import object_hash
from ..models import BulkOriginStatus, BulkSaveRequest, SaveRequest
from .resources import SoftwareHeritageResource


def _identity(record: Any) -> Any:
    return record


class SavesResource(SoftwareHeritageResource[SaveRequest]):
    """Client for the ``/origin/save/`` routes.

    The read routes report the status of save requests; creating a save
    request is a POST write and out of scope. The bulk routes answer ``401``
    without authentication.
    """

    path = "origin/save"
    model = SaveRequest
    batch_size = 0

    async def get(
        self, id: str | int, *, select: Any = None, params: Any = None
    ) -> SaveRequest:
        """Return one save request by its numeric id."""
        del select, params
        return await self._get_one(f"origin/save/{object_hash(str(id))}/", SaveRequest)

    async def for_origin(self, visit_type: str, origin_url: str) -> list[SaveRequest]:
        """Return every save request submitted for an origin.

        ``visit_type`` is one of ``bzr``, ``cvs``, ``git``, ``hg``, ``svn``,
        or ``tarball``. The route answers ``404`` when no save request exists
        for the origin.
        """
        if visit_type not in VISIT_TYPES:
            raise ConfigurationError(
                f"Unknown visit_type {visit_type!r}; use one of "
                f"{', '.join(sorted(VISIT_TYPES))}."
            )
        return await self._get_list(
            "origin/save/",
            SaveRequest,
            params={"visit_type": visit_type, "origin_url": origin_url},
        )

    def iterate_bulk_requests(
        self,
        *,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[BulkSaveRequest]:
        """Yield the save bulk requests of the authenticated user.

        ``page_size`` travels as the upstream ``per_page`` parameter; the
        walk follows the ``Link`` header. The route answers ``401`` without
        authentication.
        """
        self._check_list_error(on_error)
        self._check_limit(page_size, cap=10000, name="page_size")
        params = {"per_page": page_size} if page_size is not None else None

        async def fetch_page(cursor_state: str | None) -> tuple[list[Any], str | None]:
            if cursor_state is None:
                response = await self._client.request(
                    "GET", "origin/save/bulk/requests/", params=params
                )
            else:
                response = await self._client.request("GET", cursor_state)
            body = self._client._parse_body(response)
            with self._unwrap_context(response):
                if not isinstance(body, list):
                    raise ConfigurationError(
                        f"Save bulk requests expected a list answer, got "
                        f"{type(body).__name__}."
                    )
                validate = self._record_validator(
                    BulkSaveRequest, response, on_error, failures
                )
                records = [
                    entity
                    for record in body
                    if (entity := validate(record)) is not None
                ]
                next_cursor = self._next_cursor(response, body)
            return records, next_cursor

        return _walk_pages(fetch_page, _identity, limit=limit, on_page=on_page)

    async def bulk_request(
        self,
        request_id: str,
        *,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> Page[BulkOriginStatus]:
        """Return one page of the origin loading statuses of a save bulk request.

        ``page_size`` travels as the upstream ``per_page`` parameter; the
        ``next_cursor`` of the page is the URL of the following page. The
        route answers ``401`` without authentication and ``403`` for a
        request the user did not submit.
        """
        self._check_list_error(on_error)
        self._check_limit(page_size, cap=10000, name="page_size")
        params = {"per_page": page_size} if page_size is not None else None
        response = await self._client.request(
            "GET", f"origin/save/bulk/request/{request_id}/", params=params
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            if not isinstance(body, list):
                raise ConfigurationError(
                    f"Save bulk request statuses expected a list answer, got "
                    f"{type(body).__name__}."
                )
            validate = self._record_validator(
                BulkOriginStatus, response, on_error, failures
            )
            results = [
                entity for record in body if (entity := validate(record)) is not None
            ]
            next_cursor = self._next_cursor(response, body)
        return Page(results=results, next_cursor=next_cursor)

    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate", use="iterate_bulk_requests()")
    collect = unsupported_operation("collect", use="iterate_bulk_requests()")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get")


__all__ = ["SavesResource"]
