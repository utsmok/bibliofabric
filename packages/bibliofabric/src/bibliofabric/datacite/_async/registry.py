"""Clients for the account and prefix resources.

``/clients`` serves the repository accounts and ``/providers`` the members
behind them. ``/repositories`` is an alias of ``/clients`` that serves every
account, periodicals included. ``/prefixes`` serves the DOI prefixes, and
``/client-prefixes`` and ``/provider-prefixes`` the assignment ledger. The
account clients add ``activities()`` for the provenance log of one account;
the clients, providers, and prefixes clients add ``dois()`` and ``totals()``.
"""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import OnError, Page, attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.filters import serialize_filter_params

from ..dialect import DATACITE_ACCOUNT_SORT_OPTIONS, dialect_with
from ..models import (
    DataCiteActivity,
    DataCiteClientPrefix,
    DataCiteClientRecord,
    DataCiteDoi,
    DataCitePrefix,
    DataCiteProvider,
    DataCiteProviderPrefix,
    DataCiteRepository,
    DataCiteTotals,
)
from .dois import ActivitiesResource, DoisResource
from .resources import DataCiteResource


async def _totals(
    client: DataCiteResource[Any],
    path: str,
    params: Mapping[str, str] | None = None,
) -> list[DataCiteTotals]:
    """Fetch and validate one ``/totals`` statistics route.

    The route answers a bare array of statistic entries, not a JSON:API
    envelope. Any other body raises ``ValidationError``. A ``204 No Content``
    answer, which ``/prefixes/totals`` sends without ``client-id``, reads as
    no entries.
    """
    response = await client._client.request("GET", path, params=params)
    if response.status_code == httpx.codes.NO_CONTENT:
        return []
    body = client._client._parse_body(response)
    request = attached_request(response)
    if not isinstance(body, list):
        error = ValueError(f"expected a JSON array, got {type(body).__name__}")
        raise ValidationError(
            f"DataCite answered {path} without the expected JSON array.",
            raw=body,
            error=error,
            model_name="DataCiteTotals",
            request=request,
            response=response,
        )
    return [
        validate_model(DataCiteTotals, entry, request=request, response=response)
        for entry in body
    ]


async def _account_activities(
    client: DataCiteResource[Any],
    route: str,
    id: str,
    page: int | None,
    page_size: int | None,
) -> Page[DataCiteActivity]:
    """Fetch one page of the activities of one account.

    The ``links.next`` link of these routes points at the global
    ``/activities`` route, so the returned page carries no cursor. Walk the
    account's activities with ``page=``.
    """
    account = client._normalize_id(id)
    if not account:
        raise ConfigurationError(
            f"{type(client).__name__}.activities requires a non-empty id."
        )
    scoped = ActivitiesResource(
        client._client, path=f"{route}/{quote(account, safe='')}/activities"
    )
    result = await scoped.search(page=page, page_size=page_size)
    return replace(result, next_cursor=None)


def _scoped_dois_filters(
    client: DataCiteResource[Any],
    criterion: str,
    id: str,
    filters: BaseModel | Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Merge the id criterion of a ``dois()`` helper with caller filters.

    The id decides the scoping criterion (``client-id``, ``provider-id``, or
    ``prefix``); a same-named entry in ``filters`` loses. A blank id raises
    ``ConfigurationError``.
    """
    if not id.strip():
        raise ConfigurationError(
            f"{type(client).__name__}.dois requires a non-empty id."
        )
    merged: dict[str, Any] = {}
    if isinstance(filters, BaseModel):
        merged.update(filters.model_dump(exclude_none=True, by_alias=True))
    elif filters is not None:
        merged.update(
            {key: value for key, value in filters.items() if value is not None}
        )
    merged[criterion] = id.strip()
    return merged


class ClientsResource(DataCiteResource[DataCiteClientRecord]):
    """Client for the ``/clients`` endpoint."""

    path = "clients"
    model = DataCiteClientRecord
    dialect = dialect_with("fields[clients]")
    _sort_options = DATACITE_ACCOUNT_SORT_OPTIONS

    async def totals(
        self,
        *,
        provider_id: str | Sequence[str] | None = None,
        state: str | None = None,
    ) -> list[DataCiteTotals]:
        """Return per-client DOI production statistics (``/clients/totals``).

        ``provider_id`` narrows the entries to the clients of one provider,
        or of several when it is a sequence. ``state`` is documented
        upstream, but without a login it does not change the answer. The
        answer is not paged; without a provider it is large (about 1.5 MB).
        """
        params = serialize_filter_params({"provider-id": provider_id, "state": state})
        return await _totals(self, "clients/totals", params or None)

    async def dois(
        self,
        id: str,
        *,
        filters: BaseModel | Mapping[str, Any] | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[DataCiteDoi]:
        """Return one page of the DOIs registered by this client.

        Keyword arguments forward to :meth:`bibliofabric.Resource.search`
        (``query``, ``sort``, ``page_size``, ``cursor``, ``select``, and
        friends). ``filters`` adds more criteria; the id decides the
        ``client-id`` criterion.
        """
        params = _scoped_dois_filters(self, "client-id", id, filters)
        return await DoisResource(self._client).search(
            params,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def activities(
        self, id: str, *, page: int | None = None, page_size: int | None = None
    ) -> Page[DataCiteActivity]:
        """Return one page of the provenance activities of this client.

        Numbered paging only: upstream's next link leaves the client's own
        activities (see :func:`_account_activities`), so the page's
        ``next_cursor`` is always ``None``.
        """
        return await _account_activities(self, "clients", id, page, page_size)


class ProvidersResource(DataCiteResource[DataCiteProvider]):
    """Client for the ``/providers`` endpoint."""

    path = "providers"
    model = DataCiteProvider
    dialect = dialect_with("fields[providers]")
    _sort_options = DATACITE_ACCOUNT_SORT_OPTIONS

    async def totals(self, *, state: str | None = None) -> list[DataCiteTotals]:
        """Return per-provider DOI production statistics (``/providers/totals``).

        ``state`` is documented upstream, but without a login it does not
        change the answer. The answer is not paged (about 0.6 MB).
        """
        params = serialize_filter_params({"state": state})
        return await _totals(self, "providers/totals", params or None)

    async def dois(
        self,
        id: str,
        *,
        filters: BaseModel | Mapping[str, Any] | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[DataCiteDoi]:
        """Return one page of the DOIs registered under this provider.

        ``filters`` adds more criteria; the id decides the ``provider-id``
        criterion.
        """
        params = _scoped_dois_filters(self, "provider-id", id, filters)
        return await DoisResource(self._client).search(
            params,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def activities(
        self, id: str, *, page: int | None = None, page_size: int | None = None
    ) -> Page[DataCiteActivity]:
        """Return one page of the provenance activities of this provider.

        Numbered paging only; the page's ``next_cursor`` is always ``None``
        (see :meth:`ClientsResource.activities`).
        """
        return await _account_activities(self, "providers", id, page, page_size)


class RepositoriesResource(DataCiteResource[DataCiteRepository]):
    """Client for the ``/repositories`` endpoint.

    The route is an alias of ``/clients`` and serves every account,
    periodicals included; ids match :class:`ClientsResource` ids
    (``datacite.datacite``).
    """

    path = "repositories"
    model = DataCiteRepository
    dialect = dialect_with("fields[repositories]")
    _sort_options = DATACITE_ACCOUNT_SORT_OPTIONS

    async def dois(
        self,
        id: str,
        *,
        filters: BaseModel | Mapping[str, Any] | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[DataCiteDoi]:
        """Return one page of the DOIs registered by this repository.

        ``filters`` adds more criteria; the id decides the ``client-id``
        criterion.
        """
        params = _scoped_dois_filters(self, "client-id", id, filters)
        return await DoisResource(self._client).search(
            params,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )


class PrefixesResource(DataCiteResource[DataCitePrefix]):
    """Client for the ``/prefixes`` endpoint."""

    path = "prefixes"
    model = DataCitePrefix
    dialect = dialect_with("fields[prefixes]")
    _sort_options = DATACITE_ACCOUNT_SORT_OPTIONS

    async def totals(self, client_id: str | Sequence[str]) -> list[DataCiteTotals]:
        """Return DOI production statistics per prefix of one client.

        ``client_id`` is required and must be non-empty: without
        ``client-id`` the route ``/prefixes/totals`` answers
        ``204 No Content`` (verified 2026-11-28), so the method rejects a
        blank value before sending. A client without prefixes answers an
        empty list.
        """
        values = [client_id] if isinstance(client_id, str) else list(client_id)
        if not values or not all(str(value).strip() for value in values):
            raise ConfigurationError(
                "PrefixesResource.totals requires a non-empty client_id: "
                "the route answers 204 No Content without client-id."
            )
        params = serialize_filter_params({"client-id": client_id})
        return await _totals(self, "prefixes/totals", params)

    async def dois(
        self,
        id: str,
        *,
        filters: BaseModel | Mapping[str, Any] | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[DataCiteDoi]:
        """Return one page of the DOIs registered under this prefix.

        ``filters`` adds more criteria; the id decides the ``prefix``
        criterion.
        """
        params = _scoped_dois_filters(self, "prefix", id, filters)
        return await DoisResource(self._client).search(
            params,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )


class ClientPrefixesResource(DataCiteResource[DataCiteClientPrefix]):
    """Client for the ``/client-prefixes`` endpoint."""

    path = "client-prefixes"
    model = DataCiteClientPrefix
    dialect = dialect_with("fields[client-prefixes]")


class ProviderPrefixesResource(DataCiteResource[DataCiteProviderPrefix]):
    """Client for the ``/provider-prefixes`` endpoint."""

    path = "provider-prefixes"
    model = DataCiteProviderPrefix
    dialect = dialect_with("fields[provider-prefixes]")


__all__ = [
    "ClientPrefixesResource",
    "ClientsResource",
    "PrefixesResource",
    "ProviderPrefixesResource",
    "ProvidersResource",
    "RepositoriesResource",
]
