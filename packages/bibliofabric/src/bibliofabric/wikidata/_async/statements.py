"""Client for the Wikibase REST statement routes."""

from urllib.parse import quote

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ..dialect import REST_PREFIX
from ..ids import normalize_wikidata_id
from ..models import RestStatement, StatementsByProperty


class StatementsResource:
    """Client for the REST statement routes.

    Statements exist in two shapes. This client serves the REST shape
    (``{"type": ..., "content": ...}`` values, list qualifiers); the Action
    API shape lives in :attr:`WikidataClient.entities` and
    :attr:`WikidataClient.claims`.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource client on a ``WikidataClient``."""
        self._client = client

    async def for_entity(
        self,
        id: str,
        *,
        property: str | None = None,
    ) -> StatementsByProperty:
        """Return the statements of an item or property, keyed by property id.

        Args:
            id: Item id (``Q42``) or property id (``P31``); the REST
                statements routes serve these two entity kinds only, so any
                other id raises ``ConfigurationError`` before a request is
                sent.
            property: Restrict to one property id through the ``property``
                query parameter of the ``/statements`` route.
        """
        normalized = normalize_wikidata_id(id)
        if normalized[0] == "Q":
            segment = "items"
        elif normalized[0] == "P":
            segment = "properties"
        else:
            raise ConfigurationError(
                "The REST statements routes serve items and properties; "
                f"{normalized!r} must be fetched through the Action API "
                "(wbgetentities)."
            )
        request_params = (
            {"property": normalize_wikidata_id(property)}
            if property is not None
            else None
        )
        response = await self._client.request(
            "GET",
            f"{REST_PREFIX}/entities/{segment}/{normalized}/statements",
            params=request_params,
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The REST statements route answered {type(body).__name__} "
                "instead of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        result: StatementsByProperty = {}
        for property_id, records in body.items():
            if not isinstance(records, list):
                continue
            result[property_id] = [
                validate_model(
                    RestStatement,
                    record,
                    request=attached_request(response),
                    response=response,
                )
                for record in records
                if isinstance(record, dict)
            ]
        return result

    async def get(self, statement_id: str) -> RestStatement:
        """Return one statement by its id (``Q42$F078E5B3-...``).

        Statement ids carry ``$``; an id without one raises
        ``ConfigurationError``. The ``$`` is URL-encoded in the route.
        """
        if "$" not in statement_id:
            raise ConfigurationError(
                f"Expected a statement id such as 'Q42$<uuid>', got {statement_id!r}."
            )
        response = await self._client.request(
            "GET", f"{REST_PREFIX}/statements/{quote(statement_id, safe='')}"
        )
        return validate_model(
            RestStatement,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )


__all__ = ["StatementsResource"]
