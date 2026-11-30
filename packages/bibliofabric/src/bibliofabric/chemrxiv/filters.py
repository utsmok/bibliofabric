"""Filter model and value checks for the ``/items`` search route."""

import re
from collections.abc import Sequence
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from bibliofabric.exceptions import ConfigurationError

from .dialect import search_date

#: Shape of one category or subject id: 24 hexadecimal characters. The API
#: validates the length and rejects anything else with HTTP 400 ("length
#: must be 24 characters long").
_ID_SHAPE = re.compile(r"^[0-9a-fA-F]{24}$")


def _id(value: str, name: str) -> str:
    """Return one id, or raise for a value without the 24-hex shape."""
    wanted = str(value).strip()
    if not _ID_SHAPE.match(wanted):
        raise ConfigurationError(
            f"{name} entries are 24-character hexadecimal ids, got {value!r}."
        )
    return wanted


def _ids(values: Sequence[str] | None, name: str) -> list[str] | None:
    """Return the validated id list, or ``None`` when nothing was passed."""
    if values is None:
        return None
    return [_id(value, name) for value in values]


class ItemFilters(BaseModel):
    """Filters of the ``/items`` search route.

    Dates accept ``date`` and ``datetime`` objects and strings in
    ``YYYY-MM-DD`` or ``YYYY-MM-DDTHH:MM:SSZ`` form. Ids are the 24-character
    hexadecimal ids of the ``/categories``, ``/subjects``, and ``/licenses``
    routes.
    """

    author: str | None = None
    search_date_from: date | datetime | str | None = None
    search_date_to: date | datetime | str | None = None
    search_license: str | None = None
    category_ids: Sequence[str] | None = None
    subject_ids: Sequence[str] | None = None

    model_config = ConfigDict(extra="forbid")


def item_filter_params(filters: ItemFilters) -> dict[str, object]:
    """Return the query parameters of an :class:`ItemFilters` instance."""
    params: dict[str, object] = {}
    if filters.author:
        params["author"] = filters.author
    if filters.search_date_from is not None:
        params["searchDateFrom"] = search_date(filters.search_date_from)
    if filters.search_date_to is not None:
        params["searchDateTo"] = search_date(filters.search_date_to)
    if filters.search_license:
        params["searchLicense"] = filters.search_license
    category_ids = _ids(filters.category_ids, "category_ids")
    if category_ids:
        params["categoryIds"] = category_ids
    subject_ids = _ids(filters.subject_ids, "subject_ids")
    if subject_ids:
        params["subjectIds"] = subject_ids
    return params


__all__ = ["ItemFilters", "item_filter_params"]
