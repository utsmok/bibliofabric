"""Resource for the Retraction Watch CSV export.

The export is one CSV file, not a paged JSON API. The resource fetches
it through the core client, so retries, timeouts, and the typed error
mapping are the framework's, and the parsing stays in the pure
:mod:`bibliofabric.crossref.retraction_watch` module.
"""

import codecs
from collections.abc import AsyncIterator
from pathlib import Path

from bibliofabric import BaseApiClient

from ..models import RetractionWatchRecord
from ..retraction_watch import RETRACTION_WATCH_CSV_URL, RetractionWatchCsvReader

#: Headers for the CSV reads; GitLab answers ``text/plain`` on raw file
#: routes, so an ``Accept`` that asks for CSV first keeps both hosts happy.
_CSV_HEADERS = {"Accept": "text/csv, text/plain;q=0.9, */*;q=0.8"}


class RetractionWatchResource:
    """Client for the Retraction Watch CSV that Crossref publishes.

    :meth:`download` streams the file to a local path for reuse;
    :meth:`iter_rows` streams the download and yields one validated
    record per row without holding the whole file in memory. Both
    default to the canonical GitLab URL and accept any URL, so a caller
    can point them at the labs mirror
    (``RETRACTION_WATCH_LABS_URL``) or a cached copy.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource over an owning :class:`CrossrefClient`."""
        self._client = client

    async def download(
        self, dest: Path | str, *, url: str = RETRACTION_WATCH_CSV_URL
    ) -> Path:
        """Stream the CSV export to ``dest`` and return the path.

        The body goes to a temporary file next to ``dest`` and replaces
        it only when complete, so an interrupted download leaves no
        partial file behind. Parent directories are created and an
        existing file is overwritten.
        """
        return await self._client.download(url, dest, headers=_CSV_HEADERS)

    async def iter_rows(
        self, *, url: str = RETRACTION_WATCH_CSV_URL
    ) -> AsyncIterator[RetractionWatchRecord]:
        """Stream the CSV export and yield one record per data row.

        The body is decoded incrementally as UTF-8 (a byte-order mark is
        tolerated, undecodable bytes are replaced) and fed through the
        pure reader, so records arrive while the rest of the download is
        still in flight. A malformed header raises before the first
        record.
        """
        async with self._client.stream("GET", url, headers=_CSV_HEADERS) as response:
            decoder = codecs.getincrementaldecoder("utf-8-sig")("replace")
            reader = RetractionWatchCsvReader(
                request=response.request, response=response
            )
            try:
                async for block in response.aiter_bytes():
                    for record in reader.feed(decoder.decode(block)):
                        yield record
                tail = decoder.decode(b"", final=True)
                if tail:
                    for record in reader.feed(tail):
                        yield record
                for record in reader.close():
                    yield record
            finally:
                await response.aclose()


__all__ = ["RetractionWatchResource"]
