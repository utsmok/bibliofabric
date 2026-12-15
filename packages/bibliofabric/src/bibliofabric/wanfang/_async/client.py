"""Async Wanfang client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient, HeaderAuth
from bibliofabric.auth import AuthStrategy
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import WanfangSettings
from ..dialect import WANFANG_API_BASE_URL
from ..unwrapper import WanfangUnwrapper
from .works import WorksResource

logger = logging.getLogger(__name__)


class WanfangClient(BaseApiClient):
    """Client for the Wanfang Data open search API (万方数据开放平台).

    Wanfang is one of the two large Chinese scholarly databases. The
    open API (`https://ai.wfdata.com`) serves journals, theses, and
    conference papers, among other collections, and search answers carry
    PQ-expression matches with abstracts, keywords, DOIs, and citation
    counts.

    Every request needs an AppKey from a subscription on the open
    platform; the client sends it as the ``X-App-Key`` header and refuses
    to run without one, because the API answers 401 for keyless calls.
    Obtain a key at `https://ai.wfdata.com` (log in, subscribe, read
    "我的订阅") and pass ``api_key=`` or set ``WANFANG_API_KEY``.

    The search and detail routes of this client follow the published API
    reference. No key was available when the client was written, so the
    live answer shapes beyond the keyless 401 come from the reference and
    from PaperSeek's adapter against the same routes; see the upstream
    quirks page for what is verified and what is not.
    """

    def __init__(
        self,
        settings: WanfangSettings | None = None,
        *,
        api_key: str | None = None,
        auth_strategy: AuthStrategy | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_key: Wanfang AppKey; overrides the ``WANFANG_API_KEY``
                setting. An empty string raises, because keyless calls
                always fail with 401.
            auth_strategy: A custom auth strategy; overrides ``api_key``.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(
            settings, WanfangSettings, api_key=api_key, mailto=mailto
        )
        raw = (resolved.api_key.get_secret_value() if resolved.api_key else "").strip()
        if not raw and auth_strategy is None:
            raise ValueError(
                "Wanfang requires an AppKey: pass api_key= or set "
                "WANFANG_API_KEY. Keys come from a subscription on "
                "https://ai.wfdata.com."
            )
        super().__init__(
            base_url=base_url or WANFANG_API_BASE_URL,
            settings=resolved,
            unwrapper=WanfangUnwrapper(),
            auth=auth_strategy or HeaderAuth("X-App-Key", raw),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @cached_property
    def works(self) -> WorksResource:
        """The literature search and document resource."""
        return WorksResource(self)


__all__ = ["WanfangClient"]
