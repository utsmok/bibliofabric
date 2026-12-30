"""Resource clients for the JCT published CSV exports.

Neither export is a paged JSON API: the index is one CSV file and a
sheet is one CSV file. The resources fetch through the core client, so
pacing, retries and the typed error mapping are the framework's, and
pass the Data URLs of the index rows as the absolute URLs they are.
"""

import builtins
from pathlib import Path

from bibliofabric import BaseApiClient, ConfigurationError, attached_request

from ..dialect import JCT_INDEX_URL
from ..models import (
    AgreementIndex,
    AgreementIndexEntry,
    AgreementSheet,
    AgreementSheetRow,
)
from ..sheet_csv import iter_index_rows, iter_sheet_rows

#: Headers for the CSV reads; Google answers ``text/csv`` on the
#: published-CSV routes.
_CSV_HEADERS = {"Accept": "text/csv, */*"}


def _sheet_url(url: str) -> str:
    """Return the cleaned sheet URL, or raise when the index row has none."""
    clean_url = url.strip()
    if not clean_url:
        raise ConfigurationError(
            "the agreement entry carries no Data URL; the index lists a few "
            "rows without a published sheet, skip them before fetching"
        )
    return clean_url


class AgreementsResource:
    """Client for the Transformative Agreement Index.

    The index lists every current agreement as one row per relationship
    group: ``esac_id``, ``relationship``, ``end_date``, ``ca_only``,
    ``data_url`` and ``last_reviewed``, verbatim. Rows without an
    ``esac_id`` or a ``data_url`` still yield (the live index carries
    one), because the client returns the file as cOAlition S publishes
    it; skip them before fetching sheets.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the agreements client over an owning :class:`JctClient`."""
        self._client = client

    async def fetch(self) -> AgreementIndex:
        """Fetch the index: the raw bytes plus the validated rows.

        One request serves both halves: ``content`` is the exact response
        body for landing, ``rows`` the validated entries. :meth:`list`
        reads its rows from here.
        """
        response = await self._client.request(
            "GET", JCT_INDEX_URL, headers=_CSV_HEADERS, follow_redirects=True
        )
        rows = list(
            iter_index_rows(
                response.content,
                AgreementIndexEntry,
                request=attached_request(response),
                response=response,
            )
        )
        return AgreementIndex(url=JCT_INDEX_URL, content=response.content, rows=rows)

    # Python 3.14 evaluates the annotation in class scope, where ``list``
    # is this method.
    async def list(self) -> builtins.list[AgreementIndexEntry]:
        """Fetch the index and return one validated entry per row.

        The index is about 600 rows and 130 KB, small enough to return
        as a list. Rows appear in the order of the sheet.
        """
        return (await self.fetch()).rows

    async def download(self, dest: Path | str) -> Path:
        """Stream the index CSV to ``dest`` and return the path.

        The body goes to a temporary file next to ``dest`` and replaces
        it only when complete, so an interrupted download leaves no
        partial file behind. Parent directories are created, an
        existing file is overwritten.
        """
        return await self._client.download(JCT_INDEX_URL, dest, headers=_CSV_HEADERS)


class SheetsResource:
    """Client for the per-agreement sheets.

    A sheet URL is the ``data_url`` of an
    :class:`~bibliofabric.jct.AgreementIndexEntry`. The URLs are
    absolute Google Sheets published-CSV addresses and are passed
    through unchanged; a full harvest reads about 547 of them, which
    the client paces at one request per second by default.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the sheets client over an owning :class:`JctClient`."""
        self._client = client

    async def fetch(self, url: str) -> AgreementSheet:
        """Fetch one agreement sheet: the raw bytes plus the validated rows.

        One request serves both halves: ``content`` is the exact
        response body for landing, ``rows`` the validated cross-product
        records. An empty ``url`` raises
        :class:`bibliofabric.ConfigurationError`, because the live index
        carries rows without a ``Data URL``.
        """
        clean_url = _sheet_url(url)
        response = await self._client.request(
            "GET", clean_url, headers=_CSV_HEADERS, follow_redirects=True
        )
        rows = list(
            iter_sheet_rows(
                response.content,
                AgreementSheetRow,
                request=attached_request(response),
                response=response,
            )
        )
        return AgreementSheet(url=clean_url, content=response.content, rows=rows)

    async def download(self, url: str, dest: Path | str) -> Path:
        """Stream one agreement sheet to ``dest`` and return the path.

        Same atomic-write behaviour as :meth:`AgreementsResource.download`.
        Read a landed copy with :func:`bibliofabric.jct.iter_sheet_rows`
        and ``Path.read_bytes()``.
        """
        return await self._client.download(_sheet_url(url), dest, headers=_CSV_HEADERS)


__all__ = ["AgreementsResource", "SheetsResource"]
