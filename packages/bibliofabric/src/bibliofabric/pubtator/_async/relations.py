"""Resource for the ``/relations`` route: relations between two entities."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from bibliofabric import attached_request, validate_model
from bibliofabric.unwrap import require_list

from ..models import EntityRelation

if TYPE_CHECKING:
    from .client import PubtatorClient


class RelationsResource:
    """Typed relations between entities through ``/relations``.

    The path takes no trailing slash: ``/relations/`` answers HTTP 404.
    ``entity`` must be an autocomplete key (``@GENE_CFTR``), not a display
    name; ``target`` narrows the answer to relations with one second entity,
    and ``relation_type`` to one relation kind (``associate``, ``treat``,
    ``inhibit``, ``stimulate``, ``cause``, ``prevent``, ``interact``,
    ``positive_correlate``, ``negative_correlate``, ``cotreat``,
    ``drug_interact``, ``convert``, ``compare``). The answer has no paging.
    """

    def __init__(self, client: PubtatorClient) -> None:
        """Build the resource over an owning :class:`PubtatorClient`."""
        self._client = client

    async def related(
        self,
        entity: str,
        *,
        target: str | None = None,
        relation_type: str | None = None,
    ) -> list[EntityRelation]:
        """Return the relations of ``entity``, most publications first.

        Without ``target`` the answer lists every entity related to
        ``entity``, across all relation kinds and partner biotypes.
        ``publications`` counts the supporting publications per relation.
        """
        params: dict[str, Any] = {"e1": entity}
        if target is not None:
            params["e2"] = target
        if relation_type is not None:
            params["type"] = relation_type
        response = await self._client.request("GET", "relations", params=params)
        body = self._client._parse_body(response)
        return [
            validate_model(
                EntityRelation,
                record,
                request=attached_request(response),
                response=response,
            )
            for record in require_list(body, "PubTator 3 relations")
        ]


__all__ = ["RelationsResource"]
