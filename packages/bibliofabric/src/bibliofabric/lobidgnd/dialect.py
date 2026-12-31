"""Shared constants and the query dialect of the lobid-gnd client."""

from bibliofabric.paging import QueryDialect

#: Base URL of the lobid-gnd API.
LOBIDGND_API_BASE_URL = "https://lobid.org/gnd"

#: URL of the JSON-LD context every API answer references.
LOBIDGND_CONTEXT_URL = f"{LOBIDGND_API_BASE_URL}/context.jsonld"

#: The entity types the reconciliation manifest publishes, plus ``Person``,
#: which the API documentation uses as a filter value.
GND_ENTITY_TYPES = (
    "AuthorityResource",
    "CorporateBody",
    "ConferenceOrEvent",
    "DifferentiatedPerson",
    "Family",
    "Person",
    "PlaceOrGeographicName",
    "SubjectHeading",
    "Work",
)

#: Maximum Elasticsearch result window (``from + size``).
LOBIDGND_MAX_WINDOW = 10_000

#: Search pages with ``from``/``size``. Elasticsearch rejects deep windows:
#: the upstream answers 500 once ``from`` passes roughly 10000, and it
#: ignores ``from`` at the boundary, so iteration caps there.
LOBIDGND_DIALECT = QueryDialect(
    page_size_param="size",
    max_page_size=1000,
    default_page_size=100,
    iterate_page_size=1000,
    page_param=None,
    page_start=0,
    offset_param="from",
    max_offset=9999,
    cursor_param=None,
    sort_param="sort",
    query_param="q",
    select_param=None,
    count_page_size=1,
)

__all__ = [
    "GND_ENTITY_TYPES",
    "LOBIDGND_API_BASE_URL",
    "LOBIDGND_CONTEXT_URL",
    "LOBIDGND_DIALECT",
    "LOBIDGND_MAX_WINDOW",
]
