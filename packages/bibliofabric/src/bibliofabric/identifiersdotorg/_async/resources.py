"""Client for the registry resource routes."""

from ..dialect import REGISTRY_API_BASE_URL
from ..models import RegistryResource
from .base import IdorgResource


class ResourcesResource(IdorgResource[RegistryResource]):
    """Client for the ``/restApi/resources`` routes.

    A registry resource is a provider site for one namespace. ``get(id)``
    reads one resource by its numeric registry id; the ``by_`` methods
    read the search routes and return every match as a list.
    """

    path = f"{REGISTRY_API_BASE_URL}/restApi/resources"
    model = RegistryResource

    async def by_provider_code(self, provider_code: str) -> list[RegistryResource]:
        """Return every resource served under ``provider_code``."""
        return await self._fetch_all(
            "search/findByProviderCode", {"providerCode": provider_code}
        )

    async def by_namespace(self, namespace_id: int | str) -> list[RegistryResource]:
        """Return every resource of the namespace with this registry id."""
        return await self._fetch_all(
            "search/findAllByNamespaceId", {"id": namespace_id}
        )

    async def by_namespace_and_provider_code(
        self, namespace_id: int | str, provider_code: str
    ) -> list[RegistryResource]:
        """Return the resources of one namespace under one provider code."""
        return await self._fetch_all(
            "search/findByNamespaceIdAndProviderCode",
            {"namespaceId": namespace_id, "providerCode": provider_code},
        )


__all__ = ["ResourcesResource"]
