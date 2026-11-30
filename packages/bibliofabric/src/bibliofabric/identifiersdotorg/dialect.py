"""Identifiers.org constants and query dialect.

The client serves two hosts: the resolution API at
:data:`RESOLVER_API_BASE_URL` (the client's ``base_url``) and the registry
API at :data:`REGISTRY_API_BASE_URL`. Registry routes are addressed as
absolute URLs because the hosts differ. The HAL page envelope is read by
:mod:`bibliofabric.identifiersdotorg.unwrapper`.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the Identifiers.org resolution API.
RESOLVER_API_BASE_URL = "https://resolver.api.identifiers.org"

#: Base URL of the Identifiers.org registry API.
REGISTRY_API_BASE_URL = "https://registry.api.identifiers.org"

#: Full copy of the registry: every namespace with its nested resources,
#: about 2 MB of JSON. Also mirrored in the ``identifiers-org/registry-data``
#: GitHub repository.
RESOLVER_DATASET_URL = f"{REGISTRY_API_BASE_URL}/resolutionApi/getResolverDataset"

#: Page size the registry answers with when ``size`` is absent.
REGISTRY_DEFAULT_PAGE_SIZE = 20

#: Largest ``size`` the registry serves in one page; a request at this size
#: returns every namespace (869), every institution (508), and every
#: location (243) of the registry in one answer, and the resources in two.
REGISTRY_MAX_PAGE_SIZE = 1000

#: Page size ``iterate()`` uses; the registry caps at no smaller value, so
#: asking for fewer records only costs extra requests.
REGISTRY_ITERATE_PAGE_SIZE = 1000

IDORG_DIALECT = QueryDialect(
    page_size_param="size",
    max_page_size=REGISTRY_MAX_PAGE_SIZE,
    default_page_size=REGISTRY_DEFAULT_PAGE_SIZE,
    iterate_page_size=REGISTRY_ITERATE_PAGE_SIZE,
    count_page_size=1,
    page_param="page",
    page_start=0,
    sort_param="sort",
    query_param=None,
    select_param=None,
)


def spring_sort(value: str) -> str:
    """Convert ``field:asc`` to the Spring ``field,asc`` spelling.

    The shared ``Resource`` sort vocabulary is ``field`` or
    ``field:asc|desc``; the registry reads ``sort=field,asc``.
    """
    return value.replace(":", ",")


__all__ = [
    "IDORG_DIALECT",
    "REGISTRY_API_BASE_URL",
    "REGISTRY_DEFAULT_PAGE_SIZE",
    "REGISTRY_ITERATE_PAGE_SIZE",
    "REGISTRY_MAX_PAGE_SIZE",
    "RESOLVER_API_BASE_URL",
    "RESOLVER_DATASET_URL",
    "spring_sort",
]
