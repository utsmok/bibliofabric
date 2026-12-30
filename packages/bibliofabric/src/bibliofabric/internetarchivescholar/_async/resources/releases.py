"""Client for the release routes: lookup, get, full text, and the lists off a release."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import httpx

from bibliofabric import OnError, Page
from bibliofabric.exceptions import (
    APIError,
    ConfigurationError,
    ValidationError,
)
from bibliofabric.ids import normalize_doi, normalize_pmid

from ...dialect import API_PATH, REDIRECT_STATUSES, RELEASE_ID_TYPES
from ...exceptions import ReleaseNotFoundError
from ...models import Container, File, FulltextCapture, Release, ReleaseContrib, Work
from ...wayback import parse_capture, raw_capture_url
from .base import InternetArchiveScholarResource, _ListResource


class _ReleaseFiles(_ListResource[File]):
    """The files of one release; the path is bound per call."""

    path = f"{API_PATH}/release"
    model = File


class _ReleaseContribs(_ListResource[ReleaseContrib]):
    """The contributors of one release; the path is bound per call."""

    path = f"{API_PATH}/release"
    model = ReleaseContrib


class ReleasesResource(InternetArchiveScholarResource[Release]):
    """Client for the ``/release`` routes of the catalog.

    ``lookup`` finds a release by any identifier type of
    :data:`~bibliofabric.internetarchivescholar.dialect.RELEASE_ID_TYPES`
    and answers the release itself. ``lookup_fulltext`` asks for an
    archived copy of the release's file. A release has no list route; the
    generic list operations raise.
    """

    path = f"{API_PATH}/release"
    model = Release
    lookup_id_types = RELEASE_ID_TYPES

    async def by_doi(self, doi: str, *, show_hidden: bool = False) -> Release:
        """Fetch the release behind a DOI.

        The DOI is lower-cased before the request: the lookup is
        case-sensitive and the catalog stores DOIs in lower case, so
        ``10.1371/JOURNAL.PONE.0000308`` spells an unknown release while
        ``10.1371/journal.pone.0000308`` answers (measured 2026-11-21 and
        2026-12-29). A ``doi:`` spelling or a doi.org URL parses too.
        """
        return await self.lookup("doi", normalize_doi(doi), show_hidden=show_hidden)

    async def by_pmid(self, pmid: str, *, show_hidden: bool = False) -> Release:
        """Fetch the release behind a PubMed id (a PubMed URL parses too)."""
        return await self.lookup("pmid", normalize_pmid(pmid), show_hidden=show_hidden)

    async def lookup_fulltext(self, id_type: str, id_value: str) -> FulltextCapture:
        """Ask for an archived copy of the file of the release behind an identifier.

        The route answers HTTP 302 whose ``Location`` is a Wayback Machine
        capture URL; the client does not follow it. The two misses raise:
        :class:`~bibliofabric.internetarchivescholar.ReleaseNotFoundError`
        when the Archive holds no release under the identifier, and
        :class:`~bibliofabric.internetarchivescholar.NoFulltextError` when
        it holds the release and no archived copy. Both carry the text the
        Archive sent. The DOI is case-sensitive here as in :meth:`by_doi`.

        Raises:
            ConfigurationError: ``id_type`` is not a release lookup type.
            RateLimitError: The Archive-It proxy answered HTTP 200 with an HTML
                rate-limit page.
            APIError: The route answered something other than a redirect (or an
                Archive-It HTML outage page).
        """
        response = await self._client.request(
            "GET",
            f"{self.path}/lookup/fulltext",
            params=self._lookup_params(id_type, id_value),
            follow_redirects=False,
        )
        if response.status_code in REDIRECT_STATUSES:
            location = response.headers.get("location", "").strip()
            if location:
                # A relative Location resolves against the lookup URL.
                target = str(httpx.URL(str(response.request.url)).join(location))
                return FulltextCapture.from_location(target)
        try:
            body: Any = response.json()
        except ValueError:
            body = None  # an empty or non-JSON answer has no body to carry
        raise APIError(
            "Internet Archive Scholar answered the full-text lookup with "
            f"status {response.status_code} instead of a redirect",
            body=body,
            response=response,
        )

    async def fulltext(
        self, *, doi: str | None = None, pmid: str | None = None
    ) -> FulltextCapture:
        """Fetch the archived copy, asking by DOI and by PMID when the DOI is unknown.

        A release answers under every identifier it carries, so a second
        request is worth sending only when the DOI names no release at
        all: then the PMID may still find one. ``NoFulltextError`` on the
        DOI propagates at once.

        Raises:
            ConfigurationError: Neither ``doi`` nor ``pmid`` is given.
            ReleaseNotFoundError: Neither identifier names a release.
        """
        if doi is None and pmid is None:
            raise ConfigurationError("fulltext() needs a doi or a pmid.")
        if doi is not None:
            try:
                return await self.lookup_fulltext("doi", normalize_doi(doi))
            except ReleaseNotFoundError:
                if pmid is None:
                    raise
        assert pmid is not None  # narrowed by the two branches above
        return await self.lookup_fulltext("pmid", normalize_pmid(pmid))

    async def container(self, id: str, *, show_hidden: bool = False) -> Container:
        """Fetch the container (the journal) a release appears in."""
        return await self._related(
            Container, f"{self._item_path(id)}/container", show_hidden=show_hidden
        )

    async def work(self, id: str, *, show_hidden: bool = False) -> Work:
        """Fetch the work that groups the versions of a release."""
        return await self._related(
            Work, f"{self._item_path(id)}/work", show_hidden=show_hidden
        )

    async def files(
        self,
        id: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        show_hidden: bool = False,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[File]:
        """Return one page of the files a release shares.

        Each file embeds its full release records, so a page of files is
        large. :attr:`Page.total` is the file count of the release.
        """
        return await self._page(
            _ReleaseFiles(self._client, path=f"{self._item_path(id)}/files"),
            page=page,
            page_size=page_size,
            show_hidden=show_hidden,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def contribs(
        self,
        id: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        show_hidden: bool = False,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[ReleaseContrib]:
        """Return one page of the contributors of a release, in order of position."""
        return await self._page(
            _ReleaseContribs(self._client, path=f"{self._item_path(id)}/contribs"),
            page=page,
            page_size=page_size,
            show_hidden=show_hidden,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def download_capture(self, capture_url: str, dest: Path | str) -> Path:
        """Download an archived copy from the Wayback Machine to ``dest``.

        The request goes to the raw (``id_``) form of ``capture_url`` with
        nothing but a ``User-Agent``: the plain form answers an HTML viewer
        page to requests that name a representation, and the raw form
        answers the archived bytes. The request is paced in the ``wayback``
        class, one request every 8 seconds by default. An interrupted
        download leaves no partial file behind. The archived bytes are
        whatever the Archive crawled, which is usually a PDF but is not
        checked here.

        Raises:
            ConfigurationError: ``capture_url`` is not a Wayback capture URL.
        """
        if parse_capture(capture_url) is None:
            raise ConfigurationError(
                "download_capture() needs a Wayback capture URL "
                "(https://web.archive.org/web/<timestamp>/<url>), got "
                f"{capture_url!r}."
            )
        return await self._client.download(
            raw_capture_url(capture_url), dest, headers={"Accept": "*/*"}
        )


__all__ = ["ReleasesResource"]
