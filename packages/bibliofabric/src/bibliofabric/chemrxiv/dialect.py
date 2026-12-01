"""Constants and helpers of the ChemRxiv API (``chemrxiv.org``)."""

from datetime import UTC, date, datetime

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import QueryDialect

#: Base URL of the public API. This is the ChemRxiv Open Engage API, which
#: served until ChemRxiv moved to Wiley Research Exchange Preprints on
#: 2026-01-21; see ``docs/chemrxiv/upstream-quirks.md``.
CHEMRXIV_API_BASE_URL = "https://chemrxiv.org/engage/chemrxiv/public-api/v1"

#: The OAI-PMH 2.0 endpoint on the same host as the JSON API.
CHEMRXIV_OAI_ENDPOINT = f"{CHEMRXIV_API_BASE_URL}/oai"

#: ``limit`` above this value answers HTTP 400 ("must be less than or equal
#: to 50"); the dialect caps the parameter so the request never goes out.
CHEMRXIV_MAX_PAGE_SIZE = 50

#: Records per page when ``limit`` is missing.
CHEMRXIV_DEFAULT_PAGE_SIZE = 10

#: Records per page ``iterate()`` requests. The API caps ``limit`` at 50, so
#: asking for more would only invite the cap.
CHEMRXIV_ITERATE_PAGE_SIZE = 50

#: Search fields the ``sort`` parameter accepts, with their wire spellings.
SORT_FIELDS = frozenset(
    {
        "PUBLISHED_DATE",
        "VIEWS_COUNT",
        "CITATION_COUNT",
        "READ_COUNT",
        "RELEVANT",
    }
)

#: Directions the ``sort`` parameter accepts.
SORT_DIRECTIONS = frozenset({"ASC", "DESC"})

#: Every wire token ``sort`` accepts.
_SORT_TOKENS = frozenset(
    f"{field}_{direction}" for field in SORT_FIELDS for direction in SORT_DIRECTIONS
)

#: Shared dialect of the paged routes. ``skip``/``limit`` offset paging; the
#: free-text parameter is ``term``; there is no cursor and no field selection.
CHEMRXIV_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=CHEMRXIV_MAX_PAGE_SIZE,
    default_page_size=CHEMRXIV_DEFAULT_PAGE_SIZE,
    iterate_page_size=CHEMRXIV_ITERATE_PAGE_SIZE,
    count_page_size=1,
    offset_param="skip",
    sort_param="sort",
    query_param="term",
    select_param=None,
)

#: Dialect of the listing routes (``/categories``, ``/subjects``,
#: ``/licenses``). They answer one unpaged JSON list and ignore paging
#: parameters, so no page size and no offset go out.
CHEMRXIV_LIST_DIALECT = QueryDialect(
    page_size_param=None,
    offset_param=None,
    sort_param=None,
    query_param=None,
    select_param=None,
)


def sort_token(sort: str) -> str:
    """Return the wire token of a ``sort`` value.

    Accepts the wire token itself (``PUBLISHED_DATE_DESC``) and the
    ``field:direction`` spelling in any capitalization
    (``published_date:desc``). Anything else raises
    :class:`ConfigurationError`.
    """
    value = sort.strip()
    if value.upper() in _SORT_TOKENS:
        return value.upper()
    field, separator, direction = value.partition(":")
    if separator and field.strip().upper() in SORT_FIELDS:
        wanted = f"{field.strip().upper()}_{direction.strip().upper()}"
        if wanted in _SORT_TOKENS:
            return wanted
    raise ConfigurationError(
        "sort must name one of the fields "
        f"{sorted(SORT_FIELDS)} with an optional :asc or :desc suffix, "
        f"got {sort!r}."
    )


def search_date(value: date | datetime | str) -> str:
    """Format one bound of ``searchDateFrom``/``searchDateTo``.

    Accepts ``date`` and ``datetime`` objects (formatted as
    ``YYYY-MM-DD`` and ``YYYY-MM-DDTHH:MM:SSZ``) and strings in those two
    shapes. Anything else raises :class:`ConfigurationError`.
    """
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(UTC)
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(value, date):
        return value.isoformat()
    text = value.strip()
    for shape in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            datetime.strptime(text, shape)
            return text
        except ValueError:
            continue
    raise ConfigurationError(
        f"search dates must be YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ, got {value!r}."
    )


__all__ = [
    "CHEMRXIV_API_BASE_URL",
    "CHEMRXIV_DEFAULT_PAGE_SIZE",
    "CHEMRXIV_DIALECT",
    "CHEMRXIV_ITERATE_PAGE_SIZE",
    "CHEMRXIV_LIST_DIALECT",
    "CHEMRXIV_MAX_PAGE_SIZE",
    "CHEMRXIV_OAI_ENDPOINT",
    "SORT_DIRECTIONS",
    "SORT_FIELDS",
    "search_date",
    "sort_token",
]
