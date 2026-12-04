"""Mir@bel query dialect constants.

``MIRABEL_DIALECT`` tells bibliofabric how the ``/titres`` route pages. The
route has no page-size parameter: every call answers with up to 1000
records, and ``offset`` (a multiple of 1000) walks to the next window.
Both dialects serialize booleans as ``1``/``0`` through ``bool_param_style``:
the API rejects ``true``/``false`` with HTTP 400.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the Mir@bel API, version 1.
MIRABEL_API_BASE_URL = "https://reseau-mirabel.info/api"

#: Record count of one full ``/titres`` answer. The API documents the
#: limit ("Les réponses sont limitées à 1000 titres") and the ``offset``
#: parameter as the way to request the next window.
TITRES_WINDOW_SIZE = 1000

#: At most 200 identifiers join one id-list filter (``id=1,2,3``).
MAX_FILTER_IDS = 200

#: Dialect of ``/titres``: position paging in windows of
#: :data:`TITRES_WINDOW_SIZE`, no query, sort, or field-selection support.
MIRABEL_DIALECT = QueryDialect(
    page_size_param=None,
    max_page_size=TITRES_WINDOW_SIZE,
    default_page_size=TITRES_WINDOW_SIZE,
    offset_param="offset",
    query_param=None,
    select_param=None,
    sort_param=None,
    bool_param_style="one_zero",
)

#: Dialect of the unpaged list routes (``/acces/revue``, ``/acces/titres``,
#: ``/themes``): one answer holds the complete, uncapped list.
MIRABEL_UNPAGED_DIALECT = QueryDialect(
    page_size_param=None,
    page_param=None,
    offset_param=None,
    query_param=None,
    select_param=None,
    sort_param=None,
    bool_param_style="one_zero",
)


__all__ = [
    "MAX_FILTER_IDS",
    "MIRABEL_API_BASE_URL",
    "MIRABEL_DIALECT",
    "MIRABEL_UNPAGED_DIALECT",
    "TITRES_WINDOW_SIZE",
]
