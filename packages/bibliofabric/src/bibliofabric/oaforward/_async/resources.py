"""Async resource client for the OA Forward Registry CSV."""

import builtins
from pathlib import Path

from bibliofabric import BaseApiClient, attached_request

from ..dialect import OAFORWARD_REGISTRY_URL
from ..models import OaForwardAgreement, OaForwardRegistry
from ..registry_csv import iter_registry_rows

_CSV_HEADERS = {"Accept": "text/csv, */*"}


class AgreementsResource:
    """Fetches and parses the OA Forward Registry of Open Publishing Agreements."""

    def __init__(self, client: BaseApiClient) -> None:
        """Bind the resource to an owning :class:`OaForwardClient`."""
        self._client = client

    async def fetch(self, *, url: str | None = None) -> OaForwardRegistry:
        """Fetch the registry CSV and return raw bytes plus validated rows."""
        target = url or OAFORWARD_REGISTRY_URL
        response = await self._client.request(
            "GET", target, headers=_CSV_HEADERS, follow_redirects=True
        )
        rows = list(
            iter_registry_rows(
                response.content,
                request=attached_request(response),
                response=response,
            )
        )
        return OaForwardRegistry(url=target, content=response.content, rows=rows)

    # Python 3.14 evaluates the annotation in class scope, where ``list``
    # is this method.
    async def list(
        self, *, url: str | None = None
    ) -> builtins.list[OaForwardAgreement]:
        """Fetch the registry CSV and return validated agreement rows."""
        return (await self.fetch(url=url)).rows

    async def download(self, dest: Path | str, *, url: str | None = None) -> Path:
        """Atomically stream the registry CSV to ``dest``."""
        return await self._client.download(
            url or OAFORWARD_REGISTRY_URL, dest, headers=_CSV_HEADERS
        )


__all__ = ["AgreementsResource"]
