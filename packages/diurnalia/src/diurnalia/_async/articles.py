"""Client for the DOAJ article search route."""

from collections.abc import Mapping
from typing import Any, override

from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..filters import doi_query
from ..models import Article
from .base import DiurnaliaResourceClient


class ArticlesClient(DiurnaliaResourceClient[Article]):
    """Client for the ``/search/articles`` route.

    The route indexes about 14 million articles, but like the journals
    route it serves at most 1000 records per query, and the full article
    data dump needs an access grant from DOAJ.
    """

    path = "search/articles"
    search_prefix = "search/articles"
    record_path = "articles"
    model = Article

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Any = None,
        params: Mapping[str, Any] | None = None,
    ) -> Article:
        """Return the article with a given DOI.

        Accepts a bare DOI (``10.3389/fpubh.2020.00115``) and a DOI URL.
        Raises ``NotFoundError`` when no article carries the DOI, and
        ``ConfigurationError`` when ``select=`` is passed, because DOAJ has
        no field selection. DOAJ answers an unknown DOI with a 200 envelope
        of zero results.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support select=: DOAJ has no "
                "field selection parameter."
            )
        query = doi_query(str(id))
        page = await self.search(query=query, page_size=1, params=params)
        if not page.results:
            raise NotFoundError(f"No DOAJ article with DOI {id!r}.")
        return page.results[0]


__all__ = ["ArticlesClient"]
