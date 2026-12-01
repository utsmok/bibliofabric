"""Client for the ``search/tokens`` endpoint."""

from collections.abc import Mapping
from typing import Any

from bibliofabric import attached_request, unsupported_operation
from bibliofabric.exceptions import ConfigurationError, validate_model

from ..dialect import NASADS_DIALECT
from ..models import TokenAnalysis
from .resources import NasAdsResource


class TokensResource(NasAdsResource[TokenAnalysis]):
    """Client for the ``search/tokens`` endpoint.

    The route splits a query string into the tokens the search engine
    parses; it is not described in the ADS OpenAPI document, so only the
    documented request parameter ``q`` is sent. :meth:`parse` is the only
    supported operation.
    """

    path = "search/tokens"
    model = TokenAnalysis
    dialect = NASADS_DIALECT

    search = unsupported_operation("search", use="parse()")
    iterate = unsupported_operation("iterate", use="parse()")
    count = unsupported_operation("count", use="parse()")
    collect = unsupported_operation("collect", use="parse()")
    first = unsupported_operation("first", use="parse()")
    batch_get = unsupported_operation("batch_get", use="parse()")
    get = unsupported_operation("get", use="parse()")
    exists = unsupported_operation("exists", use="parse()")

    async def parse(
        self,
        query: str,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> TokenAnalysis:
        """Return the tokens the search engine parses out of ``query``."""
        if not query.strip():
            raise ConfigurationError("parse() requires a non-empty query.")
        response = await self._client.request(
            "GET",
            self.path,
            params={"q": query, **(params or {})},
        )
        body = self._client._parse_body(response)
        return validate_model(
            TokenAnalysis, body, request=attached_request(response), response=response
        )


__all__ = ["TokensResource"]
