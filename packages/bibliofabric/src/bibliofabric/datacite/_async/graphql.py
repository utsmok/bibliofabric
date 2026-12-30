"""Client for the public DataCite GraphQL API."""

import logging
import warnings
from collections.abc import Mapping
from typing import Any

from bibliofabric import BaseApiClient, attached_request
from bibliofabric.exceptions import APIError, ConfigurationError

logger = logging.getLogger(__name__)

GRAPHQL_PATH = "graphql"
GRAPHQL_DEPRECATION_MESSAGE = (
    "DataCite will retire the GraphQL API in July 2027; "
    "use the DataCite REST resources instead."
)


class GraphqlResource:
    """The public GraphQL API of DataCite.

    The schema covers the same records as the REST API (works, persons,
    organizations, repositories, funders, prefixes, and events) and adds the
    connections between them. Queries need no credentials. The schema also
    lists three mutations (``createClaim``, ``deleteClaim``, and
    ``updateUserProfile``); they need a bearer token and are out of scope.

    DataCite will retire the GraphQL API in July 2027 and asks its users to
    move to the REST API (announced on the DataCite support portal). New
    code should use the REST resources of this client.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def query(
        self,
        query: str,
        variables: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run one GraphQL query and return its ``data`` object.

        Args:
            query: The GraphQL document, for example
                ``{ work(id: "https://doi.org/10.5438/0012") { doi } }``.
            variables: Values for the variables that ``query`` declares.

        Returns:
            The ``data`` object of the answer, as plain dictionaries and
            lists. The answer shape follows the query, so the client does
            not validate it.

        Raises:
            ConfigurationError: ``query`` is empty.
            APIError: DataCite rejected the query, or a field failed. The
                ``body`` of the error holds the ``errors`` list that
                DataCite sent.
        """
        warnings.warn(
            GRAPHQL_DEPRECATION_MESSAGE,
            DeprecationWarning,
            stacklevel=2,
        )
        if not query.strip():
            raise ConfigurationError("query must be a non-empty GraphQL document.")
        payload: dict[str, Any] = {"query": query}
        if variables:
            payload["variables"] = dict(variables)
        response = await self._client.request(
            "POST", GRAPHQL_PATH, json=payload, retry=True
        )
        body = self._client._parse_body(response)
        request = attached_request(response)
        if not isinstance(body, dict):
            raise APIError(
                "DataCite GraphQL answered without a JSON object.",
                body=body,
                request=request,
                response=response,
            )
        errors = body.get("errors")
        if errors:
            raise APIError(
                _summarize_errors(errors),
                body=body,
                request=request,
                response=response,
            )
        data = body.get("data")
        if not isinstance(data, dict):
            raise APIError(
                "DataCite GraphQL answered without a data object.",
                body=body,
                request=request,
                response=response,
            )
        logger.debug("DataCite GraphQL query returned %d top-level fields.", len(data))
        return data


def _summarize_errors(errors: Any) -> str:
    """Return one message that lists every GraphQL error.

    The ``errors`` entries are objects with a ``message`` upstream, but a
    bare string is valid GraphQL too; both forms count as one error each.
    """
    if isinstance(errors, list):
        messages = [
            str(error.get("message", error)) if isinstance(error, dict) else str(error)
            for error in errors
            if error is not None
        ]
    else:
        messages = [str(errors)]
    joined = "; ".join(message for message in messages if message)
    if joined:
        return f"DataCite GraphQL reported {len(messages)} error(s): {joined}"
    return "DataCite GraphQL reported an error without a message."


__all__ = ["GraphqlResource"]
