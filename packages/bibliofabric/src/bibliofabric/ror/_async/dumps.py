"""ROR data dumps hosted on Zenodo: list, pick the newest, and download."""

from pathlib import Path
from typing import Any

import httpx

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ..dialect import (
    ROR_ZENODO_API_BASE_URL,
    ROR_ZENODO_COMMUNITY,
    ROR_ZENODO_CONCEPT_RECORD_ID,
    ZENODO_SEARCH_PAGE_SIZE,
)
from ..models import RorDump


class DumpsResource:
    """Access to the ROR data dumps in the ``ror-data`` Zenodo community."""

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def releases(self, *, limit: int = 5) -> list[RorDump]:
        """Return the most recently updated dump releases, at most ``limit``.

        Every ROR release is one Zenodo record. The search answers one record
        per release only with ``all_versions``; without it, Zenodo collapses
        a release series into its newest version. Anonymous callers get 25
        records per page, so the method follows the pages until ``limit``
        records arrived or the releases run out.

        Args:
            limit: Maximum number of dump records to return.

        Raises:
            ConfigurationError: ``limit`` is not positive.
            APIError: Zenodo answered with a body that has no ``hits`` list.
        """
        if limit <= 0:
            raise ConfigurationError(f"limit must be positive, got {limit}.")
        dumps: list[RorDump] = []
        page = 1
        while len(dumps) < limit:
            response = await self._client.request(
                "GET",
                f"{ROR_ZENODO_API_BASE_URL}/records",
                params={
                    "q": f"communities:{ROR_ZENODO_COMMUNITY}",
                    "all_versions": "true",
                    "sort": "mostrecent",
                    "size": min(ZENODO_SEARCH_PAGE_SIZE, limit),
                    "type": "dataset",
                    "page": page,
                },
            )
            records, total = _hits(self._client._parse_body(response), response)
            if not records:
                break
            dumps.extend(
                validate_model(
                    RorDump,
                    record,
                    request=attached_request(response),
                    response=response,
                )
                for record in records
            )
            page += 1
            if total is not None and len(dumps) >= total:
                break
        return dumps[:limit]

    async def latest(self) -> RorDump:
        """Return the newest dump release.

        Reads the Zenodo concept record of the dumps, which redirects to the
        latest version.
        """
        response = await self._client.request(
            "GET",
            f"{ROR_ZENODO_API_BASE_URL}/records/{ROR_ZENODO_CONCEPT_RECORD_ID}",
            follow_redirects=True,
        )
        return validate_model(
            RorDump,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def download(self, dump: RorDump, dest: Path | str) -> Path:
        """Stream the dump zip to ``dest`` and return the path.

        Creates parent directories, overwrites an existing file, and writes
        to a temporary file next to ``dest`` that replaces it only after the
        last chunk arrived, so an interrupted download leaves no partial
        file.
        """
        url = dump.zip_url
        if not url:
            raise ConfigurationError(
                f"ROR dump {dump.record_id} has no downloadable zip file."
            )
        return await self._client.download(url, dest, follow_redirects=True)


def _hits(body: object, response: httpx.Response) -> tuple[list[Any], int | None]:
    """Return the records and the total of a Zenodo search envelope.

    Raises:
        APIError: The body is not a ``{"hits": {"hits": [...]}}`` envelope.
    """
    hits = body.get("hits") if isinstance(body, dict) else None
    if not isinstance(hits, dict):
        raise APIError(
            "Zenodo search answer has no hits list", body=body, response=response
        )
    records = hits.get("hits")
    if not isinstance(records, list):
        raise APIError(
            "Zenodo search answer has no hits list", body=body, response=response
        )
    total = hits.get("total")
    if isinstance(total, int) and not isinstance(total, bool):
        return records, total
    return records, None


__all__ = ["DumpsResource"]
