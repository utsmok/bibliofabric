"""Client for the NASA ADS metrics endpoints.

The metrics service aggregates publications, citations, reads, downloads,
and bibliometric indicators for a list of bibcodes. ``POST /metrics`` takes
the bibcode list plus the optional ``types`` and ``histograms`` selections;
``GET /metrics/{bibcode}`` returns the basic, citation, and histogram
sections for one bibcode (the route documents no indicators and no time
series).

Sources: the ``Metrics_API_Python`` notebook and the ``metrics.yaml`` OpenAPI
service in the ``adsabs-dev-api`` repository.
"""

from collections.abc import Mapping, Sequence
from typing import Any, Literal, override

from bibliofabric import (
    ConfigurationError,
    attached_request,
    unsupported_operation,
)
from bibliofabric.exceptions import validate_model

from ..dialect import NASADS_DIALECT
from ..models import MetricsResponse
from .records import _check_bibcodes
from .resources import NasAdsResource

MetricsType = Literal["basic", "citations", "indicators", "histograms", "timeseries"]
"""One family of metrics. Omit ``types`` to receive all of them."""

MetricsHistogram = Literal["publications", "reads", "downloads", "citations"]
"""One histogram group. Only read when ``types`` contains ``"histograms"``."""


class MetricsResource(NasAdsResource[MetricsResponse]):
    """Client for the ``metrics`` endpoints."""

    path = "metrics"
    model = MetricsResponse
    dialect = NASADS_DIALECT

    search = unsupported_operation("search", use="compute()")
    iterate = unsupported_operation("iterate", use="compute()")
    count = unsupported_operation("count", use="compute()")
    collect = unsupported_operation("collect", use="compute()")
    first = unsupported_operation("first", use="compute()")
    batch_get = unsupported_operation("batch_get", use="compute()")
    exists = unsupported_operation("exists", use="get()")

    async def compute(
        self,
        bibcodes: Sequence[str],
        *,
        types: Sequence[MetricsType] | None = None,
        histograms: Sequence[MetricsHistogram] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> MetricsResponse:
        """Compute metrics for a list of bibcodes through ``POST /metrics``.

        ``types`` selects the returned sections (``"basic"``, ``"citations"``,
        ``"indicators"``, ``"histograms"``, ``"timeseries"``); omitting it
        returns everything. ``histograms`` narrows the histogram groups and
        applies only when ``types`` contains ``"histograms"``. Bibcodes the
        service cannot find land in ``MetricsResponse.skipped_bibcodes``.
        """
        normalized = _check_bibcodes(bibcodes, "metrics.compute")
        body: dict[str, Any] = {"bibcodes": normalized}
        if types is not None:
            body["types"] = list(types)
        if histograms is not None:
            body["histograms"] = list(histograms)
        response = await self._client.request(
            "POST",
            self.path,
            json=body,
            params=params,
            retry=True,
        )
        parsed = self._client._parse_body(response)
        return validate_model(
            MetricsResponse,
            parsed,
            request=attached_request(response),
            response=response,
        )

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> MetricsResponse:
        """Fetch the metrics of one bibcode through ``GET /metrics/{bibcode}``.

        The route answers with the basic, citation, and histogram sections;
        it does not return indicators or a time series. It takes no field
        selection, so ``select`` must stay ``None``.
        """
        if select is not None:
            raise ConfigurationError(
                "metrics.get() takes no field selection; the route answers "
                "with the fixed metrics sections."
            )
        normalized = self._normalize_id(str(id))
        if not normalized:
            raise ConfigurationError("metrics.get() requires a non-empty bibcode.")
        response = await self._client.request(
            "GET",
            f"{self.path}/{normalized}",
            params=params,
        )
        parsed = self._client._parse_body(response)
        return validate_model(
            MetricsResponse,
            parsed,
            request=attached_request(response),
            response=response,
        )


__all__ = ["MetricsHistogram", "MetricsResource", "MetricsType"]
