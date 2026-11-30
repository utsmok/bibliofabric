"""Client for the registry namespace routes."""

from bibliofabric import attached_request

from ..dialect import REGISTRY_API_BASE_URL
from ..models import Namespace
from .base import IdorgResource


class NamespacesResource(IdorgResource[Namespace]):
    """Client for the ``/restApi/namespaces`` routes.

    ``get(id)`` reads one namespace by its numeric registry id;
    :meth:`by_prefix` reads one namespace by its prefix, the key users
    normally have. The browse route behind ``search()`` lists every
    namespace, and ``iterate()`` and ``collect()`` walk it page by page.
    """

    path = f"{REGISTRY_API_BASE_URL}/restApi/namespaces"
    model = Namespace

    async def by_prefix(self, prefix: str) -> Namespace:
        """Return the namespace with exactly this prefix.

        Raises ``NotFoundError`` when the prefix is not registered.
        """
        response = await self._client.request(
            "GET", f"{self.path}/search/findByPrefix", params={"prefix": prefix}
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            return self._validate(
                self._unwrapper.item(body),
                request=attached_request(response),
                response=response,
            )

    async def by_prefix_start(
        self, prefix_start: str, *, sort: str | None = None
    ) -> list[Namespace]:
        """Return every namespace whose prefix starts with ``prefix_start``."""
        return await self._fetch_all(
            "search/findByPrefixStartsWith", {"prefixStart": prefix_start}, sort=sort
        )

    async def by_prefix_containing(
        self, content: str, *, sort: str | None = None
    ) -> list[Namespace]:
        """Return every namespace whose prefix contains ``content``."""
        return await self._fetch_all(
            "search/findByPrefixContaining", {"content": content}, sort=sort
        )


__all__ = ["NamespacesResource"]
