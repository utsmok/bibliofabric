"""Query dialect and route constants of the OpenStax CMS API.

The API is the Wagtail v2 pages API. List routes page with ``limit`` and
``offset``, accept free text as ``search``, sort with ``order``, and
select fields with the comma-separated ``fields`` parameter. Filters are
plain model-field parameters such as ``slug`` and ``book_state``; a bad
filter value comes back as HTTP 200 with a ``message`` body, which the
client reports as :class:`APIError` on the empty answer.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the OpenStax CMS API.
OPENSTAX_BASE_URL = "https://openstax.org/apps/cms/api/v2"

#: The page-type filter that selects book pages.
BOOK_PAGE_TYPE = "books.Book"

#: The dialect of the ``/pages/`` list route: ``limit``/``offset`` paging,
#: ``search`` for free text, ``order`` for sorting, ``fields`` for
#: selection.
OPENSTAX_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=200,
    default_page_size=50,
    iterate_page_size=200,
    count_page_size=1,
    page_param=None,
    offset_param="offset",
    query_param="search",
    sort_param="order",
    select_param="fields",
)

__all__ = ["BOOK_PAGE_TYPE", "OPENSTAX_BASE_URL", "OPENSTAX_DIALECT"]
