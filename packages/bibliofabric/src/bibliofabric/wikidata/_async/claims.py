"""Client for ``wbgetclaims``."""

from typing import Literal, cast

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError

from ..dialect import ACTION_PATH
from ..ids import normalize_wikidata_id
from ..models import Claim, ClaimsByProperty
from ..unwrapper import WikidataUnwrapper


class ClaimsResource:
    """Client for the claims of one entity via ``wbgetclaims``.

    For full entity payloads with claims included, prefer
    :attr:`WikidataClient.entities`; ``wbgetclaims`` filters the claims of
    one entity by property and rank.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource client on a ``WikidataClient``."""
        self._client = client

    async def get(
        self,
        id: str,
        *,
        property_id: str | None = None,
        rank: Literal["deprecated", "normal", "preferred"] | None = None,
    ) -> ClaimsByProperty:
        """Return the claims of ``id``, keyed by property id.

        Args:
            id: Entity id (``Q42``) or a URL form.
            property_id: Restrict to one property (``P18``).
            rank: ``"deprecated"``, ``"normal"``, or ``"preferred"``. Any
                other value makes the API answer ``badvalue`` (verified on
                2026-11-27), so the type rejects it before a request.

        Returns:
            A dict of property id to the :class:`~bibliofabric.wikidata.Claim`
            records. An entity without claims answers ``{}``.
        """
        request_params: dict[str, str] = {
            "action": "wbgetclaims",
            "format": "json",
            "entity": normalize_wikidata_id(id),
        }
        if property_id is not None:
            request_params["property"] = normalize_wikidata_id(property_id)
        if rank is not None:
            request_params["rank"] = rank
        response = await self._client.request("GET", ACTION_PATH, params=request_params)
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The wbgetclaims route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        cast(WikidataUnwrapper, self._client._unwrapper).results(
            body, request=attached_request(response), response=response
        )  # raises on soft errors
        claims = body.get("claims")
        if not isinstance(claims, dict):
            return {}
        result: ClaimsByProperty = {}
        for key, records in claims.items():
            if not isinstance(records, list):
                continue
            result[key] = [
                validate_model(
                    Claim,
                    record,
                    request=attached_request(response),
                    response=response,
                )
                for record in records
                if isinstance(record, dict)
            ]
        return result


__all__ = ["ClaimsResource"]
