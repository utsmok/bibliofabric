"""The covers service: cover URL builders and downloads.

The service lives on its own host (``covers.openlibrary.org``) with its
own rate limits, so the client paces its requests in the ``covers`` rate
class. Without ``default=False`` a missing cover answers HTTP 200 with a
1x1 transparent GIF, so the builders send that flag unless asked
otherwise.
"""

from pathlib import Path

from bibliofabric import BaseApiClient
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.ids import normalize_isbn

from ..dialect import COVER_SIZES, COVERS_BASE_URL
from ..ids import normalize_olid
from ..models import Edition, Work


class CoversResource:
    """URL builders and downloads for the covers service.

    The builders return URLs and send nothing; only ``download`` performs
    a request.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    def by_isbn(self, isbn: str, *, size: str = "M", default: bool = False) -> str:
        """Return the cover URL of an ISBN (``/b/isbn/{isbn}-{size}.jpg``).

        ISBN-10 and ISBN-13 both work; the URL keeps the compact ISBN-13.
        Set ``default=True`` to let the service answer its placeholder
        image instead of 404 for a missing cover.
        """
        return self._url("b", "isbn", normalize_isbn(isbn), size=size, default=default)

    def by_cover_id(
        self, cover_id: int, *, size: str = "M", default: bool = False
    ) -> str:
        """Return the cover URL of a cover id from ``Work.covers`` or ``Edition.covers``."""
        return self._url("b", "id", str(cover_id), size=size, default=default)

    def by_edition_olid(
        self, edition_olid: str, *, size: str = "M", default: bool = False
    ) -> str:
        """Return the cover URL of an edition OLID (``/b/olid/{olid}-{size}.jpg``)."""
        return self._url(
            "b", "olid", normalize_olid(edition_olid), size=size, default=default
        )

    def by_author_id(
        self, author_id: str, *, size: str = "M", default: bool = False
    ) -> str:
        """Return the author photo URL of an author OLID (``/a/olid/{olid}-{size}.jpg``)."""
        return self._url(
            "a", "olid", normalize_olid(author_id), size=size, default=default
        )

    def cover_url(
        self, record: Work | Edition, *, size: str = "M", default: bool = False
    ) -> str:
        """Return the first usable cover URL of a work or edition record.

        Works carry ``cover_i`` or ``cover_edition_key`` in search results
        and ``covers`` on the record; editions carry ``covers`` and
        ``cover_url``. The method tries the cover id, then the ISBN, and
        raises :class:`ConfigurationError` when the record offers neither.
        """
        if isinstance(record, Work):
            if record.cover_i:
                return self.by_cover_id(record.cover_i, size=size, default=default)
            if record.covers:
                return self.by_cover_id(record.covers[0], size=size, default=default)
        if isinstance(record, Edition):
            if record.covers:
                return self.by_cover_id(record.covers[0], size=size, default=default)
            if record.isbn_13:
                return self.by_isbn(record.isbn_13[0], size=size, default=default)
            if record.isbn_10:
                return self.by_isbn(record.isbn_10[0], size=size, default=default)
        raise ConfigurationError(
            f"{type(record).__name__} carries no cover id or ISBN to build a cover URL from."
        )

    async def download(self, url: str, dest: Path | str) -> Path:
        """Download a cover image to ``dest`` and return the path.

        Writes to a temporary file next to ``dest`` that replaces it only
        after the last chunk arrived, so an interrupted download leaves no
        partial file. A missing cover raises :class:`NotFoundError` when
        the URL carries ``default=false``.
        """
        return await self._client.download(url, dest)

    def _url(self, kind: str, key: str, value: str, size: str, *, default: bool) -> str:
        if size not in COVER_SIZES:
            raise ConfigurationError(
                f"size must be one of {', '.join(COVER_SIZES)}, got {size!r}."
            )
        suffix = "?default=false" if not default else ""
        return f"{COVERS_BASE_URL}/{kind}/{key}/{value}-{size}.jpg{suffix}"


__all__ = ["CoversResource"]
