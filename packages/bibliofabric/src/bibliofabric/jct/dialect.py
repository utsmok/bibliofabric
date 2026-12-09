"""JCT source constants.

The agreement data is a published Google Sheets CSV export, not a JSON
REST API: one index sheet lists the agreements and one sheet per
agreement lists its journals and institutions. Both live on
``docs.google.com`` and answer absolute URLs, which the client passes
through unchanged (:meth:`BaseApiClient._resolve_url` keeps every
``http(s)://`` URL as it is). The documented JSON routes of
``api.journalcheckertool.org`` are per-query compliance checks
(``/calculate``, ``/ta``, ``/tj``); none of them serves the index or the
agreement sheets, so the base URL below stays the client's home for a
future JSON route and no request is sent to it today.
"""

#: Base URL of the JCT public API (see
#: https://journalcheckertool.org/apidocs). The published agreement data
#: has no JSON route, so the client only defaults to this host.
JCT_API_BASE_URL = "https://api.journalcheckertool.org"

#: The Transformative Agreement Index: one row per agreement and
#: relationship group, with the ``Data URL`` of the agreement sheet.
#: This is the URL cOAlition S publishes on
#: https://journalcheckertool.org/transformative-agreements/ and the one
#: journal-browser harvests today.
JCT_INDEX_URL = (
    "https://docs.google.com/spreadsheets/d/e/"
    "2PACX-1vStezELi7qnKcyE8OiO2OYx2kqQDOnNsDX1JfAsK487n2uB_Dve5iDTwhUFfJ7eFPDhEjkfhXhqVTGw"
    "/pub?gid=1130349201&single=true&output=csv"
)

__all__ = ["JCT_API_BASE_URL", "JCT_INDEX_URL"]
