"""Client for the DataCite ``/dois`` endpoint."""

from typing import override

import httpx

from bibliofabric import attached_request, validate_model
from bibliofabric.exceptions import ValidationError

from ..dialect import (
    DATACITE_MAX_NUMBERED_RESULTS,
    DATACITE_MAX_PAGE_SIZE,
    DATACITE_SORT_OPTIONS,
    dialect_with,
)
from ..models import DataCiteActivity, DataCiteDoi
from .resources import DataCiteDoiResource


def _activity_pages(
    body: dict,
    *,
    request: httpx.Request | None,
    response: httpx.Response | None,
) -> int:
    """Return the number of pages to read for one activities body.

    The route reports ``meta.total`` (the envelope fixtures carry no
    ``totalPages``), and each page holds :data:`DATACITE_MAX_PAGE_SIZE`
    records. Numbered paging stops at :data:`DATACITE_MAX_NUMBERED_RESULTS`
    records, so the count is capped at 10 pages.
    """
    meta = body.get("meta")
    total = meta.get("total") if isinstance(meta, dict) else None
    if not isinstance(total, int) or isinstance(total, bool):
        raise ValidationError(
            "DataCite answered the activities route without a usable meta.total.",
            raw=body,
            error=ValueError(
                "expected an integer meta.total, got "
                f"{type(total).__name__ if total is not None else 'nothing'}"
            ),
            model_name="DataCiteActivity",
            request=request,
            response=response,
        )
    pages = -(-total // DATACITE_MAX_PAGE_SIZE)
    return min(pages, DATACITE_MAX_NUMBERED_RESULTS // DATACITE_MAX_PAGE_SIZE)


class DoisResource(DataCiteDoiResource[DataCiteDoi]):
    """Client for the ``/dois`` endpoint.

    Generic operations (``get``, ``exists``, ``search``, ``iterate``,
    ``collect``, ``first``, ``count``) come from
    :class:`bibliofabric.Resource`. ``iterate()`` walks with
    ``page[cursor]`` so it can pass the 10,000-record limit of numbered
    paging; cursor walks always run in ``created`` ascending order.
    """

    path = "dois"
    model = DataCiteDoi
    dialect = dialect_with("fields[dois]")
    _sort_options = DATACITE_SORT_OPTIONS

    async def activities(self, doi: str) -> list[DataCiteActivity]:
        """Return the provenance activities of one DOI, newest first.

        The route pages like every list route, so the method reads every
        page of up to :data:`DATACITE_MAX_PAGE_SIZE` records. The
        ``links.next`` link of these pages points at the global
        ``/activities`` route, so the method numbers the pages itself from
        ``meta.total`` and stops at the first 10,000 records, the limit of
        numbered paging. A body without a usable ``meta.total`` raises
        ``ValidationError``.
        """
        path = f"{self._item_path(doi)}/activities"
        activities: list[DataCiteActivity] = []
        page = 1
        pages = 1
        while page <= pages:
            response = await self._client.request(
                "GET",
                path,
                params={
                    "page[number]": page,
                    "page[size]": DATACITE_MAX_PAGE_SIZE,
                },
            )
            body = self._client._parse_body(response)
            request = attached_request(response)
            if not isinstance(body, dict):
                raise ValidationError(
                    "DataCite answered the activities route without a JSON object.",
                    raw=body,
                    error=ValueError(
                        f"expected a JSON object, got {type(body).__name__}"
                    ),
                    model_name="DataCiteActivity",
                    request=request,
                    response=response,
                )
            pages = _activity_pages(body, request=request, response=response)
            records = self._client._unwrapper.results(body)
            activities.extend(
                validate_model(
                    DataCiteActivity,
                    record,
                    request=request,
                    response=response,
                )
                for record in records
            )
            page += 1
        return activities


class ActivitiesResource(DataCiteDoiResource[DataCiteActivity]):
    """Client for the global ``/activities`` endpoint.

    For the activities of one DOI, prefer
    :meth:`DoisResource.activities`; this client lists and fetches
    activities across all DOIs. The route accepts ``page[size]``,
    ``page[number]``, and ``page[cursor]``. Without a login its ``id`` and
    ``ids[]`` filters answer nothing, so the client has no typed filter
    model; narrow a search with ``query`` and quote a value that contains
    a slash (``query='"10.5438/0012"'``), because the bare value is a
    400. Fetch one activity with ``get()``.
    """

    path = "activities"
    model = DataCiteActivity
    dialect = dialect_with("fields[activities]")

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the activity id unchanged (uuids, kept verbatim)."""
        return value.strip()


__all__ = ["ActivitiesResource", "DoisResource"]
