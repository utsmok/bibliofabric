"""Client for the snapshot routes of the archive API."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

from bibliofabric import OnError, Page, unsupported_operation
from bibliofabric._async.resources import _walk_pages
from bibliofabric.exceptions import ConfigurationError, ValidationError

from ..ids import swhid_path
from ..models import Branch, Snapshot
from .resources import SoftwareHeritageResource


def _identity(record: Any) -> Any:
    return record


class SnapshotsResource(SoftwareHeritageResource[Snapshot]):
    """Client for the ``/snapshot/`` route.

    The route serves branches in pages (1000 by default) and announces the
    next branch page through the ``Link`` header, so the ``branches`` dict of
    a page is one slice of a possibly larger snapshot.
    """

    path = "snapshot"
    model = Snapshot
    batch_size = 0

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the snapshot path for a snapshot SWHID or raw id."""
        value = str(id).strip()
        if value.startswith("swh:1:snp:"):
            return f"snapshot/{swhid_path(value.split(':')[-1])}/"
        return f"snapshot/{quote(value, safe='')}/"

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
        branches_from: str | None = None,
        branches_count: int | None = None,
        target_types: str | None = None,
    ) -> Snapshot:
        """Fetch one branch page of a snapshot.

        ``branches_from`` skips branches whose name sorts before it,
        ``branches_count`` bounds the page (default 1000), and
        ``target_types`` filters branches by a comma-separated list of target
        types (``content``, ``directory``, ``revision``, ``release``,
        ``snapshot``, ``alias``). Branches beyond the page come through
        :meth:`iterate_branches`, which follows the ``Link`` header.
        """
        del select
        query_params = self._branch_params(branches_from, branches_count, target_types)
        if params:
            query_params.update(params)
        return await self._get_one(
            self._item_path(id), Snapshot, params=query_params or None
        )

    @staticmethod
    def _branch_params(
        branches_from: str | None, branches_count: int | None, target_types: str | None
    ) -> dict[str, Any]:
        """Build the branch paging query parameters of the snapshot route."""
        query_params: dict[str, Any] = {}
        if branches_from is not None:
            query_params["branches_from"] = branches_from
        if branches_count is not None:
            query_params["branches_count"] = branches_count
        if target_types is not None:
            query_params["target_types"] = target_types
        return query_params

    def iterate_branches(
        self,
        id: str | int,
        *,
        branches_count: int | None = None,
        target_types: str | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[Branch]:
        """Yield the branches of a snapshot across all of its pages.

        The walk follows the ``Link`` header; each yielded branch carries its
        name in ``name``. ``limit`` caps the number of yielded branches.
        """
        self._check_list_error(on_error)
        params = self._branch_params(None, branches_count, target_types)

        async def fetch_page(cursor_state: str | None) -> tuple[list[Any], str | None]:
            if cursor_state is None:
                response = await self._client.request(
                    "GET", self._item_path(id), params=params or None
                )
            else:
                response = await self._client.request("GET", cursor_state)
            body = self._client._parse_body(response)
            with self._unwrap_context(response):
                if not isinstance(body, dict):
                    raise ConfigurationError(
                        f"The snapshot answer is not a JSON object but "
                        f"{type(body).__name__}."
                    )
                branches = body.get("branches")
                if not isinstance(branches, dict):
                    raise ConfigurationError("The snapshot answer carries no branches.")
                validate = self._record_validator(Branch, response, on_error, failures)
                records = []
                for name, target in branches.items():
                    record = dict(target) if isinstance(target, dict) else {}
                    record["name"] = name
                    entity = validate(record)
                    if entity is not None:
                        records.append(entity)
                next_cursor = self._next_cursor(response, body)
            return records, next_cursor

        return _walk_pages(fetch_page, _identity, limit=limit, on_page=on_page)

    async def search(
        self,
        filters: Any = None,
        *,
        query: str | None = None,
        **kwargs: Any,
    ) -> Page[Snapshot]:
        """Unsupported: the snapshot route has no search."""
        del filters, query, kwargs
        raise ConfigurationError(
            "SnapshotsResource does not support search(): the upstream API has "
            "no route for it."
        )

    iterate = unsupported_operation("iterate", use="iterate_branches()")
    collect = unsupported_operation("collect", use="iterate_branches()")
    first = unsupported_operation("first", use="get()")
    count = unsupported_operation("count")


__all__ = ["SnapshotsResource"]
