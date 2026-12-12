"""Resource base shared by the NSSD resources.

The NSSD portal serves literature metadata through one route,
``POST /searchHandler/search``, which reads an ``application/x-www-form-
urlencoded`` body with the fields ``search`` (the field-coded expression),
``pageNum``, and ``pageSize``. The resource turns every list call into that
POST, builds the expression from a plain Boolean query, and rejects the
operations the route cannot serve.
"""

from collections.abc import Mapping, Sequence
from typing import Any, override

import httpx
from pydantic import BaseModel

from bibliofabric import ConfigurationError, Resource

from ..dialect import NSSD_DIALECT
from ..expression import search_expression


class NssdResource[E: BaseModel](Resource[E]):
    """Base client for NSSD resources: form POST and query expressions."""

    dialect = NSSD_DIALECT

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
        """Build the form fields, coding the query and refusing extras.

        A ``None`` query raises, because NSSD answers zero rows without a
        search expression instead of an error. ``filters`` raises, because
        the route has no filter fields and unknown form fields are
        silently dropped by the endpoint.
        """
        if query is None:
            raise ConfigurationError(
                f"{type(self).__name__} needs query=: NSSD answers zero "
                "rows without a search expression."
            )
        if filters is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support filters: the "
                "search route has no filter fields. Address fields with "
                "the expression language instead, for example "
                'IKTE="乡村治理".'
            )
        return super()._search_params(
            filters=None,
            query=search_expression(query),
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )

    @override
    async def _search_request(
        self,
        query: str | None,
        query_params: Mapping[str, Any],
        *,
        cursor: str | None = None,
    ) -> httpx.Response:
        """Send the list request as a form-encoded POST body.

        The route reads ``application/x-www-form-urlencoded``, not the
        JSON body that the framework default sends for POST searches.
        """
        del cursor  # NSSD pages by page number; the dialect carries no cursor.
        return await self._client.request(
            "POST",
            self._search_path(query),
            data=dict(query_params),
            headers={
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"
            },
            retry=True,
        )


__all__ = ["NssdResource"]
