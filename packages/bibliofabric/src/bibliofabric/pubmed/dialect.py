"""Constants and the query dialect of the NCBI E-utilities client."""

from bibliofabric.paging import QueryDialect

#: Base URL of the E-utilities on the NCBI host. Every route of this client
#: is a ``*.fcgi`` script below it.
EUTILS_BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

#: Ceiling ``esearch.fcgi`` accepts for ``retmax``, per the documentation.
ESEARCH_MAX_PAGE_SIZE = 100_000

#: ``retmax`` the API answers when a request sends none.
ESEARCH_DEFAULT_PAGE_SIZE = 20

#: ``retmax`` :meth:`IdsResource.iterate` uses when the caller passes none.
ESEARCH_ITERATE_PAGE_SIZE = 500

#: E-articles fetched per ``efetch.fcgi`` request; upstream asks callers to
#: switch to POST above 200 ids, so batches stay at or below this size.
EFETCH_BATCH_SIZE = 200

#: ``retmax`` :meth:`RecordsResource.search` requests per efetch call when
#: the caller passes none.
EFETCH_DEFAULT_PAGE_SIZE = 200

#: ``retmax`` :meth:`SummariesResource.search` requests per esummary call.
ESUMMARY_DEFAULT_PAGE_SIZE = 200

#: Search pages by ``retstart`` offset; ``retmax=0`` answers the hit count
#: with an empty ``idlist``, which is what ``count()`` requests.
PUBMED_ESEARCH_DIALECT = QueryDialect(
    page_size_param="retmax",
    max_page_size=ESEARCH_MAX_PAGE_SIZE,
    default_page_size=ESEARCH_DEFAULT_PAGE_SIZE,
    iterate_page_size=ESEARCH_ITERATE_PAGE_SIZE,
    count_page_size=0,
    page_param=None,
    offset_param="retstart",
    cursor_param=None,
    sort_param="sort",
    query_param="term",
    select_param=None,
)

__all__ = [
    "ESEARCH_DEFAULT_PAGE_SIZE",
    "ESEARCH_ITERATE_PAGE_SIZE",
    "ESEARCH_MAX_PAGE_SIZE",
    "ESUMMARY_DEFAULT_PAGE_SIZE",
    "EFETCH_BATCH_SIZE",
    "EFETCH_DEFAULT_PAGE_SIZE",
    "EUTILS_BASE_URL",
    "PUBMED_ESEARCH_DIALECT",
]
