"""Client for the DOAJ article search route."""

from typing import override

from ..filters import doi_query
from ..models import Article
from .base import DoajResource


class ArticlesResource(DoajResource[Article]):
    """Client for the ``/search/articles`` route.

    The route indexes about 14 million articles, but like the journals
    route it serves at most 1000 records per query, and the full article
    data dump needs an access grant from DOAJ.
    """

    path = "search/articles"
    search_prefix = "search/articles"
    record_path = "articles"
    model = Article
    identifier_name = "DOI"
    record_noun = "article"

    @override
    def _identifier_query(self, value: str) -> str:
        """Return the ``doi:`` clause for ``value``."""
        return doi_query(value)


__all__ = ["ArticlesResource"]
