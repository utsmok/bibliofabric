"""Dryad query dialect constants.

``DRYAD_DIALECT`` tells bibliofabric how the Dryad API v2 names its paging
parameters. Dryad pages by ``page`` and ``per_page``; there is no cursor,
no sorting, and no field selection on any route.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the Dryad API v2.
DRYAD_API_BASE_URL = "https://datadryad.org/api/v2"

#: OAuth2 token endpoint the client-credentials flow exchanges the
#: application id and secret at.
DRYAD_OAUTH_TOKEN_URL = "https://datadryad.org/oauth/token"

#: Largest ``per_page`` the API accepts; larger values are silently clamped
#: to 100 upstream.
DRYAD_MAX_PAGE_SIZE = 100

#: ``per_page`` the API answers when the parameter is absent.
DRYAD_DEFAULT_PAGE_SIZE = 20

DRYAD_DIALECT = QueryDialect(
    page_size_param="per_page",
    max_page_size=DRYAD_MAX_PAGE_SIZE,
    default_page_size=DRYAD_DEFAULT_PAGE_SIZE,
    iterate_page_size=DRYAD_MAX_PAGE_SIZE,
    count_page_size=1,
    page_param="page",
    page_start=1,
    sort_param=None,
    query_param="q",
    select_param=None,
)


__all__ = [
    "DRYAD_API_BASE_URL",
    "DRYAD_DEFAULT_PAGE_SIZE",
    "DRYAD_DIALECT",
    "DRYAD_MAX_PAGE_SIZE",
    "DRYAD_OAUTH_TOKEN_URL",
]
