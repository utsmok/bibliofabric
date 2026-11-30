"""Client for the CORE data provider endpoints."""

from collections.abc import Mapping
from typing import Any, override

from bibliofabric import OnError, Page, validate_model
from bibliofabric._async.resources import attached_request
from bibliofabric.exceptions import ConfigurationError, ValidationError

from ..models import DataProvider, DataProviderStats, Output
from .dialect import CoreResource


class DataProvidersResource(CoreResource[DataProvider]):
    """Client for the ``/data-providers`` endpoints and their search."""

    path = "data-providers"
    model = DataProvider
    entity_type = "data-providers"

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare numeric provider id the route requires."""
        text = value.strip()
        if not text.isdigit():
            raise ConfigurationError(
                f"{value!r} is not a CORE data provider id (expected digits)."
            )
        return text

    async def stats(self, id: str | int) -> DataProviderStats:
        """Return the harvest counts and history of one data provider."""
        response = await self._client.request(
            "GET", f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/stats"
        )
        return validate_model(
            DataProviderStats,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def stats_history(
        self,
        id: str | int,
        *,
        deposit_history: bool = False,
        raw_stats: bool = False,
        set_name: str = "",
        refresh: bool = False,
    ) -> DataProviderStats:
        """Return the harvest stats of one provider over its OAI set.

        The POST variant of :meth:`stats` adds the ``deposit_history`` and
        ``refresh`` controls the GET route does not carry. ``set_name``
        selects one OAI set of the provider's repository.
        """
        body = {
            "identifier": int(self._normalize_id(str(id))),
            "deposit_history": deposit_history,
            "raw_stats": raw_stats,
            "set": set_name,
            "refresh": refresh,
        }
        response = await self._client.request(
            "POST",
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/stats",
            json=body,
            retry=True,
        )
        return validate_model(
            DataProviderStats,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def outputs(
        self,
        id: str | int,
        filters: Mapping[str, Any] | None = None,
        *,
        query: str = "",
        sort: str | None = None,
        page_size: int | None = None,
        page: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Output]:
        """Search the outputs harvested from one data provider.

        The route is the works-style simple search scoped to the provider
        and documents a 10,000-result ceiling. ``sort`` is the raw route
        value, which defaults to ``relevance`` upstream.
        """
        query_params = self._search_params(
            filters=filters,
            query=query,
            page=page,
            page_size=page_size,
            params=params,
        )
        if sort is not None:
            query_params["sort"] = sort
        response = await self._client.request(
            "GET",
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/outputs",
            params=query_params,
        )
        body = self._client._parse_body(response)
        unwrapper = self._client._unwrapper
        with self._unwrap_context(response):
            results = self._validate_children(
                unwrapper.results(body),
                Output,
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            )
            return Page(
                results=results,
                total=unwrapper.total(body),
                next_cursor=None,
                page=page,
                meta=unwrapper.meta(body),
            )


__all__ = ["DataProvidersResource"]
