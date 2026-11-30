"""ClinicalTrials.gov query dialect constants.

``CTG_DIALECT`` tells bibliofabric how ClinicalTrials.gov names its query
parameters. The resource client that consumes these constants lives in
:mod:`bibliofabric.clinicaltrials._async.resources` (its sync twin is
generated from it).
"""

import re

from bibliofabric.paging import QueryDialect

#: Base URL of the ClinicalTrials.gov Data API v2.
CTG_API_BASE_URL = "https://clinicaltrials.gov/api/v2"

#: The API serves at most 1,000 studies per page and coerces larger
#: ``pageSize`` values down to 1,000.
MAX_PAGE_SIZE = 1_000

#: Field types accepted by ``GET /stats/field/values?types=``.
FIELD_STATS_TYPES = frozenset(
    {"ENUM", "STRING", "DATE", "INTEGER", "NUMBER", "BOOLEAN"}
)

#: Shape of a canonical NCT id, matched case-insensitively upstream; ``NCT``
#: followed by up to eight digits where leading zeros may precede the first
#: nonzero digit.
NCT_ID_PATTERN = re.compile(r"^NCT0*[1-9]\d{0,7}$", re.IGNORECASE)

CTG_DIALECT = QueryDialect(
    page_size_param="pageSize",
    max_page_size=MAX_PAGE_SIZE,
    default_page_size=10,
    iterate_page_size=MAX_PAGE_SIZE,
    count_page_size=1,
    page_param=None,
    page_start=1,
    offset_param=None,
    cursor_param="pageToken",
    # The first request omits pageToken; only nextPageToken values continue.
    cursor_start=None,
    sort_param="sort",
    # ``query=`` on the search methods carries the basic ``query.term`` area.
    query_param="query.term",
    select_param="fields",
)
