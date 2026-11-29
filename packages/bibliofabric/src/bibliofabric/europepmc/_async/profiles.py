"""Client for the Europe PMC profile endpoint."""

from bibliofabric import BaseApiClient, attached_request, validate_model

from ..models import FieldsResponse, ProfileResponse


class ProfilesResource:
    """Client for the ``/profile`` and ``/fields`` endpoints.

    The profile route reports how many articles match one author or grant
    query per source and publication type; it is a single request, not paged.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the profiles client over an owning :class:`EuropePmcClient`."""
        self._client = client

    async def profile(
        self, query: str, *, profile_type: str = "all", synonym: bool = False
    ) -> ProfileResponse:
        """Return the article counts of one profile query.

        Args:
            query: Europe PMC query string, usually an author query such as
                ``'AUTH:"Mok S"'`` or a grant query.
            profile_type: ``"all"``, ``"lite"``, or ``"core"``.
            synonym: Expand query terms with MeSH synonyms.
        """
        response = await self._client.request(
            "GET",
            "profile",
            params={
                "query": query,
                "profiletype": profile_type,
                "synonym": "true" if synonym else "false",
                "format": "json",
            },
        )
        body = self._client._parse_body(response)
        return validate_model(
            ProfileResponse,
            body,
            request=attached_request(response),
            response=response,
        )

    async def fields(self) -> FieldsResponse:
        """Return the searchable index terms of the REST search."""
        response = await self._client.request(
            "GET", "fields", params={"format": "json"}
        )
        body = self._client._parse_body(response)
        return validate_model(
            FieldsResponse,
            body,
            request=attached_request(response),
            response=response,
        )


__all__ = ["ProfilesResource"]
