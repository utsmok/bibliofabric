"""Client for the registry institution routes."""

from bibliofabric import attached_request

from ..dialect import REGISTRY_API_BASE_URL
from ..models import Institution
from .base import IdorgResource


class InstitutionsResource(IdorgResource[Institution]):
    """Client for the ``/restApi/institutions`` routes.

    ``get(id)`` reads one institution by its numeric registry id;
    :meth:`by_name` reads one institution by its exact name, which the
    upstream route requires verbatim (``EBI`` answers 404, the full name
    ``European Bioinformatics Institute`` answers the record).
    """

    path = f"{REGISTRY_API_BASE_URL}/restApi/institutions"
    model = Institution

    async def by_name(self, name: str) -> Institution:
        """Return the institution whose name matches ``name`` exactly.

        Raises ``NotFoundError`` when no institution carries this name.
        """
        response = await self._client.request(
            "GET", f"{self.path}/search/findByName", params={"name": name}
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            return self._validate(
                self._unwrapper.item(body),
                request=attached_request(response),
                response=response,
            )

    async def by_name_fragment(self, name_content: str) -> list[Institution]:
        """Return every institution whose name contains ``name_content``."""
        return await self._fetch_all(
            "search/findByNameContaining", {"nameContent": name_content}
        )

    async def by_country_code(self, country_code: str) -> list[Institution]:
        """Return every institution located in ``country_code`` (ISO 3166)."""
        return await self._fetch_all(
            "search/findByLocationCountryCode", {"countryCode": country_code}
        )


__all__ = ["InstitutionsResource"]
