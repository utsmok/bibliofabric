"""Async Identifiers.org client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from http import HTTPStatus
from pathlib import Path
from urllib.parse import quote

import httpx

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError

from ..config import IdentifiersDotOrgSettings
from ..dialect import REGISTRY_API_BASE_URL, RESOLVER_API_BASE_URL, RESOLVER_DATASET_URL
from ..models import (
    NamespaceUsage,
    Resolution,
    ResolvedResource,
    ReverseMatch,
    ReverseMatches,
)
from ..unwrapper import IdorgUnwrapper
from .institutions import InstitutionsResource
from .locations import LocationsResource
from .namespaces import NamespacesResource
from .resources import ResourcesResource

logger = logging.getLogger(__name__)


def _envelope_message(error: APIError) -> str | None:
    """Return the ``errorMessage`` of an identifiers.org error envelope."""
    body = error.body
    if isinstance(body, dict):
        message = body.get("errorMessage")
        if isinstance(message, str) and message:
            return message
    return None


class IdentifiersDotOrgClient(BaseApiClient):
    """Client for the Identifiers.org resolution and registry APIs.

    The resolver needs no credentials. ``resolve()``, ``reverse()``, and
    ``similar()`` read the resolution API at ``resolver.api.identifiers.org``
    (the client's base URL); the ``namespaces``, ``resources``,
    ``institutions``, and ``locations`` resources read the registry API at
    ``registry.api.identifiers.org``. ``namespace_usage()`` reads the
    registry statistics route, and ``download_resolver_dataset()`` fetches
    the full registry snapshot. The client paces itself at one request per
    second by default.
    """

    def __init__(
        self,
        settings: IdentifiersDotOrgSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: Resolution API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
        """
        resolved = resolve_settings(settings, IdentifiersDotOrgSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or RESOLVER_API_BASE_URL,
            settings=resolved,
            unwrapper=IdorgUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def namespaces(self) -> NamespacesResource:
        """The registry namespace resource client."""
        return NamespacesResource(self)

    @cached_property
    def resources(self) -> ResourcesResource:
        """The registry resource (provider) resource client."""
        return ResourcesResource(self)

    @cached_property
    def institutions(self) -> InstitutionsResource:
        """The registry institution resource client."""
        return InstitutionsResource(self)

    @cached_property
    def locations(self) -> LocationsResource:
        """The registry location (country) resource client."""
        return LocationsResource(self)

    async def resolve(self, curie: str) -> list[ResolvedResource]:
        """Resolve a compact identifier and return its resources.

        The answer lists one entry per provider of the namespace, sorted by
        the upstream recommendation index (highest first). Accepts
        namespace curies (``taxonomy:9606``) and provider-code curies
        (``pdbe/pdb:2gc4``). An unresolvable curie (unknown prefix, local
        identifier that misses the namespace pattern, or no colon) answers
        HTTP 400 upstream and raises ``NotFoundError`` carrying the
        upstream explanation.
        """
        curie = curie.strip()
        if not curie:
            raise ConfigurationError("resolve requires a non-empty compact identifier.")
        try:
            response = await self.request(
                "GET", f"{self.base_url}/{quote(curie, safe='/:')}"
            )
        except APIError as error:
            status = error.response.status_code if error.response is not None else None
            message = (
                _envelope_message(error) if status == HTTPStatus.BAD_REQUEST else None
            )
            if message is not None:
                raise NotFoundError(
                    f"The resolver rejected {curie!r}: {message}",
                    body=error.body,
                    request=error.request,
                    response=error.response,
                ) from None
            raise
        body = self._parse_body(response)
        resolution = validate_model(
            Resolution, body, request=attached_request(response), response=response
        )
        return resolution.payload.resolved_resources if resolution.payload else []

    async def reverse(
        self, url: str, *, accession: str | None = None
    ) -> ReverseMatch | None:
        """Convert a provider URL into its identifiers.org URI, exactly.

        Returns the match with prefix, curie, and pattern check, or
        ``None`` when no namespace claims the URL (upstream answers 204).
        ``accession`` supplies the local identifier; without it the
        resolver guesses it from the URL components.
        """
        matches = await self._reverse("reverse/byPrefix", url, accession, single=True)
        return matches[0] if matches else None

    async def similar(
        self, url: str, *, accession: str | None = None
    ) -> list[ReverseMatch]:
        """List identifiers.org URIs similar to a provider URL.

        Ranked by upstream similarity score. Returns an empty list when
        nothing matches.
        """
        return await self._reverse("reverse/bySimilarity", url, accession, single=False)

    async def _reverse(
        self, route: str, url: str, accession: str | None, *, single: bool
    ) -> list[ReverseMatch]:
        """POST one reverse-resolution route and validate its payload.

        ``byPrefix`` answers one match object, ``bySimilarity`` a list;
        ``single`` selects the payload model.
        """
        url = url.strip()
        if not url:
            raise ConfigurationError("reverse resolution requires a non-empty URL.")
        payload: dict[str, str] = {"url": url}
        if accession is not None:
            payload["accession"] = accession
        response = await self.request(
            "POST", route, json={"apiVersion": "1.0", "payload": payload}, retry=True
        )
        if response.status_code == httpx.codes.NO_CONTENT:
            return []
        body = self._parse_body(response)
        request = attached_request(response)
        if not isinstance(body, dict):
            raise APIError(
                f"Expected a JSON object from {route}, got {type(body).__name__}.",
                body=body,
                request=request,
                response=response,
            )
        if single:
            match = validate_model(
                ReverseMatch, body.get("payload"), request=request, response=response
            )
            return [match]
        matches = validate_model(
            ReverseMatches, body.get("payload"), request=request, response=response
        )
        return list(matches.root)

    async def namespace_usage(self, prefix: str) -> NamespaceUsage:
        """Return the usage counts the registry reports for one prefix.

        The upstream statistics feature is in trial and may disappear;
        a prefix without data raises ``NotFoundError``.
        """
        prefix = prefix.strip()
        if not prefix:
            raise ConfigurationError("namespace_usage requires a non-empty prefix.")
        response = await self.request(
            "GET",
            f"{REGISTRY_API_BASE_URL}/statistics/namespace/{quote(prefix, safe='')}",
        )
        body = self._parse_body(response)
        request = attached_request(response)
        if not isinstance(body, dict):
            raise APIError(
                f"Expected a JSON object from namespace statistics, got "
                f"{type(body).__name__}.",
                body=body,
                request=request,
                response=response,
            )
        return validate_model(
            NamespaceUsage,
            body.get("payload"),
            request=request,
            response=response,
        )

    async def download_resolver_dataset(self, dest: Path | str) -> Path:
        """Stream the full registry snapshot to ``dest``.

        The snapshot holds every namespace with its nested resources (869
        namespaces, about 2 MB). Read it with
        :func:`bibliofabric.identifiersdotorg.iter_resolver_dataset`. The
        download goes to a temporary file next to ``dest`` that replaces
        ``dest`` only after the last chunk arrived, so an interrupted
        download leaves no partial file. Parent directories are created,
        an existing file is overwritten, and the path is returned.
        """
        return await self.download(
            RESOLVER_DATASET_URL, dest, headers={"Accept": "application/json"}
        )


__all__ = ["IdentifiersDotOrgClient"]
