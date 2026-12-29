"""Async PMC client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.auth import NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import PmcSettings
from ..unwrapper import IdConvUnwrapper
from .resources.articles import ArticlesResource
from .resources.opendata import OpenDataResource

logger = logging.getLogger(__name__)


class PmcClient(BaseApiClient):
    """Client for the PMC ID Converter and the Open Access Subset Open Data bucket.

    ``client.articles`` resolves identifiers through the ID Converter on
    ``pmc.ncbi.nlm.nih.gov``: ``get()`` for one id and ``batch_get()`` for
    many, 200 a request. ``client.opendata`` reads the bucket on
    ``pmc-oa-opendata.s3.amazonaws.com``: the versions of an article, the
    objects of a version, its manifest, and downloads. Neither host needs a
    credential. The client sends ``tool`` and ``email`` to the ID Converter,
    which asks every caller to identify itself; ``email`` falls back to
    ``mailto``, which also lands in the ``User-Agent``.
    """

    def __init__(
        self,
        settings: PmcSettings | None = None,
        *,
        base_url: str | None = None,
        opendata_base_url: str | None = None,
        tool: str | None = None,
        email: str | None = None,
        mailto: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: ID Converter base URL override (testing).
            opendata_base_url: Bucket base URL override (testing).
            tool: Value of the ``tool`` contact parameter; overrides ``PMC_TOOL``.
            email: Value of the ``email`` contact parameter; overrides
                ``PMC_EMAIL``.
            mailto: Contact address; overrides the settings value, lands in
                the ``User-Agent``, and serves as ``email`` when no email is set.
            http_client: Optional pre-configured ``httpx.AsyncClient``, used
                for both hosts (the caller retains ownership and closes it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(
            settings,
            PmcSettings,
            base_url=base_url,
            opendata_base_url=opendata_base_url,
            tool=tool,
            email=email,
            mailto=mailto,
        )
        super().__init__(
            base_url=resolved.base_url,
            settings=resolved,
            unwrapper=IdConvUnwrapper(),
            auth=NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        self._opendata_api = BaseApiClient(
            base_url=resolved.opendata_base_url,
            settings=resolved,
            auth=NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def opendata_base_url(self) -> str:
        """The base URL of the Open Data bucket this client reads."""
        return self._opendata_api.base_url

    @cached_property
    def articles(self) -> ArticlesResource:
        """The ID Converter: identifiers of the articles that are in PMC."""
        return ArticlesResource(self)

    @cached_property
    def opendata(self) -> OpenDataResource:
        """The Open Data bucket: versions, objects, manifests, downloads."""
        return OpenDataResource(self._opendata_api)

    async def aclose(self) -> None:
        """Close the HTTP clients of both hosts."""
        try:
            await super().aclose()
        finally:
            await self._opendata_api.aclose()


__all__ = ["PmcClient"]
