"""Client for the site links of an item via ``wbgetentities``."""

from collections.abc import Sequence
from typing import cast

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError

from ..dialect import ACTION_PATH
from ..ids import normalize_wikidata_id
from ..models import Sitelink, SitelinkMap
from ..unwrapper import WikidataUnwrapper


class SitelinksResource:
    """Client for the site links of an item.

    Site links travel inside ``wbgetentities`` payloads; this client reads
    only the ``sitelinks`` part so a caller can fetch them without the rest
    of the entity.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource client on a ``WikidataClient``."""
        self._client = client

    async def get(
        self,
        id: str,
        *,
        sites: Sequence[str] | str | None = None,
        with_urls: bool = False,
    ) -> SitelinkMap:
        """Return the site links of ``id``, keyed by site id.

        Args:
            id: Item id (``Q42``) or a URL form.
            sites: Optional site filter (``"enwiki"`` or a sequence such as
                ``["enwiki", "dewiki"]``), mapped to ``sitefilter``.
            with_urls: Include the resolved article URL per link by asking
                for the ``sitelinks/urls`` property.

        Returns:
            A dict of site id to :class:`~bibliofabric.wikidata.Sitelink`. An item
            without site links answers ``{}``.
        """
        request_params: dict[str, str] = {
            "action": "wbgetentities",
            "format": "json",
            "ids": normalize_wikidata_id(id),
            "props": "sitelinks/urls" if with_urls else "sitelinks",
        }
        if sites is not None:
            joined = sites if isinstance(sites, str) else "|".join(sites)
            request_params["sitefilter"] = joined
        response = await self._client.request("GET", ACTION_PATH, params=request_params)
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The wbgetentities route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        unwrapper = cast(WikidataUnwrapper, self._client._unwrapper)
        unwrapper.results(
            body, request=attached_request(response), response=response
        )  # raises on soft errors
        record = unwrapper.item(
            body, request=attached_request(response), response=response
        )
        raw = record.get("sitelinks") if isinstance(record, dict) else None
        if not isinstance(raw, dict):
            return {}
        return {
            site: validate_model(
                Sitelink,
                link,
                request=attached_request(response),
                response=response,
            )
            for site, link in raw.items()
            if isinstance(link, dict)
        }


__all__ = ["SitelinksResource"]
