"""Client for the DOAJ journal search route."""

from pathlib import Path
from typing import override

from ..dialect import DOAJ_JOURNAL_CSV_URL
from ..filters import issn_query
from ..models import Journal
from .base import DoajResource


class JournalsResource(DoajResource[Journal]):
    """Client for the ``/search/journals`` route.

    DOAJ has no journal listing; every read goes through a search. One
    query reaches at most 1000 records (page and page size combined);
    ``iterate()`` and ``collect()`` stop cleanly there. For the whole
    registry, :meth:`download_csv` fetches the public CSV export of every
    journal.
    """

    path = "search/journals"
    search_prefix = "search/journals"
    record_path = "journals"
    model = Journal
    identifier_name = "ISSN"
    record_noun = "journal"

    @override
    def _identifier_query(self, value: str) -> str:
        """Return the ``issn:`` clause for ``value``."""
        return issn_query(value)

    async def download_csv(self, dest: Path | str) -> Path:
        """Stream the public CSV export of every DOAJ journal to ``dest``.

        The export holds one row per journal with 52 columns (2026-11-28)
        and is about 26 MB. Read it with :func:`bibliofabric.doaj.iter_journal_csv`.
        The download goes to a temporary file next to ``dest`` that replaces
        ``dest`` only after the last chunk arrived, so an interrupted
        download leaves no partial file. Parent directories are created, an
        existing file is overwritten, and the path is returned.
        """
        return await self._client.download(
            DOAJ_JOURNAL_CSV_URL, dest, headers={"Accept": "text/csv, */*"}
        )


__all__ = ["JournalsResource"]
