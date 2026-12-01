"""Resource clients for the routes of the ChemRxiv public API.

The ``/items`` routes page by ``skip``/``limit`` offset; the listing routes
(``/categories``, ``/subjects``, ``/licenses``) answer one unpaged list.
"""

from collections.abc import Mapping, Sequence
from http import HTTPStatus
from typing import Any, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import Resource, attached_request, unsupported_operation
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError
from bibliofabric.ids import normalize_doi

from ..dialect import CHEMRXIV_DIALECT, CHEMRXIV_LIST_DIALECT, sort_token
from ..filters import ItemFilters, item_filter_params
from ..models import Category, Item, License, Subject
from ..unwrapper import ListUnwrapper


class ItemsResource(Resource[Item]):
    """Client for the ``/items`` routes.

    ``search()`` and its derived methods page by ``skip``/``limit`` offset.
    ``get()`` reads ``/items/{id}`` by item id, ``by_doi()`` reads
    ``/items/doi/{doi}``. Every version of an item is a full item record;
    ``versionRefs`` on a record names the item id of each version.
    """

    path = "items"
    model = Item
    dialect = CHEMRXIV_DIALECT
    batch_size = 0

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Translate an :class:`ItemFilters` instance into query parameters."""
        if filters is None:
            return {}
        if isinstance(filters, Mapping):
            return dict(filters)
        if not isinstance(filters, ItemFilters):
            raise TypeError(
                f"items.search filters must be ItemFilters, "
                f"got {type(filters).__name__}."
            )
        return dict(item_filter_params(filters))

    @override
    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Return the ``sort`` wire token (``PUBLISHED_DATE_DESC``)."""
        if isinstance(sort, str):
            return {"sort": sort_token(sort)}
        raise TypeError(
            f"items.search sort must be one sort value, got a sequence: {sort!r}."
        )

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Item:
        """Return one item by its id; a miss raises ``NotFoundError``.

        Withdrawn items answer HTTP 410, which raises ``NotFoundError`` too.
        """
        try:
            return await super().get(id, select=select, params=params)
        except NotFoundError:
            raise
        except APIError as error:
            if error.status_code == HTTPStatus.GONE:
                raise NotFoundError(
                    f"No ChemRxiv item with id {id!r}; the preprint was withdrawn.",
                    request=error.request,
                    response=error.response,
                ) from None
            raise

    async def by_doi(self, doi: str) -> Item:
        """Return one item by its DOI; a miss raises ``NotFoundError``.

        ``doi`` accepts the bare DOI (``10.26434/chemrxiv-2024-25hj6``) and a
        ``doi.org`` URL. The version suffix is part of a ChemRxiv DOI when it
        was registered with one (``10.26434/chemrxiv.8011268.v1``), so it is
        kept verbatim.
        """
        wanted = normalize_doi(doi)
        if not wanted:
            raise ConfigurationError(f"not a recognizable DOI: {doi!r}")
        path = f"items/doi/{quote(wanted, safe='/')}"
        try:
            response = await self._client.request("GET", path)
        except NotFoundError:
            raise
        except APIError as error:
            if error.status_code == HTTPStatus.GONE:
                raise NotFoundError(
                    f"No ChemRxiv item with DOI {doi!r}; the preprint was withdrawn.",
                    request=error.request,
                    response=error.response,
                ) from None
            raise
        body = self._client._parse_body(response)
        return self._validate(
            body,
            request=attached_request(response),
            response=response,
        )


class CategoriesResource(Resource[Category]):
    """Client for the ``/categories`` route.

    The route answers one unpaged list of every category with its id, name,
    description, preprint count, and parent category id. ``search()``
    returns the list as one page; ``iterate()`` and ``collect()`` yield the
    categories.
    """

    path = "categories"
    model = Category
    dialect = CHEMRXIV_LIST_DIALECT
    batch_size = 0

    get = unsupported_operation("get", use="search() or collect()")
    exists = unsupported_operation("exists", use="search() or collect()")

    @property
    @override
    def _unwrapper(self) -> ListUnwrapper:
        return ListUnwrapper("categories")


class SubjectsResource(Resource[Subject]):
    """Client for the ``/subjects`` route.

    The route answers one unpaged list of every top-level subject with its
    id, name, description, and preprint count. Subject ids filter
    ``items.search()`` through ``ItemFilters.subject_ids``. The route is not
    in the last published ChemRxiv specification, but the same platform
    route serves on the live Cambridge Open Engage instances and item
    records carry their subject; see ``docs/chemrxiv/upstream-quirks.md``.
    """

    path = "subjects"
    model = Subject
    dialect = CHEMRXIV_LIST_DIALECT
    batch_size = 0

    get = unsupported_operation("get", use="search() or collect()")
    exists = unsupported_operation("exists", use="search() or collect()")

    @property
    @override
    def _unwrapper(self) -> ListUnwrapper:
        return ListUnwrapper("subjects")


class LicensesResource(Resource[License]):
    """Client for the ``/licenses`` route.

    The route answers one unpaged list of every license with its id, name,
    description, and URL. License ids filter ``items.search()`` through
    ``ItemFilters.search_license``.
    """

    path = "licenses"
    model = License
    dialect = CHEMRXIV_LIST_DIALECT
    batch_size = 0

    get = unsupported_operation("get", use="search() or collect()")
    exists = unsupported_operation("exists", use="search() or collect()")

    @property
    @override
    def _unwrapper(self) -> ListUnwrapper:
        return ListUnwrapper("licenses")


__all__ = [
    "CategoriesResource",
    "ItemsResource",
    "LicensesResource",
    "SubjectsResource",
]
