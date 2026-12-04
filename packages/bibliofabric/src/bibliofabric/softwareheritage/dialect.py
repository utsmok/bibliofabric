"""Software Heritage API constants and query dialect.

The archive API carries the paging state in RFC 5988 ``Link`` headers, so the
dialect declares no paging parameters; every list route walks through
``_walk_pages`` with the next-page URL of the ``Link`` header as the cursor.
"""

from bibliofabric import QueryDialect, ids

#: Base URL of the Software Heritage archive Web API.
SWH_API_BASE_URL = "https://archive.softwareheritage.org/api/1"

#: Path of the API health check, relative to the base URL.
SWH_PING_PATH = "ping/"

#: SWHID object types accepted by routes that take an object identifier; the
#: canonical set lives in :mod:`bibliofabric.ids` with the SWHID normalizer.
SWHID_TYPES = ids.SWHID_TYPES

#: Hash algorithms accepted by the content routes.
HASH_TYPES = frozenset({"sha1", "sha1_git", "sha256", "blake2s256"})

#: Visit types the save-request routes accept.
VISIT_TYPES = frozenset({"bzr", "cvs", "git", "hg", "svn", "tarball"})

#: Vault bundle types with a status and a raw download route.
VAULT_BUNDLES = frozenset({"flat", "git-bare", "gitfast"})

#: Formats the external-identifier routes accept.
EXTID_FORMATS = frozenset({"base64url", "hex", "raw"})

#: Formats the citation routes accept.
CITATION_FORMATS = frozenset({"bibtex", "csl"})

#: Hard cap on the SWHIDs one ``/known/`` request may carry.
KNOWN_BATCH_CAP = 1000

#: Largest page the origin search accepts through its ``limit`` parameter.
SEARCH_MAX_LIMIT = 1000

#: Largest page the ``/origins/`` listing accepts through ``origin_count``.
ORIGINS_MAX_COUNT = 10000

#: Largest page the metadata search accepts through its ``limit`` parameter.
METADATA_SEARCH_MAX_LIMIT = 100

SWH_DIALECT = QueryDialect(
    page_size_param=None,
    max_page_size=1000,
    default_page_size=10,
    page_param=None,
    cursor_param=None,
    sort_param=None,
    query_param=None,
    select_param=None,
)
