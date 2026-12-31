"""Dataverse query dialect constants and search vocabulary."""

import re
from collections.abc import Sequence

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import QueryDialect

#: Base URL of the Dataverse native API of the Harvard installation. The
#: same API serves every Dataverse installation, so the base URL is a
#: setting (``DATAVERSE_BASE_URL``).
DATAVERSE_BASE_URL = "https://dataverse.harvard.edu/api/v1/"

#: Header that carries the API token. Write routes and private data need
#: it; public reads work without it.
DATAVERSE_KEY_HEADER = "X-Dataverse-key"

#: Largest ``per_page`` the search API accepts; larger values answer
#: HTTP 400 ``max limit is 1000``.
DATAVERSE_MAX_PAGE_SIZE = 1000

#: Default ``per_page`` of the search API.
DATAVERSE_DEFAULT_PAGE_SIZE = 10

#: Sort fields the search API accepts. ``score`` orders by relevance and
#: is the default when ``sort`` is absent.
SEARCH_SORT_FIELDS = frozenset({"name", "date", "score"})

#: Object types the ``type`` parameter of the search API accepts.
SEARCH_TYPES = frozenset({"dataverse", "dataset", "file"})

#: Orders the search API accepts.
SEARCH_ORDERS = frozenset({"asc", "desc"})

#: Order criteria of the ``files`` route of a dataset version. The values
#: are case sensitive upstream.
FILE_ORDER_CRITERIA = frozenset(
    {"NameAZ", "NameZA", "Newest", "Oldest", "Size", "Type"}
)

#: Access statuses the ``accessStatus`` filter of the files route accepts.
FILE_ACCESS_STATUSES = frozenset(
    {
        "Public",
        "Restricted",
        "EmbargoedThenRestricted",
        "EmbargoedThenPublic",
        "RetentionPeriodExpired",
    }
)

#: Version specifiers the dataset version routes accept, besides numeric
#: versions such as ``1.0``. ``:latest`` prefers the draft over the newest
#: published version; ``:latest-published`` never answers the draft.
VERSION_SPECIFIERS = frozenset({":latest", ":draft", ":latest-published"})

#: Query dialect of the search API: paging travels in ``start`` (a
#: zero-based offset) and ``per_page``. Sorting splits into ``sort`` and
#: ``order``, so :meth:`DataverseResource._format_sort` builds the pair.
DATAVERSE_DIALECT = QueryDialect(
    page_size_param="per_page",
    max_page_size=DATAVERSE_MAX_PAGE_SIZE,
    default_page_size=DATAVERSE_DEFAULT_PAGE_SIZE,
    iterate_page_size=500,
    count_page_size=1,
    page_param=None,
    page_start=0,
    offset_param="start",
    sort_param="sort",
    query_param="q",
    select_param=None,
)

#: Query dialect of the routes that page with ``limit``/``offset`` (the
#: versions of one dataset and the files of one dataset version).
DATAVERSE_LIMIT_OFFSET_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=DATAVERSE_MAX_PAGE_SIZE,
    default_page_size=10,
    iterate_page_size=500,
    count_page_size=1,
    page_param=None,
    page_start=0,
    offset_param="offset",
    sort_param=None,
    query_param=None,
    select_param=None,
)

_MONTH = re.compile(r"^\d{4}-\d{2}$")
_METRIC_NAME = re.compile(r"^[A-Za-z]+(/[A-Za-z]+)*$")
_METRIC_SUFFIXES = frozenset({"monthly", "toMonth", "pastDays"})


def validate_month(value: str) -> str:
    """Return a ``YYYY-MM`` month for the metrics ``toMonth`` routes.

    Raises:
        ConfigurationError: the value is not in ``YYYY-MM`` form.
    """
    text = value.strip()
    if not _MONTH.match(text):
        raise ConfigurationError(
            f"{value!r} is not a month in YYYY-MM form (for example 2024-06)."
        )
    return text


def validate_metric_name(value: str) -> str:
    """Return a metrics path name such as ``datasets`` or ``datasets/bySubject``.

    The generated ``toMonth``, ``pastDays``, and ``monthly`` suffixes are
    not part of the name; pass them through the dedicated arguments of
    :meth:`MetricsResource.get`.

    Raises:
        ConfigurationError: the value is empty, carries segments beyond
            plain words, or ends with one of the generated suffixes.
            Leading and trailing slashes are stripped, not rejected.
    """
    text = value.strip().strip("/")
    if (
        not text
        or not _METRIC_NAME.match(text)
        or (text.rsplit("/", 1)[-1] in _METRIC_SUFFIXES)
    ):
        raise ConfigurationError(
            f"{value!r} is not a Dataverse metric name such as 'datasets' "
            "or 'datasets/bySubject'."
        )
    return text


def parse_search_sort(sort: str | Sequence[str]) -> dict[str, str]:
    """Turn one ``sort`` value into the wire ``sort``/``order`` pair.

    ``sort`` reads ``"field"`` or ``"field:asc|desc"``. The fields are
    ``name``, ``date``, and ``score``. A bare ``date`` omits ``order``,
    which the API treats as descending; a bare ``score`` and a bare
    ``name`` also omit it.

    Raises:
        ConfigurationError: the field or the order is unknown.
    """
    wanted = sort if isinstance(sort, str) else ",".join(sort)
    field, _, order = wanted.partition(":")
    if field not in SEARCH_SORT_FIELDS:
        raise ConfigurationError(
            f"sort must be one of {sorted(SEARCH_SORT_FIELDS)}, got {field!r}."
        )
    if order and order not in SEARCH_ORDERS:
        raise ConfigurationError(
            f"order must be one of {sorted(SEARCH_ORDERS)}, got {order!r}."
        )
    params = {"sort": field}
    if order:
        params["order"] = order
    return params


def validate_exporter(value: str) -> str:
    """Return one exporter name for ``/datasets/export``.

    The exporters vary per installation, so the client does not keep a
    list; ``/info/exportFormats`` (:meth:`InfoResource.export_formats`)
    answers the names of the installation. The validation only rejects
    values that cannot name a route.

    Raises:
        ConfigurationError: the value is empty or carries a ``/``.
    """
    wanted = value.strip()
    if not wanted or "/" in wanted:
        raise ConfigurationError(f"{value!r} is not a Dataverse exporter name.")
    return wanted


__all__ = [
    "DATAVERSE_BASE_URL",
    "DATAVERSE_DEFAULT_PAGE_SIZE",
    "DATAVERSE_DIALECT",
    "DATAVERSE_KEY_HEADER",
    "DATAVERSE_LIMIT_OFFSET_DIALECT",
    "DATAVERSE_MAX_PAGE_SIZE",
    "FILE_ACCESS_STATUSES",
    "FILE_ORDER_CRITERIA",
    "SEARCH_ORDERS",
    "SEARCH_SORT_FIELDS",
    "SEARCH_TYPES",
    "VERSION_SPECIFIERS",
    "parse_search_sort",
    "validate_exporter",
    "validate_metric_name",
    "validate_month",
]
