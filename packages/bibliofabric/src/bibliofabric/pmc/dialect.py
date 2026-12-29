"""Constants of the two PMC hosts.

``IDCONV_DIALECT`` tells bibliofabric how the PMC ID Converter reads its
query string. The resource that consumes these constants lives in
:mod:`bibliofabric.pmc._async.resources` (its sync twin is generated from it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the PMC ID Converter. The route ends in a slash; the resource
#: joins it with an empty path.
DEFAULT_IDCONV_BASE_URL = "https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles"

#: The ID Converter's former address. It answers 301 to the route above and
#: keeps the query string (measured 2026-12-29), so a request there costs one
#: extra round trip.
LEGACY_IDCONV_BASE_URL = "https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/"

#: Most ids one ID Converter request takes. 200 answer ``status: ok``; 201
#: answer HTTP 400 with no record (measured 2026-12-29).
IDCONV_MAX_IDS = 200

#: Values of the ``idtype`` parameter. The upstream also lists ``auto``, its
#: default when the parameter is absent.
IDCONV_ID_TYPES = frozenset({"pmcid", "pmid", "doi", "mid"})

#: Base URL of the PMC Open Access Subset Open Data bucket. Every request is
#: anonymous.
DEFAULT_OPENDATA_BASE_URL = "https://pmc-oa-opendata.s3.amazonaws.com"

#: Name of the bucket as the manifest URLs spell it (``s3://pmc-oa-opendata/``).
OPENDATA_BUCKET = "pmc-oa-opendata"

#: XML namespace of the ListObjectsV2 answer.
S3_XML_NAMESPACE = "http://s3.amazonaws.com/doc/2006-03-01/"

IDCONV_DIALECT = QueryDialect(
    page_size_param=None,
    max_page_size=IDCONV_MAX_IDS,
    default_page_size=IDCONV_MAX_IDS,
    iterate_page_size=IDCONV_MAX_IDS,
    count_page_size=0,
    page_param=None,
    sort_param=None,
    query_param=None,
    select_param=None,
)
"""The ID Converter pages not at all: ids travel in one ``ids`` parameter, up
to :data:`IDCONV_MAX_IDS` a request, and there is no sort, query, or select."""
