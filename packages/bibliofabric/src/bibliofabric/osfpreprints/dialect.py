"""OSF Preprints query dialect constants.

Every OSF list route pages with a numeric ``page`` parameter and honors
``page[size]`` up to 100 (larger values are silently clamped, and the answer
reports the clamped value as ``links.meta.per_page``). The preprint provider
list route is the exception: it defaults to and accepts ``page[size]`` up to
1000. Upstream silently ignores an unknown ``sort`` value, so the client
validates sort options against the set it verified live.
"""

from dataclasses import replace

from bibliofabric.paging import QueryDialect

#: Base URL of the OSF API v2.
OSFPREPRINTS_API_BASE_URL = "https://api.osf.io/v2/"

#: Maximum ``page[size]`` of every list route except the provider list.
OSF_MAX_PAGE_SIZE = 100

#: Default and maximum ``page[size]`` of the preprint provider list route.
PROVIDERS_MAX_PAGE_SIZE = 1000

#: Sort values the preprint list routes accept (``-`` prefix flips to
#: descending). Verified live: an unknown sort is silently ignored by the
#: API, so the client rejects it instead of returning the default order.
PREPRINT_SORT_OPTIONS = frozenset(
    {
        "date_created",
        "-date_created",
        "date_modified",
        "-date_modified",
        "date_published",
        "-date_published",
    }
)

OSF_DIALECT = QueryDialect(
    page_param="page",
    page_start=1,
    page_size_param="page[size]",
    default_page_size=10,
    max_page_size=OSF_MAX_PAGE_SIZE,
    iterate_page_size=OSF_MAX_PAGE_SIZE,
    sort_param="sort",
    count_page_size=1,
)
"""Dialect of every preprint route and provider sub-route."""

PROVIDERS_DIALECT = replace(
    OSF_DIALECT,
    default_page_size=PROVIDERS_MAX_PAGE_SIZE,
    max_page_size=PROVIDERS_MAX_PAGE_SIZE,
    iterate_page_size=PROVIDERS_MAX_PAGE_SIZE,
)
"""Dialect of the preprint provider list route, which serves 1000 records
per page (the whole list) instead of the usual 100."""


def dialect_with(page_size: int) -> QueryDialect:
    """Return ``OSF_DIALECT`` with another page-size behavior.

    Provider sub-routes such as ``taxonomies`` default to 10 records per
    page but accept up to ``OSF_MAX_PAGE_SIZE``, so scoped listing helpers
    walk them at the maximum page size.
    """
    return replace(OSF_DIALECT, default_page_size=page_size)


__all__ = [
    "OSF_DIALECT",
    "OSF_MAX_PAGE_SIZE",
    "OSFPREPRINTS_API_BASE_URL",
    "PREPRINT_SORT_OPTIONS",
    "PROVIDERS_DIALECT",
    "PROVIDERS_MAX_PAGE_SIZE",
    "dialect_with",
]
