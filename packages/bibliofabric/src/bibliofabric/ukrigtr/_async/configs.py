"""Client for the configs and examples metadata routes."""

from ..models.configs import Endpoint, ExamplesResponse, ResourceConfig
from .resources import UKRIGTR_DIALECT, UkriGtrResource


class ConfigsResource(UkriGtrResource[ResourceConfig]):
    """Client for ``/configs/{resource}`` and the ``/examples`` directory.

    ``get("projects")`` fetches the query parameters and search fields of
    one resource; unknown names raise :class:`NotFoundError`.
    """

    path = "configs"
    model = ResourceConfig
    dialect = UKRIGTR_DIALECT

    async def examples(self) -> list[Endpoint]:
        """Return every endpoint the API documents, with example requests."""
        body = await self._client._fetch_model(ExamplesResponse, "examples")
        return body.endpoints.endpoint


__all__ = ["ConfigsResource"]
