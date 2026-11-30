"""HK-dir kanalregister query dialect constants.

The kanalregister API serves the DBH publication-channel tables (850 to
853). It has no paging: every query answer carries the full result list.
The resource clients that consume these constants live in
:mod:`bibliofabric.hkdir._async.base` (its sync twin is generated from it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the DBH kanalregister API.
HKDIR_API_BASE_URL = "https://kanalregister.hkdir.no/api/krtabeller"

#: GET route that streams one whole table as CSV (``?rptNr=<tabell_id>``).
HKDIR_BULK_CSV_PATH = "bulk-csv"

#: POST route that answers a DBH query as JSON.
HKDIR_QUERY_JSON_PATH = "hentJSONTabellData"

#: POST route that answers the same DBH query as semicolon-separated CSV.
HKDIR_QUERY_CSV_PATH = "hentCSVTabellData"

#: One DBH query per request body; the API has no page, offset, or cursor
#: parameters, and no totals. Search answers carry every matching record.
HKDIR_DIALECT = QueryDialect()

__all__ = [
    "HKDIR_API_BASE_URL",
    "HKDIR_BULK_CSV_PATH",
    "HKDIR_DIALECT",
    "HKDIR_QUERY_CSV_PATH",
    "HKDIR_QUERY_JSON_PATH",
]
