"""Async DBLP client; the single source of truth for the sync twin."""

import logging
from collections.abc import Mapping
from functools import cached_property
from pathlib import Path
from typing import Any, override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import DblpSettings
from ..dialect import DBLP_API_BASE_URL
from ..unwrapper import DblpUnwrapper
from .resources import (
    AuthorsResource,
    PublicationsResource,
    RecordsResource,
    VenuesResource,
)

logger = logging.getLogger(__name__)


class DblpClient(BaseApiClient):
    """Client for the DBLP API (``https://api.dblp.org/v1/``).

    Every route is public, so there are no credentials. The client asks for
    JSON on every request, attaches ``app=<name>_<version>`` (defaulting to
    ``bibliofabric_<version>``, overridable via ``DBLP_APP`` or ``app=``),
    and paces requests at one request per second on one connection.
    """

    def __init__(
        self,
        settings: DblpSettings | None = None,
        *,
        app: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            app: Application identifier sent as ``app=`` query parameter;
                overrides ``DBLP_APP`` / ``settings.app``. Pass ``""`` to
                omit the parameter.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
        """
        resolved = resolve_settings(settings, DblpSettings, mailto=mailto)
        raw_app = resolved.app if app is None else app
        self._app = (raw_app or "").strip() or None
        super().__init__(
            base_url=base_url or DBLP_API_BASE_URL,
            settings=resolved,
            unwrapper=DblpUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @override
    async def request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any | None = None,
        data: Mapping[str, Any] | None = None,
        content: str | bytes | Path | httpx.AsyncByteStream | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | httpx.Timeout | None = None,
        retry: bool | None = None,
        follow_redirects: bool | None = None,
    ) -> httpx.Response:
        """Send a request with ``app=`` attached when configured."""
        effective_params: Mapping[str, Any] | None = params
        if self._app:
            if params is None:
                effective_params = {"app": self._app}
            elif isinstance(params, Mapping):
                if "app" not in params:
                    effective_params = {"app": self._app, **params}
            else:
                qp = httpx.QueryParams(params)
                if "app" not in qp:
                    effective_params = qp.set("app", self._app)
        return await super().request(
            method,
            path,
            params=effective_params,
            json=json,
            data=data,
            content=content,
            headers=headers,
            timeout=timeout,
            retry=retry,
            follow_redirects=follow_redirects,
        )

    @cached_property
    def publications(self) -> PublicationsResource:
        """The publication search and record route."""
        return PublicationsResource(self)

    @cached_property
    def authors(self) -> AuthorsResource:
        """The person (author and editor) search route."""
        return AuthorsResource(self)

    @cached_property
    def venues(self) -> VenuesResource:
        """The venue (journal and conference) search route."""
        return VenuesResource(self)

    @cached_property
    def records(self) -> RecordsResource:
        """The per-record XML pages by DBLP key."""
        return RecordsResource(self)


__all__ = ["DblpClient"]
