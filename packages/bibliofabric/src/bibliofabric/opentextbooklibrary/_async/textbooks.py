"""Client for the Open Textbook Library textbook routes."""

from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import BaseModel

from bibliofabric import ConfigurationError, OnError
from bibliofabric.exceptions import ValidationError
from bibliofabric.paging import Page

from ..models import Textbook
from .resources import OpenTextbookLibraryResource, _subject_path


class TextbooksResource(OpenTextbookLibraryResource[Textbook]):
    """Client for the ``/textbooks.json`` and ``/subjects/{id}.json`` routes.

    Pages hold 10 records. The API has no page-size parameter, no cursor,
    and no field selection; passing any of them raises
    ``ConfigurationError`` without a request. ``batch_get`` is disabled
    because the API has no multi-id route.
    """

    path = "textbooks"
    model = Textbook
    batch_size = 0

    async def by_subject(
        self,
        subject_id: str | int,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        page: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Textbook]:
        """Search the textbooks of one subject: ``/subjects/{id}.json``.

        The route takes the same filters, query, order, and paging as
        ``search()``. Subject ids are the integers of the subject list
        (``client.subjects``); 404 raises ``NotFoundError``.
        """
        bound = type(self)(self._client, path=_subject_path(subject_id))
        return await bound.search(
            filters,
            query=query,
            sort=sort,
            page=page,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def marc(self, id: str | int) -> str:
        """Return the MARC record of one textbook as text.

        The route ``/textbooks/{id}.marc`` answers a plain-text rendering of
        the MARC 21 record (a ``LEADER`` line, then one line per field); the
        API serves no MARCXML. A missing id raises ``NotFoundError``.
        Textbook ids are integers; anything else raises
        ``ConfigurationError``.
        """
        if isinstance(id, bool) or not isinstance(id, int):
            text = str(id).strip()
            if not text.isdigit():
                raise ConfigurationError(
                    f"Open Textbook Library textbook ids are integers, got {id!r}."
                )
            id = int(text)
        response = await self._client.request("GET", f"textbooks/{id}.marc")
        return response.text


__all__ = ["TextbooksResource"]
