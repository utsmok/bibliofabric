"""Resource clients for the JSON routes of the Open Policy Finder API.

One shared base covers the three-convention routes: ``/retrieve`` for
filtered pages (``search``, ``iterate``, ``collect``, ``first``, ``count``)
and ``/retrieve_by_id`` for single records (``get``, ``exists``). The
``item-type`` value of each resource rides along as a constant query
parameter, and filters travel in one JSON ``filter`` parameter.
"""

import logging
from collections.abc import Mapping, Sequence
from http import HTTPStatus
from typing import Any, ClassVar, override

from pydantic import BaseModel

from bibliofabric import Resource
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError

from ..dialect import (
    MAX_OFFSET_RECORDS,
    OPENPOLICYFINDER_DIALECT,
    RETRIEVE_BY_ID_PATH,
    RETRIEVE_PATH,
)
from ..filters import filter_param
from ..models import (
    Funder,
    FunderGroup,
    Publication,
    Publisher,
    PublisherPolicy,
    Repository,
)

logger = logging.getLogger(__name__)


class OpenPolicyFinderResource[E: BaseModel](Resource[E]):
    """Shared base of the six item-type resources.

    ``batch_get()`` is disabled (``batch_size = 0``): the API has no
    several-ids route. Field selection and free-text query are unsupported
    and raise ``ConfigurationError`` through the dialect guards.
    """

    dialect = OPENPOLICYFINDER_DIALECT
    batch_size = 0
    #: The ``item-type`` query parameter this resource reads.
    item_type: ClassVar[str]

    def _default_params(self) -> dict[str, str]:
        return {"item-type": self.item_type, "format": "Json"}

    @override
    def _item_path(self, id: str | int) -> str:
        return RETRIEVE_BY_ID_PATH

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        return filter_param(filters)

    def _check_offset_window(self, page: int | None, page_size: int | None) -> None:
        """Guard the documented position-paging window.

        The API pages by position only while ``offset * limit`` stays below
        10000; deeper pages continue through ``search_after``. The guard
        raises before sending, with the offset the request would have used.
        """
        size = (
            self.dialect.default_page_size
            if page_size is None
            else min(page_size, self.dialect.max_page_size)
        )
        effective_page = self.dialect.page_start if page is None else page
        offset = (effective_page - self.dialect.page_start) * size
        if offset >= MAX_OFFSET_RECORDS:
            raise ConfigurationError(
                f"Position paging stops at record {MAX_OFFSET_RECORDS}: the "
                f"requested page would use offset={offset} with "
                f"limit={size}. Walk deeper pages with iterate() or "
                "cursor= instead."
            )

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
        if cursor is None:
            self._check_offset_window(page, page_size)
        return super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E:
        merged: dict[str, Any] = dict(params or {})
        merged.setdefault("item-type", self.item_type)
        merged.setdefault("identifier", self._normalize_id(str(id)))
        return await super().get(id, select=select, params=merged)

    @override
    async def exists(self, id: str | int) -> bool:
        params = {**self._default_params(), "identifier": self._normalize_id(str(id))}
        try:
            await self._client.request("HEAD", RETRIEVE_BY_ID_PATH, params=params)
        except NotFoundError:
            return False
        except APIError as error:
            if error.status_code not in (HTTPStatus.METHOD_NOT_ALLOWED, 501):
                raise
            try:
                response = await self._client.request(
                    "GET", RETRIEVE_BY_ID_PATH, params=params
                )
            except NotFoundError:
                return False
            body = self._client._parse_body(response)
            if (
                isinstance(body, dict)
                and isinstance(body.get("items"), list)
                and not body["items"]
            ):
                return False
        return True


class FundersResource(OpenPolicyFinderResource[Funder]):
    """Funder records (``item-type=funder``), filterable with FunderFilters."""

    path = RETRIEVE_PATH
    model = Funder
    item_type = "funder"


class FunderGroupsResource(OpenPolicyFinderResource[FunderGroup]):
    """Funder group records (``item-type=funder_group``).

    The documentation lists no filter fields for this item type, so
    ``search()`` accepts only paging arguments and ``params=``.
    """

    path = RETRIEVE_PATH
    model = FunderGroup
    item_type = "funder_group"


class PublishersResource(OpenPolicyFinderResource[Publisher]):
    """Publisher records (``item-type=publisher``)."""

    path = RETRIEVE_PATH
    model = Publisher
    item_type = "publisher"


class PoliciesResource(OpenPolicyFinderResource[PublisherPolicy]):
    """Publisher policy records (``item-type=publisher_policy``)."""

    path = RETRIEVE_PATH
    model = PublisherPolicy
    item_type = "publisher_policy"


class JournalsResource(OpenPolicyFinderResource[Publication]):
    """Journal records (``item-type=publication``).

    ``get()`` takes the numeric id or an ISSN of the journal, because the
    ``identifier`` parameter of ``/retrieve_by_id`` accepts both.
    """

    path = RETRIEVE_PATH
    model = Publication
    item_type = "publication"


class RepositoriesResource(OpenPolicyFinderResource[Repository]):
    """Repository records (``item-type=repository``), the OpenDOAR directory."""

    path = RETRIEVE_PATH
    model = Repository
    item_type = "repository"


__all__ = [
    "FunderGroupsResource",
    "FundersResource",
    "JournalsResource",
    "OpenPolicyFinderResource",
    "PoliciesResource",
    "PublishersResource",
    "RepositoriesResource",
]
