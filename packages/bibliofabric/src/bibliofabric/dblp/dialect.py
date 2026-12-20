"""DBLP query dialect constants.

``DBLP_DIALECT`` tells bibliofabric how DBLP names its query parameters. The
resource clients that consume these constants live in
:mod:`bibliofabric.dblp._async.resources` (their sync twins are generated
from it).
"""

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import QueryDialect

#: Base URL of the dedicated DBLP API (v1, launched December 2026).
DBLP_API_BASE_URL = "https://api.dblp.org/v1/"

#: The FAQ names 1000 as the cap of the ``h`` parameter, but the live API
#: serves at most this many hits per request; asking for more only pads the
#: URL. Verified against ``h=1000``, which the API answers with
#: ``@sent`` 100.
DBLP_MAX_PAGE_SIZE = 100

#: Page size ``iterate()`` uses when the caller passes none. Smaller than
#: the cap so that one paced request per second still makes steady progress.
DBLP_ITERATE_PAGE_SIZE = 100

DBLP_DIALECT = QueryDialect(
    page_size_param="h",
    max_page_size=DBLP_MAX_PAGE_SIZE,
    default_page_size=30,
    iterate_page_size=DBLP_ITERATE_PAGE_SIZE,
    count_page_size=1,
    page_param=None,
    page_start=0,
    offset_param="f",
    max_offset=None,
    sort_param=None,
    query_param="q",
    select_param=None,
)

__all__ = [
    "DBLP_API_BASE_URL",
    "DBLP_DIALECT",
    "DBLP_ITERATE_PAGE_SIZE",
    "DBLP_MAX_PAGE_SIZE",
    "record_key",
]


def record_key(value: str) -> str:
    """Return the DBLP record key of a bare key or a ``dblp.org/rec/`` URL.

    Accepts ``journals/biodb/JoshiMKJIS25``,
    ``https://dblp.org/rec/journals/biodb/JoshiMKJIS25``,
    ``https://api.dblp.org/v1/rec/journals/biodb/JoshiMKJIS25``, and the same
    URLs with a ``.xml`` or ``.html`` suffix. A blank key raises
    :class:`bibliofabric.exceptions.ConfigurationError`.
    """
    key = value.strip().removesuffix(".xml").removesuffix(".html")
    if key.lower().startswith(("http://", "https://")):
        _, _, rest = key.partition("://")
        key = (
            rest.partition("/")[2]
            .removeprefix("v1/")
            .removeprefix("rec/")
            .removesuffix(".html")
        )
    if not key:
        raise ConfigurationError("record key must not be empty.")
    return key
