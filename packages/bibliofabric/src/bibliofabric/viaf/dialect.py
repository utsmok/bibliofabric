"""VIAF query dialect constants and CQL helpers.

The routes are content-negotiated: cluster reads answer XML, JSON,
JSON-LD, RDF, MARC 21 XML, or UNIMARC XML depending on the ``Accept``
header. This client reads clusters and search results as XML and the
AutoSuggest route as JSON.
"""

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import QueryDialect

#: Base URL of the VIAF API routes (``/viaf/{id}``, ``/viaf/search``, ...).
VIAF_API_BASE_URL = "https://viaf.org/viaf"

#: Largest ``maximumRecords`` of a full-cluster search page. The server
#: silently clamps larger values to this (the SRU ``explain`` answer
#: advertises 250, which it does not honor).
VIAF_MAX_PAGE_SIZE = 10

#: Largest ``maximumRecords`` of a BriefVIAF search page. The server
#: silently clamps larger values to this (verified live: 300 asked, 250
#: served).
VIAF_BRIEF_MAX_PAGE_SIZE = 250

#: ``page_size`` of ``search()`` when the caller passes none.
VIAF_DEFAULT_PAGE_SIZE = 10

#: ``page_size`` of brief search when the caller passes none.
VIAF_BRIEF_DEFAULT_PAGE_SIZE = 100

#: The one value the ``sortKey`` parameter accepts.
VIAF_SORT_KEY = "holdingscount"

#: CQL relations the search route accepts, per the OCLC VIAF API page.
CQL_RELATIONS = frozenset({"=", "exact", "all", "any", "<", ">", "<=", ">=", "not"})

#: The VIAF cluster id the OCLC examples use.
EXAMPLE_VIAF_ID = "102333412"

#: A dialect is required by the ``Resource`` base; the search routes of this
#: client build their wire parameters themselves, so only the shared
#: vocabulary is declared here.
VIAF_DIALECT = QueryDialect(
    page_size_param="maximumRecords",
    max_page_size=VIAF_MAX_PAGE_SIZE,
    default_page_size=VIAF_DEFAULT_PAGE_SIZE,
    iterate_page_size=VIAF_MAX_PAGE_SIZE,
    page_param=None,
    cursor_param="startRecord",
    cursor_start="1",
    sort_param="sortKey",
    query_param="query",
    select_param=None,
)


def cql(index: str, relation: str = "=", *terms: str) -> str:
    """Build one CQL search clause such as ``local.personalNames all "tolkien"``.

    Terms are quoted and joined with spaces inside the quotes, as the SRU
    route expects. ``relation`` must be one of :data:`CQL_RELATIONS`.

    Raises:
        ConfigurationError: ``relation`` is not a supported CQL relation or
            no term is given.
    """
    if relation not in CQL_RELATIONS:
        raise ConfigurationError(
            f"relation must be one of {sorted(CQL_RELATIONS)}, got {relation!r}."
        )
    if not terms:
        raise ConfigurationError("Pass at least one search term.")
    joined = " ".join(terms).replace("\\", "\\\\").replace('"', '\\"')
    return f'{index} {relation} "{joined}"'


__all__ = [
    "CQL_RELATIONS",
    "EXAMPLE_VIAF_ID",
    "VIAF_API_BASE_URL",
    "VIAF_BRIEF_DEFAULT_PAGE_SIZE",
    "VIAF_BRIEF_MAX_PAGE_SIZE",
    "VIAF_DEFAULT_PAGE_SIZE",
    "VIAF_DIALECT",
    "VIAF_MAX_PAGE_SIZE",
    "VIAF_SORT_KEY",
    "cql",
]
