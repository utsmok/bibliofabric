"""Async Internet Archive Scholar client; the single source of truth for the sync twin."""

import logging
from collections.abc import AsyncGenerator
from functools import cached_property
from typing import Any, Literal, override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.auth import NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import (
    APIError,
    BibliofabricError,
    NotFoundError,
    RateLimitError,
    attached_request,
)

from ..config import InternetArchiveScholarSettings
from ..dialect import (
    API_PATH,
    INTERNET_ARCHIVE_SCHOLAR_BASE_URL,
    WEB_ARCHIVE_HOST,
)
from ..exceptions import NoFulltextError, ReleaseNotFoundError
from ..unwrapper import InternetArchiveScholarUnwrapper
from .resources.containers import ContainersResource
from .resources.creators import CreatorsResource
from .resources.files import FilesResource
from .resources.releases import ReleasesResource
from .resources.works import WorksResource

logger = logging.getLogger(__name__)

#: Path of the health check.
HEALTH_PATH = f"{API_PATH}/health"

#: Opening words of the two 404 messages that tell a miss apart. Measured
#: 2026-11-21 and 2026-12-29: ``no release found with doi of <X>`` and
#: ``no fulltext for doi:<X>``.
_NO_RELEASE_FOUND = "no release found"
_NO_FULLTEXT = "no fulltext for"

#: Media types treated as HTML proxy responses.
_HTML_CONTENT_TYPES = frozenset({"text/html", "application/xhtml+xml"})

#: Prefix length scanned when classifying Archive-It HTTP 200 HTML error pages.
_PROXY_HTML_WINDOW = 4096

type _ProxyHtmlKind = Literal["rate_limit", "outage"]


def _media_type(response: httpx.Response) -> str:
    """Return the lower-cased media type from ``Content-Type`` without parameters."""
    return response.headers.get("content-type", "").split(";", 1)[0].strip().lower()


def _is_health_request(request: httpx.Request | None) -> bool:
    """Return whether ``request`` targets the fatcat health check endpoint."""
    return request is not None and request.url.path.rstrip("/").endswith(
        f"/{HEALTH_PATH}"
    )


def _classify_proxy_html(response: httpx.Response) -> _ProxyHtmlKind | None:
    """Classify an Archive-It HTTP 200 HTML rate-limit or outage proxy page.

    Wayback Machine captures (``web.archive.org``) and unread streaming
    responses are never inspected, because archived captures can legitimately
    be HTML and streaming bodies must not be read eagerly.
    """
    if response.status_code != httpx.codes.OK or not response.is_stream_consumed:
        return None
    request = attached_request(response)
    if request is not None and request.url.host == WEB_ARCHIVE_HOST:
        return None
    try:
        head = response.text[:_PROXY_HTML_WINDOW].lower().lstrip()
    except UnicodeDecodeError:
        return None
    if not head:
        return None
    if _media_type(response) not in _HTML_CONTENT_TYPES and not head.startswith("<"):
        return None
    if "rate limit reached" in head:
        return "rate_limit"
    if "archive-it" in head and ("error" in head or "unavailable" in head):
        return "outage"
    return None


class InternetArchiveScholarClient(BaseApiClient):
    """Client for the Internet Archive Scholar API (the fatcat catalog).

    The API needs no credentials and publishes no rate limit; the client
    keeps one request per second. The write routes of the catalog need an
    ``X-API-Key`` header and are not part of this client. The client sends
    ``Accept: application/json`` on every route except the Wayback Machine,
    where a capture download goes out with nothing but a ``User-Agent`` in
    its own ``wayback`` rate class. A 404 whose message names one of the
    two misses of the catalog raises
    :class:`~bibliofabric.internetarchivescholar.ReleaseNotFoundError` or
    :class:`~bibliofabric.internetarchivescholar.NoFulltextError`, both
    subclasses of ``NotFoundError``. ``mailto`` sets the contact address in
    the ``User-Agent``; an explicit argument wins over the settings value.
    """

    def __init__(
        self,
        settings: InternetArchiveScholarSettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(
            settings, InternetArchiveScholarSettings, mailto=mailto
        )
        super().__init__(
            base_url=base_url or INTERNET_ARCHIVE_SCHOLAR_BASE_URL,
            settings=resolved,
            unwrapper=InternetArchiveScholarUnwrapper(),
            auth=NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @override
    def _rate_class(self, request: httpx.Request) -> str:
        """Pace requests to the Wayback Machine in their own class.

        The Wayback Machine refuses connections instead of answering 429
        when asked too fast (measured 2026-11-21), so a capture download
        gets the ``wayback`` class of
        :attr:`InternetArchiveScholarSettings.rate_limits`.
        """
        return "wayback" if request.url.host == WEB_ARCHIVE_HOST else "default"

    @override
    async def _map_attempt(
        self,
        request: httpx.Request,
        response: httpx.Response,
        *,
        streaming: bool,
        refresh_auth: bool,
    ) -> AsyncGenerator[tuple[httpx.Response, bool]]:
        """Raise typed errors for Archive-It HTTP 200 HTML rate limits and outages.

        The check runs after the base mapping, so response listeners see the
        page too. The health check route is skipped so :meth:`health` can
        return ``False`` without retrying or raising.
        """
        async for item in super()._map_attempt(
            request, response, streaming=streaming, refresh_auth=refresh_auth
        ):
            if not _is_health_request(request):
                self._raise_proxy_page(response)
            yield item

    def _raise_proxy_page(self, response: httpx.Response) -> None:
        """Raise when ``response`` is an Archive-It rate-limit or outage page."""
        kind = _classify_proxy_html(response)
        if kind == "rate_limit":
            raise RateLimitError(
                "Internet Archive Scholar proxy rate limit reached (HTTP 200 HTML).",
                response=response,
                redacted_query_params=self._redacted_query_params,
            )
        if kind == "outage":
            raise APIError(
                "Internet Archive Scholar proxy reported an Archive-It outage "
                "(HTTP 200 HTML).",
                response=response,
                redacted_query_params=self._redacted_query_params,
            )

    @override
    def _is_retryable(self, response: httpx.Response) -> bool:
        """Retry transient HTTP statuses and Archive-It HTTP 200 HTML proxy errors."""
        return (
            super()._is_retryable(response)
            or _classify_proxy_html(response) is not None
        )

    @override
    def _map_error(self, error: BibliofabricError) -> BibliofabricError:
        """Name the two misses of a 404 by the message the Archive sent."""
        if not isinstance(error, NotFoundError):
            return error
        body: Any = error.body
        message = body.get("message") if isinstance(body, dict) else None
        if not isinstance(message, str):
            return error
        if message.startswith(_NO_FULLTEXT):
            kind = NoFulltextError
        elif message.startswith(_NO_RELEASE_FOUND):
            kind = ReleaseNotFoundError
        else:
            return error
        return kind(
            message,
            body=error.body,
            request=error.request,
            response=error.response,
        )

    @cached_property
    def releases(self) -> ReleasesResource:
        """The releases resource: lookup, get, full text, files, contributors."""
        return ReleasesResource(self)

    @cached_property
    def works(self) -> WorksResource:
        """The works resource: the groups of versions of one paper."""
        return WorksResource(self)

    @cached_property
    def containers(self) -> ContainersResource:
        """The containers resource: the journals and series."""
        return ContainersResource(self)

    @cached_property
    def creators(self) -> CreatorsResource:
        """The creators resource: the people behind the contributors."""
        return CreatorsResource(self)

    @cached_property
    def files(self) -> FilesResource:
        """The files resource: the documents that releases share."""
        return FilesResource(self)

    async def health(self) -> bool:
        """Return ``True`` when the API answers its health check with no body.

        Calls ``GET /api/fatcat/v2/health``, which answers HTTP 200 with an
        empty body labelled ``text/html``. A non-empty 200, such as an
        Archive-It outage page, returns ``False``. Any error status raises,
        as with every request.
        """
        response = await self.request("GET", HEALTH_PATH)
        return response.status_code == httpx.codes.OK and not response.content.strip()


__all__ = ["InternetArchiveScholarClient"]
