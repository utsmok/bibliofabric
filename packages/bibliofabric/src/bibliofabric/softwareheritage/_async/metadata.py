"""Client for the metadata routes of the archive API."""

from collections.abc import AsyncIterator, Callable
from typing import Any
from urllib.parse import quote

from bibliofabric import OnError, Page, unsupported_operation
from bibliofabric._async.resources import _walk_pages
from bibliofabric.exceptions import ConfigurationError, ValidationError

from ..dialect import CITATION_FORMATS, METADATA_SEARCH_MAX_LIMIT
from ..models import Authority, Citation, OriginMetadata, RawMetadata
from .origins import _origin_url
from .resources import SoftwareHeritageResource


def _identity(record: Any) -> Any:
    return record


def _target(target: str) -> str:
    """Quote a SWHID for a raw-extrinsic-metadata route path."""
    return quote(target.strip(), safe=":;")


class MetadataResource(SoftwareHeritageResource[RawMetadata]):
    """Client for the intrinsic, extrinsic, and raw metadata routes."""

    path = "raw-extrinsic-metadata"
    model = RawMetadata
    batch_size = 0

    async def origin_intrinsic(self, origin_url: str) -> list[OriginMetadata]:
        """Return the intrinsic CodeMeta metadata records of an origin."""
        return await self._get_list(
            "intrinsic-metadata/origin/",
            OriginMetadata,
            params={"origin_url": origin_url},
        )

    async def origin_extrinsic(self, origin_url: str) -> list[OriginMetadata]:
        """Return the extrinsic CodeMeta metadata records of an origin."""
        return await self._get_list(
            "extrinsic-metadata/origin/",
            OriginMetadata,
            params={"origin_url": origin_url},
        )

    async def authorities(self, target: str) -> list[Authority]:
        """Return the metadata authorities that provided metadata on a core SWHID."""
        return await self._get_list(
            f"raw-extrinsic-metadata/swhid/{_target(target)}/authorities/", Authority
        )

    async def origin_authorities(self, origin_url: str) -> list[Authority]:
        """Return the metadata authorities that provided metadata on an origin."""
        return await self._get_list(
            f"raw-extrinsic-metadata/origin/authorities/{_origin_url(origin_url)}/",
            Authority,
        )

    async def raw(
        self,
        target: str,
        *,
        authority: str,
        after: str | None = None,
        limit: int | None = None,
        page_token: str | None = None,
    ) -> Page[RawMetadata]:
        """Return one page of the raw extrinsic metadata of a core SWHID.

        ``authority`` is required by the route and formatted as
        ``<type> <IRI>`` (for example ``forge https://pypi.org/``); read the
        available authorities with :meth:`authorities` first. ``after``
        bounds the discovery date from below, ``limit`` bounds the page
        (upstream default 100), and ``page_token`` resumes an earlier page
        through its ``next_cursor``.
        """
        self._check_limit(limit, cap=METADATA_SEARCH_MAX_LIMIT, name="limit")
        if not authority:
            raise ConfigurationError(
                "authority is required; call authorities() first and pass "
                '"<type> <IRI>".'
            )
        query_params: dict[str, Any] = {"authority": authority}
        if after is not None:
            query_params["after"] = after
        if limit is not None:
            query_params["limit"] = limit
        if page_token is not None:
            query_params["page_token"] = page_token
        response = await self._client.request(
            "GET",
            f"raw-extrinsic-metadata/swhid/{_target(target)}/",
            params=query_params,
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            if not isinstance(body, list):
                raise ConfigurationError(
                    f"Raw metadata expected a list answer, got {type(body).__name__}."
                )
            validate = self._record_validator(RawMetadata, response, "raise", None)
            results = [
                entity for record in body if (entity := validate(record)) is not None
            ]
            next_cursor = self._next_cursor(response, body)
        return Page(results=results, next_cursor=next_cursor)

    def iterate_raw(
        self,
        target: str,
        *,
        authority: str,
        after: str | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[RawMetadata]:
        """Yield the raw extrinsic metadata objects of a core SWHID.

        The walk follows the ``Link`` header of the route. ``page_size`` is
        the upstream ``limit`` parameter; ``limit`` caps the yielded objects.
        """
        self._check_list_error(on_error)
        self._check_limit(page_size, cap=METADATA_SEARCH_MAX_LIMIT, name="page_size")

        async def fetch_page(cursor_state: str | None) -> tuple[list[Any], str | None]:
            if cursor_state is None:
                page = await self.raw(
                    target, authority=authority, after=after, limit=page_size
                )
                return list(page.results), page.next_cursor
            response = await self._client.request("GET", cursor_state)
            body = self._client._parse_body(response)
            with self._unwrap_context(response):
                if not isinstance(body, list):
                    raise ConfigurationError(
                        f"Raw metadata expected a list answer, got "
                        f"{type(body).__name__}."
                    )
                validate = self._record_validator(
                    RawMetadata, response, on_error, failures
                )
                records = [
                    entity
                    for record in body
                    if (entity := validate(record)) is not None
                ]
                next_cursor = self._next_cursor(response, body)
            return records, next_cursor

        return _walk_pages(fetch_page, _identity, limit=limit, on_page=on_page)

    async def citation(
        self,
        target_swhid: str,
        *,
        citation_format: str = "bibtex",
    ) -> Citation:
        """Return a formatted software citation for an object SWHID.

        ``citation_format`` is ``bibtex`` or ``csl``. The route answers
        ``404`` when the pointed object carries no citation metadata.
        """
        if citation_format not in CITATION_FORMATS:
            raise ConfigurationError(
                f"Unknown citation_format {citation_format!r}; use one of "
                f"{', '.join(sorted(CITATION_FORMATS))}."
            )
        return await self._get_one(
            "raw-intrinsic-metadata/citation/swhid/",
            Citation,
            params={"citation_format": citation_format, "target_swhid": target_swhid},
        )

    async def origin_citation(
        self,
        origin_url: str,
        *,
        citation_format: str = "bibtex",
    ) -> Citation:
        """Return a formatted software citation for a software origin."""
        if citation_format not in CITATION_FORMATS:
            raise ConfigurationError(
                f"Unknown citation_format {citation_format!r}; use one of "
                f"{', '.join(sorted(CITATION_FORMATS))}."
            )
        return await self._get_one(
            "raw-intrinsic-metadata/citation/origin/",
            Citation,
            params={
                "citation_format": citation_format,
                "origin_url": origin_url,
            },
        )

    get = unsupported_operation("get", use="raw() for the metadata of a SWHID")
    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate", use="iterate_raw()")
    collect = unsupported_operation("collect", use="iterate_raw()")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get")


__all__ = ["MetadataResource"]
