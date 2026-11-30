"""Client for the INSPIRE ``/authors`` collection."""

from bibliofabric import attached_request, validate_model

from ..models import AuthorRecord
from .resources import InspireHepResource


class AuthorsResource(InspireHepResource[AuthorRecord]):
    """Client for the ``/authors`` collection."""

    path = "authors"
    model = AuthorRecord

    async def by_orcid(self, orcid: str) -> AuthorRecord:
        """Fetch the author record of an ORCID iD through ``GET /orcid/{orcid}``.

        An ORCID iD without an author record raises :class:`NotFoundError`.
        """
        response = await self._client.request(
            "GET", f"orcid/{orcid.strip()}", headers={"Accept": "application/json"}
        )
        body = self._client._parse_body(response)
        unwrapped = self._unwrapper.item(body)
        return validate_model(
            AuthorRecord,
            unwrapped,
            request=attached_request(response),
            response=response,
        )


__all__ = ["AuthorsResource"]
