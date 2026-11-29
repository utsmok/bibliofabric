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

from bibliofabric import Page, attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError, ValidationError

from ..dialect import dialect_with
from ..filters import (
    ClientFilters,
    ClientPrefixFilters,
    PrefixFilters,
    ProviderFilters,
    ProviderPrefixFilters,
    RepositoryFilters,
    serialize_filter_params,
)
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
from .dialect import DataCiteResourceClient
from .dois import ActivitiesClient, DoisClient


async def _totals(
    client: DataCiteResourceClient[Any],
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
    body = client._client.parse_json(response)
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
    client: DataCiteResourceClient[Any],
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
    account = client.normalize_id(id)
    if not account:
        raise ConfigurationError(
            f"{type(client).__name__}.activities requires a non-empty id."
        )
    scoped = ActivitiesClient(
        client._client, path=f"{route}/{quote(account, safe='')}/activities"
    )
    result = await scoped.search(page=page, page_size=page_size)
    return replace(result, next_cursor=None)


def _scoped_dois_filters(
    client: DataCiteResourceClient[Any],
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


class ClientsClient(DataCiteResourceClient[DataCiteClientRecord]):
    """Client for the ``/clients`` endpoint."""

    path = "clients"
    model = DataCiteClientRecord
    dialect = dialect_with("fields[clients]")
    filters_model = ClientFilters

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
        **kwargs: Any,
    ) -> Page[DataCiteDoi]:
        """Return one page of the DOIs registered by this client.

        Keyword arguments forward to :meth:`bibliofabric.ResourceClient.search`
        (``query``, ``sort``, ``page_size``, ``cursor``, ``select``, and
        friends). ``filters`` adds more criteria; the id decides the
        ``client-id`` criterion.
        """
        params = _scoped_dois_filters(self, "client-id", id, filters)
        return await DoisClient(self._client).search(params, **kwargs)

    async def activities(
        self, id: str, *, page: int | None = None, page_size: int | None = None
    ) -> Page[DataCiteActivity]:
        """Return one page of the provenance activities of this client.

        Numbered paging only: upstream's next link leaves the client's own
        activities (see :func:`_account_activities`), so the page's
        ``next_cursor`` is always ``None``.
        """
        return await _account_activities(self, "clients", id, page, page_size)


class ProvidersClient(DataCiteResourceClient[DataCiteProvider]):
    """Client for the ``/providers`` endpoint."""

    path = "providers"
    model = DataCiteProvider
    dialect = dialect_with("fields[providers]")
    filters_model = ProviderFilters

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
        **kwargs: Any,
    ) -> Page[DataCiteDoi]:
        """Return one page of the DOIs registered under this provider.

        ``filters`` adds more criteria; the id decides the ``provider-id``
        criterion.
        """
        params = _scoped_dois_filters(self, "provider-id", id, filters)
        return await DoisClient(self._client).search(params, **kwargs)

    async def activities(
        self, id: str, *, page: int | None = None, page_size: int | None = None
    ) -> Page[DataCiteActivity]:
        """Return one page of the provenance activities of this provider.

        Numbered paging only; the page's ``next_cursor`` is always ``None``
        (see :meth:`ClientsClient.activities`).
        """
        return await _account_activities(self, "providers", id, page, page_size)


class RepositoriesClient(DataCiteResourceClient[DataCiteRepository]):
    """Client for the ``/repositories`` endpoint.

    The route is an alias of ``/clients`` and serves every account,
    periodicals included; ids match :class:`ClientsClient` ids
    (``datacite.datacite``).
    """

    path = "repositories"
    model = DataCiteRepository
    dialect = dialect_with("fields[repositories]")
    filters_model = RepositoryFilters

    async def dois(
        self,
        id: str,
        *,
        filters: BaseModel | Mapping[str, Any] | None = None,
        **kwargs: Any,
    ) -> Page[DataCiteDoi]:
        """Return one page of the DOIs registered by this repository.

        ``filters`` adds more criteria; the id decides the ``client-id``
        criterion.
        """
        params = _scoped_dois_filters(self, "client-id", id, filters)
        return await DoisClient(self._client).search(params, **kwargs)


class PrefixesClient(DataCiteResourceClient[DataCitePrefix]):
    """Client for the ``/prefixes`` endpoint."""

    path = "prefixes"
    model = DataCitePrefix
    dialect = dialect_with("fields[prefixes]")
    filters_model = PrefixFilters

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
                "PrefixesClient.totals requires a non-empty client_id: "
                "the route answers 204 No Content without client-id."
            )
        params = serialize_filter_params({"client-id": client_id})
        return await _totals(self, "prefixes/totals", params)

    async def dois(
        self,
        id: str,
        *,
        filters: BaseModel | Mapping[str, Any] | None = None,
        **kwargs: Any,
    ) -> Page[DataCiteDoi]:
        """Return one page of the DOIs registered under this prefix.

        ``filters`` adds more criteria; the id decides the ``prefix``
        criterion.
        """
        params = _scoped_dois_filters(self, "prefix", id, filters)
        return await DoisClient(self._client).search(params, **kwargs)


class ClientPrefixesClient(DataCiteResourceClient[DataCiteClientPrefix]):
    """Client for the ``/client-prefixes`` endpoint."""

    path = "client-prefixes"
    model = DataCiteClientPrefix
    dialect = dialect_with("fields[client-prefixes]")
    filters_model = ClientPrefixFilters


class ProviderPrefixesClient(DataCiteResourceClient[DataCiteProviderPrefix]):
    """Client for the ``/provider-prefixes`` endpoint."""

    path = "provider-prefixes"
    model = DataCiteProviderPrefix
    dialect = dialect_with("fields[provider-prefixes]")
    filters_model = ProviderPrefixFilters


__all__ = [
    "ClientPrefixesClient",
    "ClientsClient",
    "PrefixesClient",
    "ProviderPrefixesClient",
    "ProvidersClient",
    "RepositoriesClient",
]
