"""Constants of the arXiv query API (``export.arxiv.org/api/query``)."""

from collections.abc import Sequence

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import QueryDialect

#: Base URL of the arXiv API. ``/query`` below it is the only read route.
ARXIV_API_BASE_URL = "https://export.arxiv.org/api"

#: Results per request that the API documentation allows. The live API
#: answered 3000 on 2026-11-28, but the documented slice size is 2000.
ARXIV_MAX_RESULTS_PER_PAGE = 2000

#: Results one query reaches through ``start`` and ``max_results`` together,
#: per the API documentation.
ARXIV_MAX_TOTAL_RESULTS = 30_000

#: Default page size of :meth:`QueryResource.search`, as on the API.
ARXIV_DEFAULT_PAGE_SIZE = 10

#: Ids per ``id_list`` request; keeps the URL short.
ARXIV_BATCH_SIZE = 100

#: Page size :meth:`QueryResource.iterate` uses when the caller passes none.
ARXIV_ITERATE_PAGE_SIZE = 100

#: Wire values of the ``sortBy`` parameter.
_SORT_FIELDS = frozenset({"relevance", "lastUpdatedDate", "submittedDate"})

#: Wire values of the ``sortOrder`` parameter.
_SORT_ORDERS = frozenset({"ascending", "descending"})

#: Caller-facing aliases for the wire field names.
_FIELD_ALIASES = {
    "submitted_date": "submittedDate",
    "updated": "lastUpdatedDate",
    "updated_date": "lastUpdatedDate",
}

#: Caller-facing aliases for the wire order names.
_ORDER_ALIASES = {"asc": "ascending", "desc": "descending"}

#: The query route: arXiv paged search with ``start``/``max_results``.
ARXIV_QUERY_DIALECT = QueryDialect(
    page_size_param="max_results",
    max_page_size=ARXIV_MAX_RESULTS_PER_PAGE,
    default_page_size=ARXIV_DEFAULT_PAGE_SIZE,
    iterate_page_size=ARXIV_ITERATE_PAGE_SIZE,
    count_page_size=1,
    page_param=None,
    page_start=0,
    offset_param="start",
    max_offset=ARXIV_MAX_TOTAL_RESULTS,
    cursor_param=None,
    cursor_start=None,
    sort_param="sortBy",
    query_param="search_query",
    select_param=None,
)


def parse_sort(sort: str | Sequence[str]) -> dict[str, str]:
    """Turn one ``sort`` value into the wire ``sortBy``/``sortOrder`` pair.

    ``sort`` reads ``"field"`` or ``"field:asc"``. Fields accept the wire
    names (``relevance``, ``lastUpdatedDate``, ``submittedDate``) and the
    aliases ``submitted_date``, ``updated``, ``updated_date``; orders
    accept ``asc``/``desc`` and the wire names. A bare field omits
    ``sortOrder``, which the API treats as descending except for
    ``relevance``.
    """
    values = [sort] if isinstance(sort, str) else list(sort)
    if len(values) != 1:
        raise ConfigurationError(
            f"sort takes one value of the form 'field' or 'field:asc', got {sort!r}."
        )
    value = values[0]
    field, _, order = value.partition(":")
    field = _FIELD_ALIASES.get(field, field)
    if field not in _SORT_FIELDS:
        raise ConfigurationError(
            f"sort accepts {' / '.join(sorted(_SORT_FIELDS | frozenset(_FIELD_ALIASES)))} "
            f"(optionally ':asc' or ':desc'), got {value!r}."
        )
    params: dict[str, str] = {"sortBy": field}
    if order:
        order = _ORDER_ALIASES.get(order, order)
        if order not in _SORT_ORDERS:
            raise ConfigurationError(
                f"the order of sort accepts asc / desc, got {value!r}."
            )
        params["sortOrder"] = order
    return params


__all__ = [
    "ARXIV_API_BASE_URL",
    "ARXIV_BATCH_SIZE",
    "ARXIV_DEFAULT_PAGE_SIZE",
    "ARXIV_ITERATE_PAGE_SIZE",
    "ARXIV_MAX_RESULTS_PER_PAGE",
    "ARXIV_MAX_TOTAL_RESULTS",
    "ARXIV_QUERY_DIALECT",
]
