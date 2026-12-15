"""Async OpenAPC client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import Self

import httpx

from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.zenodo import ZenodoClient

from ..config import OpenapcSettings
from .files import FilesResource
from .releases import ReleasesResource

logger = logging.getLogger(__name__)


class OpenapcClient:
    """Client for the OpenAPC release archive published on Zenodo.

    The data lives on Zenodo, so the client owns a
    :class:`bibliofabric.zenodo.ZenodoClient` and rides its pacing, retries
    and error mapping: pass ``zenodo=`` to share an already-built Zenodo
    client (the caller keeps ownership), or let the client build one from
    its settings. ``mailto=`` overrides the contact address of the
    settings for the ``User-Agent``. The client itself sends no requests;
    reads go through the ``releases`` and ``files`` resources.
    """

    def __init__(
        self,
        settings: OpenapcSettings | None = None,
        *,
        zenodo: ZenodoClient | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the
                environment (``OPENAPC_`` prefix).
            zenodo: An existing Zenodo client to read through; ``None``
                builds one from these settings.
            base_url: Zenodo API base URL override (testing); ignored with
                an injected ``zenodo`` client.
            http_client: Optional pre-configured ``httpx.AsyncClient`` for
                the built Zenodo client (caller retains ownership and is
                responsible for closing it); ignored with an injected
                ``zenodo`` client.
            cache: Optional ``ResponseCache`` for the built Zenodo client (a
                passed cache stays caller-owned); ignored with an injected
                ``zenodo`` client.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
        """
        self._settings = resolve_settings(settings, OpenapcSettings, mailto=mailto)
        self._owns_zenodo = zenodo is None
        self._zenodo = (
            zenodo
            if zenodo is not None
            else ZenodoClient(
                self._settings,
                base_url=base_url,
                http_client=http_client,
                cache=cache,
                mailto=mailto,
            )
        )
        logger.debug("%s initialized.", type(self).__name__)

    @cached_property
    def releases(self) -> ReleasesResource:
        """The release list, the newest release, and version pins."""
        return ReleasesResource(self._zenodo, self._settings.concept_id)

    @cached_property
    def files(self) -> FilesResource:
        """The release archive downloads and CSV readers."""
        return FilesResource(self._zenodo)

    async def aclose(self) -> None:
        """Close the built Zenodo client; an injected one stays open."""
        if self._owns_zenodo:
            await self._zenodo.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: object,
    ) -> None:
        await self.aclose()


__all__ = ["OpenapcClient"]
