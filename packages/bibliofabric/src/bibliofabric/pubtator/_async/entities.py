"""Resource for the ``/entity/autocomplete/`` route: entity lookup."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from bibliofabric import attached_request, validate_model
from bibliofabric.unwrap import require_list

from ..models import EntityMatch

if TYPE_CHECKING:
    from .client import PubtatorClient

#: The path needs its trailing slash: without it the API answers a redirect
#: that the client does not follow by default.
AUTOCOMPLETE_PATH = "entity/autocomplete/"


class EntitiesResource:
    """Entity lookup through ``/entity/autocomplete/``.

    The route resolves a mention string to the normalized entity keys
    (``@GENE_BRAF``, ``@CHEMICAL_remdesivir``) that the search and relation
    routes take as arguments.
    """

    def __init__(self, client: PubtatorClient) -> None:
        """Build the resource over an owning :class:`PubtatorClient`."""
        self._client = client

    async def autocomplete(
        self,
        query: str,
        *,
        concept: str | None = None,
        limit: int | None = None,
    ) -> list[EntityMatch]:
        """Return the entities matching ``query``, best first.

        ``concept`` narrows the answers to one biotype (``gene``,
        ``chemical``, ``disease``, ``species``, ``variant``, ``cellline``)
        and ``limit`` caps the list; upstream answers ten matches when both
        are absent. Every answer carries the entity ``id`` (``@GENE_BRAF``)
        that :meth:`DocumentsResource.search` and
        :meth:`RelationsResource.related` take as their entity arguments.
        """
        params: dict[str, Any] = {"query": query}
        if concept is not None:
            params["concept"] = concept
        if limit is not None:
            params["limit"] = limit
        response = await self._client.request("GET", AUTOCOMPLETE_PATH, params=params)
        body = self._client._parse_body(response)
        return [
            validate_model(
                EntityMatch,
                record,
                request=attached_request(response),
                response=response,
            )
            for record in require_list(body, "PubTator 3 autocomplete")
        ]


__all__ = ["EntitiesResource"]
