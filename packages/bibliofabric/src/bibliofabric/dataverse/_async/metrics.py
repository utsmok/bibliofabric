"""Client for the Dataverse metrics endpoints."""

from collections.abc import Mapping
from typing import Any

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ..dialect import validate_metric_name, validate_month
from ..models import MetricResponse

_DATA_LOCATIONS = frozenset({"local", "remote", "all"})


class MetricsResource:
    """Client for the ``/info/metrics`` endpoints.

    One method covers the endpoint matrix of the metrics API: ``name``
    is the metric path (``dataverses``, ``datasets``,
    ``datasets/bySubject``, ``files/byType``, ``downloads``,
    ``makeDataCount/viewsTotal``, ``tree``), and the ``monthly``,
    ``month``, and ``days`` arguments build the ``/monthly``,
    ``/toMonth/{month}``, and ``/pastDays/{days}`` suffixes. Single-count
    metrics answer ``count``; time series and per-item metrics answer a
    list under :attr:`MetricResponse.data`. The routes answer JSON; the
    CSV forms the documentation mentions ride ``client.stream()`` with
    an ``Accept: text/csv`` header.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def get(
        self,
        name: str,
        *,
        monthly: bool | None = None,
        month: str | None = None,
        days: int | None = None,
        parent_alias: str | None = None,
        data_location: str | None = None,
        country: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> MetricResponse:
        """Fetch one metric.

        ``monthly``, ``month``, and ``days`` are mutually exclusive.
        ``parent_alias`` scopes the metric to one collection subtree,
        ``data_location`` (``local``, ``remote``, or ``all``) applies to
        dataset metrics, and ``country`` (an ISO 3166 code) to the Make
        Data Count metrics.

        Raises:
            ConfigurationError: ``name`` is not a metric path, the three
                time arguments combine, ``month`` is not ``YYYY-MM``,
                ``days`` is not positive, or ``data_location`` is not
                one of the three values.
        """
        switches = [
            flag
            for flag in (bool(monthly), month is not None, days is not None)
            if flag
        ]
        if len(switches) > 1:
            raise ConfigurationError(
                "Pass monthly, month, or days, not more than one: they "
                "address different suffixes of the same route."
            )
        if data_location is not None and data_location not in _DATA_LOCATIONS:
            raise ConfigurationError(
                f"data_location must be one of {sorted(_DATA_LOCATIONS)}, "
                f"got {data_location!r}."
            )
        if days is not None and days <= 0:
            raise ConfigurationError(f"days must be positive, got {days}.")
        path = f"info/metrics/{validate_metric_name(name)}"
        if monthly:
            path += "/monthly"
        elif month is not None:
            path += f"/toMonth/{validate_month(month)}"
        elif days is not None:
            path += f"/pastDays/{days}"
        merged: dict[str, Any] = dict(params) if params else {}
        if parent_alias is not None:
            merged["parentAlias"] = parent_alias
        if data_location is not None:
            merged["dataLocation"] = data_location
        if country is not None:
            merged["country"] = country
        response = await self._client.request("GET", path, params=merged or None)
        body = self._client._parse_body(response)
        if not isinstance(body, dict) or not isinstance(body.get("data"), (dict, list)):
            raise APIError(
                "The metrics route answered no data member.",
                request=attached_request(response),
                response=response,
            )
        data = body["data"]
        count = data.get("count") if isinstance(data, dict) else None
        if isinstance(count, bool) or not isinstance(count, int):
            count = None
        return validate_model(
            MetricResponse,
            {"data": data, "count": count},
            request=attached_request(response),
            response=response,
        )


__all__ = ["MetricsResource"]
