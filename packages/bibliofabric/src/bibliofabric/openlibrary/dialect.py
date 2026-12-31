"""Query dialects and route constants of the Open Library API.

Open Library pages its search routes by ``page`` (starting at 1) with a
``limit``. The work-editions and author-works list routes use the same
``page``/``limit`` pair on their ``entries`` envelopes. The covers service
lives on its own host and gets its own rate class.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the Open Library read API.
OPENLIBRARY_BASE_URL = "https://openlibrary.org"

#: Base URL of the covers service, a separate host with its own rate limits.
COVERS_BASE_URL = "https://covers.openlibrary.org"

#: Host of the covers service; its requests get the ``covers`` rate class.
COVERS_HOST = "covers.openlibrary.org"

#: Search answers at most this many records per page; a larger ``limit``
#: raises :class:`bibliofabric.ConfigurationError` in the client instead of
#: a server error upstream.
SEARCH_MAX_PAGE_SIZE = 10000

#: Default records per search page. The API default is 100; bibliofabric
#: stays lower because every search request counts against a one-request
#: per-second budget on the anonymous tier.
SEARCH_DEFAULT_PAGE_SIZE = 100

#: Records per page of the ``entries`` list routes (work editions, author
#: works). The API defaults to 10 and answers ``limit`` up to the same
#: search cap.
ENTRIES_MAX_PAGE_SIZE = 10000

#: Cover sizes the covers service accepts.
COVER_SIZES = ("S", "M", "L")

#: The search dialect of ``/search.json``, ``/search/authors.json``, and
#: ``/search/subjects.json``: ``q``, ``page`` from 1, ``limit``.
OPENLIBRARY_SEARCH_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=SEARCH_MAX_PAGE_SIZE,
    default_page_size=SEARCH_DEFAULT_PAGE_SIZE,
    iterate_page_size=500,
    count_page_size=1,
    page_param="page",
    page_start=1,
    query_param="q",
    sort_param=None,
    select_param=None,
)

#: The dialect of the ``entries`` list routes (``.../editions.json``,
#: ``.../works.json``), which page with ``page`` and ``limit`` too.
OPENLIBRARY_ENTRIES_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=ENTRIES_MAX_PAGE_SIZE,
    default_page_size=50,
    iterate_page_size=500,
    count_page_size=1,
    page_param="page",
    page_start=1,
    query_param=None,
    sort_param=None,
    select_param=None,
)
