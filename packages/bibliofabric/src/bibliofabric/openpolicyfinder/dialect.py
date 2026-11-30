"""Query dialect and route constants of the Open Policy Finder API.

The API serves three GET routes: ``/retrieve`` (filtered pages of records
for one item type), ``/retrieve_by_id`` (one record by numeric id or, for
publications, by ISSN), and ``/object_ids`` (a CSV id list). List paging
uses ``limit`` and ``offset``; pages deeper than the offset window continue
through the ``search_after`` token of the response body.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the Open Policy Finder API platform.
OPENPOLICYFINDER_API_BASE_URL = "https://api.openpolicyfinder.jisc.ac.uk"

#: Path of the filtered list route.
RETRIEVE_PATH = "retrieve"

#: Path of the single-record route.
RETRIEVE_BY_ID_PATH = "retrieve_by_id"

#: Path of the CSV id route.
OBJECT_IDS_PATH = "object_ids"

#: The ``item-type`` values the routes accept.
ITEM_TYPES = frozenset(
    {
        "funder",
        "funder_group",
        "repository",
        "publisher",
        "publisher_policy",
        "publication",
    }
)

#: ``limit`` of ``/retrieve``; larger values are rejected by the API.
RETRIEVE_MAX_PAGE_SIZE = 100

#: ``limit`` of ``/object_ids``; larger values are rejected by the API.
OBJECT_IDS_MAX_PAGE_SIZE = 5000

#: Position paging serves records only while ``offset * limit`` stays below
#: this number; deeper pages walk ``search_after`` tokens instead.
MAX_OFFSET_RECORDS = 10000

OPENPOLICYFINDER_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=RETRIEVE_MAX_PAGE_SIZE,
    default_page_size=RETRIEVE_MAX_PAGE_SIZE,
    iterate_page_size=RETRIEVE_MAX_PAGE_SIZE,
    offset_param="offset",
    cursor_param="search_after",
    cursor_start=None,
    sort_param="order",
)

__all__ = [
    "ITEM_TYPES",
    "MAX_OFFSET_RECORDS",
    "OBJECT_IDS_MAX_PAGE_SIZE",
    "OBJECT_IDS_PATH",
    "OPENPOLICYFINDER_API_BASE_URL",
    "OPENPOLICYFINDER_DIALECT",
    "RETRIEVE_BY_ID_PATH",
    "RETRIEVE_PATH",
    "RETRIEVE_MAX_PAGE_SIZE",
]
