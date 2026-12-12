"""Client for the Wanfang search and document routes."""

from collections.abc import Mapping, Sequence
from typing import Any

from bibliofabric import unsupported_operation
from bibliofabric.exceptions import NotFoundError, validate_model

from ..dialect import DEFAULT_RETURNED_FIELDS, WANFANG_DOC_PATH, WANFANG_QUERY_PATH
from ..models import WanfangWork
from .resources import WanfangResource


class WorksResource(WanfangResource[WanfangWork]):
    """Client for the Wanfang literature routes.

    :meth:`search`, :meth:`first`, :meth:`count`, :meth:`iterate`, and
    :meth:`collect` run PQ-expression searches over the collections;
    :meth:`get` fetches one document by id from the detail route. The
    search takes any PQ expression the API documents, for example
    ``标题:数字治理 AND 年份:[2020 TO 2024]`` or
    ``(数字治理 OR 智慧治理) AND 乡村振兴``.
    """

    path = WANFANG_QUERY_PATH
    model = WanfangWork
    batch_size = 50

    exists = unsupported_operation(
        "exists", use="get() with one id; the API has no probe route"
    )

    async def get(
        self,
        id: str | int,
        *,
        collection: str = "OpenPeriodical",
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> WanfangWork:
        """Fetch one document by id from the detail route.

        Args:
            id: The Wanfang document id (for example ``dbch202004054``).
            collection: The collection the document lives in. The id
                alone does not identify a collection, and the API has no
                cross-collection lookup, so the route needs it. The
                default serves journal articles; use ``OpenThesis`` and
                ``OpenConference`` for theses and conference papers.
            select: Custom ``returned_fields``; the default list applies
                when ``None``.
            params: Raw body keys; they override everything else.

        Raises:
            NotFoundError: The route answers no usable record for the id
                (unknown ids are answered with an empty field map, not a
                404; observed only against the live API, never against a
                key of our own).
            ValidationError: The record fails validation.
        """
        body: dict[str, Any] = {
            "collection": collection,
            "id": str(id),
            "returned_fields": list(select or DEFAULT_RETURNED_FIELDS),
        }
        if params:
            body.update(params)
        response = await self._client.request(
            "POST", WANFANG_DOC_PATH, json=body, retry=True
        )
        payload = self._client._parse_body(response)
        if not isinstance(payload, dict) or not payload.get("fields"):
            raise NotFoundError(
                f"Wanfang has no usable record for {id!r} in {collection!r}"
            )
        return validate_model(
            WanfangWork, payload, request=response.request, response=response
        )


__all__ = ["WorksResource"]
