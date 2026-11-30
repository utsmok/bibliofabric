"""Pydantic filter models for the RAiD Federation API.

Every field maps to one query parameter of the ``/raid/`` route. The API
accepts at most one identifier filter per request and rejects any query
parameter it does not list with a 400 answer, so the resource base counts
the identifier filters before sending.
"""

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric.exceptions import ConfigurationError

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)

#: Query parameters that count as the one allowed identifier filter.
IDENTIFIER_FILTERS = frozenset(
    {
        "raid",
        "orcid",
        "ror",
        "doi",
        "relatedRaid",
        "geonames",
        "openstreetmap",
        "webarchive",
        "isni",
        "isbn",
        "ark",
        "rrid",
    }
)


class RaidFilters(BaseModel):
    """Filter model for the ``/raid/`` route.

    Identifier values accept the flexible forms upstream: the API
    normalises bare ids, hyphenated ids, and URLs to the canonical form it
    stores, and answers a malformed identifier with an empty result
    instead of an error. Setting more than one identifier field raises
    :class:`bibliofabric.exceptions.ConfigurationError` before a request
    is sent, because the API answers such a request with 400. ``q``
    (keyword search), ``updated_since``, and ``created_since`` are not
    filter fields; pass them as the ``query``, ``updated_since``, and
    ``created_since`` arguments of the search methods.

    The upstream aliases ``contributor`` (for ``orcid``), ``organisation``
    (for ``ror``), and ``relatedObject`` (for ``doi``) are not model
    fields; pass them through ``params=`` when a raw alias is wanted.
    """

    model_config = _SharedConfig

    raid: str | None = None
    orcid: str | None = None
    ror: str | None = None
    doi: str | None = None
    related_raid: str | None = Field(None, alias="relatedRaid")
    geonames: str | None = None
    openstreetmap: str | None = None
    webarchive: str | None = None
    isni: str | None = None
    isbn: str | None = None
    ark: str | None = None
    rrid: str | None = None


def raid_filter_params(
    filters: BaseModel | Mapping[str, Any] | None,
) -> dict[str, str]:
    """Serialize RAiD filters into query parameters, one identifier filter at most.

    A pydantic model dumps excluding ``None`` fields and using aliases; a
    plain mapping skips ``None`` entries.

    Raises:
        ConfigurationError: More than one identifier filter is set.
    """
    if filters is None:
        return {}
    if isinstance(filters, BaseModel):
        dumped = filters.model_dump(exclude_none=True, by_alias=True)
    else:
        dumped = {key: value for key, value in filters.items() if value is not None}
    params = {key: str(value) for key, value in dumped.items()}
    if len(IDENTIFIER_FILTERS & params.keys()) > 1:
        raise ConfigurationError(
            "The RAiD API accepts at most one identifier filter per request "
            f"(q, updatedSince, and createdSince are exempt); got "
            f"{sorted(IDENTIFIER_FILTERS & params.keys())}."
        )
    return params


__all__ = ["IDENTIFIER_FILTERS", "RaidFilters", "raid_filter_params"]
