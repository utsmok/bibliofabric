"""Resource for ``elink.fcgi``: the record links of the E-utilities."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import httpx

from bibliofabric import attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError

from ..config import common_params
from ..models import IdUrlSet, LinkSet

if TYPE_CHECKING:
    from .client import PubmedClient


class LinksResource:
    """Record links through ``elink.fcgi`` (JSON).

    ``related()`` answers "which records of another database link to this
    uid" (the ``neighbor`` command) and ``provider_links()`` answers "which
    providers serve this article" (the ``prlinks`` command).
    """

    def __init__(self, client: PubmedClient) -> None:
        """Build the resource over an owning :class:`PubmedClient`."""
        self._client = client

    async def related(
        self,
        ids: Sequence[str],
        *,
        db_from: str = "pubmed",
        db_to: str = "pmc",
        link_name: str | None = None,
        params: dict[str, Any] | None = None,
    ) -> list[LinkSet]:
        """Return the linked uids of ``ids`` in ``db_to``.

        Each :class:`bibliofabric.pubmed.LinkSet` describes one input uid and
        carries one :class:`bibliofabric.pubmed.LinkSetDb` per upstream link
        name (``pubmed_pmc`` for the PMC deposit, ``pubmed_pmc_refs`` for the
        reference list, and the like); ``link_name`` restricts the answer to
        one of them. ``cmd=neighbor`` is the wire command this method sends.
        """
        if isinstance(ids, str):
            raise ConfigurationError(
                "ids must be a sequence of uids, not a bare string; pass [id] instead."
            )
        wire: dict[str, Any] = {
            "dbfrom": db_from,
            "db": db_to,
            "cmd": "neighbor",
            **({"linkname": link_name} if link_name else {}),
            **(params or {}),
        }
        response = await self._get(ids, wire)
        body = self._client._parse_body(response)
        link_sets = body.get("linksets") if isinstance(body, dict) else []
        return [
            validate_model(
                LinkSet,
                link_set,
                request=attached_request(response),
                response=response,
            )
            for link_set in link_sets
        ]

    async def provider_links(
        self,
        ids: Sequence[str],
        *,
        db_from: str = "pubmed",
        params: dict[str, Any] | None = None,
    ) -> list[IdUrlSet]:
        """Return the provider URLs for ``ids`` (``cmd=prlinks``).

        Each :class:`bibliofabric.pubmed.IdUrlSet` carries one
        :class:`bibliofabric.pubmed.LinkUrl` per provider; URL entries name
        the provider and whether access needs a subscription.
        """
        if isinstance(ids, str):
            raise ConfigurationError(
                "ids must be a sequence of uids, not a bare string; pass [id] instead."
            )
        response = await self._get(
            ids, {"dbfrom": db_from, "cmd": "prlinks", **(params or {})}
        )
        body = self._client._parse_body(response)
        url_sets = body.get("linksets") if isinstance(body, dict) else []
        sets: list[IdUrlSet] = [
            validate_model(
                IdUrlSet,
                {
                    "id": entry.get("id"),
                    "objurls": [
                        {
                            "value": objurl.get("url", {}).get("value"),
                            "iconurl": objurl.get("iconurl", {}).get("value"),
                            "categories": objurl.get("categories"),
                            "attributes": objurl.get("attributes"),
                            "provider": objurl.get("provider"),
                        }
                        for objurl in entry.get("objurls") or []
                    ],
                },
                request=attached_request(response),
                response=response,
            )
            for link_set in url_sets
            for entry in link_set.get("idurllist") or []
        ]
        return sets

    async def _get(self, ids: Sequence[str], extra: dict[str, Any]) -> httpx.Response:
        """Send one GET against ``elink.fcgi``.

        Raises :class:`ConfigurationError` before a request leaves the
        process when ``ids`` is empty or carries only blank strings.
        """
        uids = [str(uid).strip() for uid in ids]
        if not uids or not all(uids):
            raise ConfigurationError(
                "ids must contain at least one non-empty uid; elink.fcgi "
                "answers nothing useful for an empty id list."
            )
        settings = self._client._pubmed_settings
        wire = {
            "id": ",".join(uids),
            "retmode": "json",
            **common_params(settings),
            **{key: value for key, value in extra.items() if value is not None},
        }
        return await self._client.request("GET", "elink.fcgi", params=wire)


__all__ = ["LinksResource"]
