"""Client for the CORE discovery and recommendation endpoints."""

from collections.abc import Sequence

from bibliofabric import unsupported_operation, validate_model
from bibliofabric._async.resources import Resource, attached_request

from ..models import DiscoveryResult, Output


class DiscoveryResource(Resource[DiscoveryResult]):
    """Client for the ``POST /discover`` full text finder.

    The route answers the deposit metadata of a repository submission with
    the best full text link CORE can find for it.
    """

    path = "discover"
    model = DiscoveryResult
    batch_size = 0

    get = unsupported_operation("get", use="find()")
    exists = unsupported_operation("exists", use="find()")
    search = unsupported_operation("search", use="find()")
    iterate = unsupported_operation("iterate", use="find()")
    collect = unsupported_operation("collect", use="find()")
    first = unsupported_operation("first", use="find()")
    count = unsupported_operation("count", use="find()")

    async def find(
        self,
        *,
        doi: str,
        title: str = "",
        year: int | None = None,
        eprints_id: str = "",
        plugin_id: str = "",
        referrer: str = "",
    ) -> DiscoveryResult:
        """Find the best full text link for one deposit.

        ``doi`` is the match key of the route; the remaining fields are the
        deposit metadata the published document marks as required, sent as
        empty values when the caller does not have them.
        """
        body: dict[str, object] = {
            "doi": doi,
            "title": title,
            "eprints_id": eprints_id,
            "plugin_id": plugin_id,
            "referrer": referrer,
        }
        if year is not None:
            body["year"] = year
        response = await self._client.request("POST", self.path, json=body, retry=True)
        return validate_model(
            DiscoveryResult,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )


class RecommendationsResource(Resource[Output]):
    """Client for the ``POST /recommend`` recommender.

    The route answers recommendation input with the recommended record;
    the published document types the answer as a single Output.
    """

    path = "recommend"
    model = Output
    batch_size = 0

    get = unsupported_operation("get", use="find()")
    exists = unsupported_operation("exists", use="find()")
    search = unsupported_operation("search", use="find()")
    iterate = unsupported_operation("iterate", use="find()")
    collect = unsupported_operation("collect", use="find()")
    first = unsupported_operation("first", use="find()")
    count = unsupported_operation("count", use="find()")

    async def find(
        self,
        *,
        text: str = "",
        identifier: str = "",
        abstract: str = "",
        authors: Sequence[str] = (),
        title: str = "",
        result_type: str | None = None,
        data_provider_id: int | None = None,
        limit: int | None = None,
    ) -> Output:
        """Return the record the recommender suggests for the given input.

        ``identifier`` accepts a CORE id with the ``core:`` prefix or any
        external identifier; the more fields the call carries, the better
        the recommendation.
        """
        body: dict[str, object] = {
            "text": text,
            "identifier": identifier,
            "abstract": abstract,
            "authors": list(authors),
            "title": title,
        }
        if result_type is not None:
            body["result_type"] = result_type
        if data_provider_id is not None:
            body["data_provider_id"] = data_provider_id
        if limit is not None:
            body["limit"] = limit
        response = await self._client.request("POST", self.path, json=body, retry=True)
        return validate_model(
            Output,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )


__all__ = ["DiscoveryResource", "RecommendationsResource"]
