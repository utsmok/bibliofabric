"""Async client for the signposting resolver; source of the sync twin."""

import logging
from dataclasses import dataclass
from urllib.parse import urljoin

import httpx

from bibliofabric import BaseApiClient, validate_model
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import APIError, attached_request

from ..config import SignpostingSettings
from ..dialect import (
    DOI_BASE_URL,
    JSON_LINKSET_MEDIA_TYPES,
    LINKSET_TEXT,
    MAX_REDIRECTS,
    doi_path,
    landing_url,
    normalize_doi,
)
from ..linkparse import link_urls, linkset_from_links, parse_links
from ..models import SignpostingLinkset, SignpostingResult

logger = logging.getLogger(__name__)

#: No ``Accept`` header is sent on chase hops: the httpx default ``*/*``
#: behaves like a browser's request, and Zenodo's retired ``/record/`` route
#: answers HTTP 406 to an ``Accept: text/html`` request.

#: The header that offers both link set serializations of RFC 9264.
_LINKSET_ACCEPT = "application/linkset+json, application/linkset"

#: Redirect statuses a hop may answer with.
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})

#: The HTTP status that tells the resolver a method is not allowed.
_METHOD_NOT_ALLOWED = 405

#: The redirect status that switches the method to ``GET`` (RFC 9110).
_SEE_OTHER = 303


@dataclass
class _Answer:
    """The facts the resolver keeps from the response that ended a chase."""

    url: str
    status: int
    link_header: str | None
    content_type: str


@dataclass
class _Hop:
    """The outcome of one request of a chase.

    ``location`` is set for a redirect hop and carries the resolved target
    URL. ``switch_to_get`` is set for a 303 that answered a ``HEAD``; RFC
    9110 requires the resent request to use ``GET``.
    """

    status: int
    link_header: str | None
    content_type: str
    location: str | None = None
    switch_to_get: bool = False


class SignpostingClient(BaseApiClient):
    """Client that reads the signposting of a landing page or DOI.

    The resolver has no base URL of its own: :meth:`resolve` sends the
    caller's landing page URL as given, and :meth:`resolve_doi` resolves a
    DOI through the DOI System proxy at ``https://doi.org`` first. Both
    methods send ``HEAD`` and follow redirect hops themselves, so the
    ``Link`` header of the answer that ends the chase is parsed with
    :func:`bibliofabric.paging.parse_link_header` and an attribute-aware
    reader; a server that answers HTTP 405 to ``HEAD`` is retried with
    ``GET``, of which only the headers are read. A ``linkset`` link is
    followed when the landing page advertises one, and the link set
    document (JSON or ``application/linkset``) is parsed into a typed
    :class:`~bibliofabric.signposting.models.SignpostingLinkset`.
    """

    def __init__(
        self,
        settings: SignpostingSettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: Override of the DOI proxy base URL (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, SignpostingSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or DOI_BASE_URL,
            settings=resolved,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    async def resolve(self, url: str) -> SignpostingResult:
        """Return the signposting of the landing page at ``url``.

        Sends ``HEAD`` to ``url`` (an absolute ``http`` or ``https`` URL;
        anything else raises
        :class:`bibliofabric.exceptions.ConfigurationError`), follows
        redirects hop by hop, and parses the ``Link`` header of the answer
        that ends the chase. A hop that answers HTTP 405 to ``HEAD`` is
        retried with ``GET``. A ``linkset`` link in the header is followed
        and its document parsed; a link set that cannot be fetched raises
        the fetch error.
        """
        target = landing_url(url)
        answer = await self._chase(target)
        return await self._result(answer)

    async def resolve_doi(self, doi: str) -> SignpostingResult:
        """Return the signposting of the landing page a DOI resolves to.

        Sends ``HEAD https://doi.org/{doi}`` and follows the resolver's
        redirects to the landing page; the rest behaves like
        :meth:`resolve`. An unknown DOI answers HTTP 404, which raises
        :class:`bibliofabric.exceptions.NotFoundError`; a string that is
        not a DOI name raises
        :class:`bibliofabric.exceptions.ConfigurationError`.
        """
        name = normalize_doi(doi)
        answer = await self._chase(f"{self.base_url}/{doi_path(name)}")
        return await self._result(answer)

    async def _chase(self, url: str) -> _Answer:
        """Follow redirects from ``url`` and keep the answer that ends the chase."""
        method = "HEAD"
        current = url
        for _hop in range(MAX_REDIRECTS):
            hop = await self._send(method, current)
            if hop.location is not None:
                current = hop.location
                if hop.switch_to_get:
                    method = "GET"
                continue
            if hop.status == _METHOD_NOT_ALLOWED and method == "HEAD":
                method = "GET"
                continue
            return _Answer(
                url=current,
                status=hop.status,
                link_header=hop.link_header,
                content_type=hop.content_type,
            )
        raise APIError(f"{url} did not settle within {MAX_REDIRECTS} redirect hops.")

    async def _send(self, method: str, url: str) -> _Hop:
        """Send one hop of a chase.

        Redirects are read here so each hop stays under control of the
        chase; the core clients follow redirects transparently and would
        hide the hop responses. ``stream()`` raises its typed error for
        statuses of 400 and above, and the error carries the response, so a
        405 that answers a ``HEAD`` comes back as a hop for a ``GET`` retry
        instead of an exception.
        """
        try:
            async with self.stream(method, url, follow_redirects=False) as response:
                status = response.status_code
                if status in _REDIRECT_STATUSES:
                    location = response.headers.get("location")
                    if not location:
                        raise APIError(
                            f"Redirect hop {url} carries no Location header.",
                            request=attached_request(response),
                            response=response,
                        )
                    return _Hop(
                        status=status,
                        link_header=None,
                        content_type="",
                        location=urljoin(url, location),
                        switch_to_get=status == _SEE_OTHER and method == "HEAD",
                    )
                return _Hop(
                    status=status,
                    link_header=response.headers.get("link"),
                    content_type=response.headers.get("content-type", ""),
                )
        except APIError as error:
            response = error.response
            if (
                response is not None
                and response.status_code == _METHOD_NOT_ALLOWED
                and method == "HEAD"
            ):
                return _Hop(
                    status=_METHOD_NOT_ALLOWED, link_header=None, content_type=""
                )
            raise

    async def _result(self, answer: _Answer) -> SignpostingResult:
        """Parse one answer into a result, following an advertised link set."""
        links = parse_links(answer.link_header, answer.url)
        result = SignpostingResult(
            url=answer.url,
            status=answer.status,
            links=links,
            link_urls=link_urls(answer.link_header),
        )
        linkset_target = result.linkset_url
        if linkset_target is not None:
            resolved_linkset = urljoin(result.url, linkset_target)
            result.linkset = await self._fetch_linkset(resolved_linkset)
        return result

    async def _fetch_linkset(self, url: str) -> SignpostingLinkset:
        """Fetch one link set document and parse it by its answered media type."""
        response = await self.request(
            "GET",
            url,
            headers={"Accept": _LINKSET_ACCEPT},
            follow_redirects=True,
        )
        media_type = (
            response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        )
        if media_type == LINKSET_TEXT:
            return linkset_from_links(parse_links(response.text, url), document_url=url)
        if media_type in JSON_LINKSET_MEDIA_TYPES or not media_type:
            body = self._parse_body(response)
            if not isinstance(body, dict) or "linkset" not in body:
                raise APIError(
                    "The link set server did not return a JSON object with a "
                    "'linkset' member.",
                    body=body,
                    request=attached_request(response),
                    response=response,
                )
            return validate_model(
                SignpostingLinkset,
                body,
                request=attached_request(response),
                response=response,
            )
        raise APIError(
            f"The link set server answered {media_type!r}; expected "
            f"{LINKSET_TEXT!r} or a JSON link set media type.",
            request=attached_request(response),
            response=response,
        )


__all__ = ["SignpostingClient"]
