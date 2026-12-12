"""Open Textbook Library query dialect constants.

``OTL_DIALECT`` tells bibliofabric how the Open Textbook Library names its
query parameters. The resource classes in
:mod:`bibliofabric.opentextbooklibrary._async` consume these constants.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the Open Textbook Library API.
OTL_API_BASE_URL = "https://open.umn.edu/opentextbooks"

#: The API returns exactly this many textbooks per page; there is no
#: page-size parameter.
OTL_PAGE_SIZE = 10

#: Field names accepted by the ``order_by`` parameter. The API sorts newest
#: first for ``publication_date`` and highest first for ``rating``; it
#: accepts no direction suffix and rejects unknown names silently by
#: falling back to the default order (id, oldest record first).
ORDER_FIELDS = frozenset({"publication_date", "rating", "copyright_year"})

#: License names accepted by the ``licenses[]`` filter.
LICENSE_VALUES = frozenset(
    {
        "Attribution",
        "Attribution-ShareAlike",
        "Attribution-NoDerivs",
        "Attribution-NonCommercial",
        "Attribution-NonCommercial-ShareAlike",
        "Attribution-NonCommercial-NoDerivs",
        "No Rights Reserved",
        "Free Documentation License (GNU)",
    }
)

#: Format names accepted by the ``formats[]`` filter.
FORMAT_VALUES = frozenset(
    {
        "Hardcopy",
        "eBook",
        "Online",
        "PDF",
        "Google Doc",
        "MS Word",
        "LaTeX",
        "XML",
        "ODF",
    }
)

#: Dialect of the textbook routes (``/textbooks.json`` and
#: ``/subjects/{id}.json``). Pages hold 10 records, page through the
#: ``page`` parameter, and the API reports ``links.total_count``.
OTL_DIALECT = QueryDialect(
    page_size_param=None,
    max_page_size=OTL_PAGE_SIZE,
    default_page_size=OTL_PAGE_SIZE,
    iterate_page_size=OTL_PAGE_SIZE,
    count_page_size=OTL_PAGE_SIZE,
    page_param="page",
    page_start=1,
    sort_param="order_by",
    query_param="q",
    select_param=None,
)

#: Dialect of the subject list route (``/subjects.json``). The route serves
#: every subject in one response and accepts no paging parameters.
SUBJECTS_DIALECT = QueryDialect(
    page_size_param=None,
    max_page_size=OTL_PAGE_SIZE,
    default_page_size=OTL_PAGE_SIZE,
    count_page_size=OTL_PAGE_SIZE,
)

__all__ = [
    "FORMAT_VALUES",
    "LICENSE_VALUES",
    "ORDER_FIELDS",
    "OTL_API_BASE_URL",
    "OTL_DIALECT",
    "OTL_PAGE_SIZE",
    "SUBJECTS_DIALECT",
]
