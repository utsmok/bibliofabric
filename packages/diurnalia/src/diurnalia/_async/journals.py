"""Client for the DOAJ journal search route."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any, override

from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..dialect import DOAJ_JOURNAL_CSV_URL
from ..filters import issn_query
from ..models import Journal
from .base import DiurnaliaResourceClient


class JournalsClient(DiurnaliaResourceClient[Journal]):
    """Client for the ``/search/journals`` route.

    DOAJ has no journal listing; every read goes through a search. One
    query reaches at most 1000 records (page and page size combined). For
    the whole registry, :meth:`download_csv` fetches the public CSV export
    of every journal.
    """

    path = "search/journals"
    search_prefix = "search/journals"
    record_path = "journals"
    model = Journal

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Any = None,
        params: Mapping[str, Any] | None = None,
    ) -> Journal:
        """Return the journal with a given ISSN.

        Accepts the grouped (``1932-6203``) and the compact (``19326203``)
        spelling and an ISSN URL. The search matches the print and the
        electronic ISSN, because DOAJ indexes both in one field. Raises
        ``NotFoundError`` when no journal carries the ISSN and
        ``ConfigurationError`` when ``select=`` is passed, because DOAJ has
        no field selection.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support select=: DOAJ has no "
                "field selection parameter."
            )
        query = issn_query(str(id))
        page = await self.search(query=query, page_size=1, params=params)
        if not page.results:
            raise NotFoundError(f"No DOAJ journal with ISSN {id!r}.")
        return page.results[0]

    async def download_csv(self, dest: Path | str) -> Path:
        """Stream the public CSV export of every DOAJ journal to ``dest``.

        The export holds one row per journal with 52 columns (2026-11-28)
        and is about 26 MB. Read it with :func:`diurnalia.iter_journal_csv`.
        The download goes to a temporary file next to ``dest`` that replaces
        ``dest`` only after the last chunk arrived, so an interrupted
        download leaves no partial file. Parent directories are created, an
        existing file is overwritten, and the path is returned.
        """
        return await self._client.download(
            DOAJ_JOURNAL_CSV_URL, dest, headers={"Accept": "text/csv, */*"}
        )


__all__ = ["JournalsClient"]
