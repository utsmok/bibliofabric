"""Pydantic filter models for the OpenStax CMS pages API.

The API filters on page-model fields. Verified working: ``slug``,
``publish_date``, ``book_state``, ``is_ap``, and ``locale``. Free text
travels as ``query=`` on the resource and lands in the ``search``
parameter. An unknown or wrongly spelled field makes the API answer HTTP
200 with a ``message`` body, which the client raises as
:class:`APIError`.
"""

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict

_StrFilter = str | Sequence[str] | None
_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class BookFilters(BaseModel):
    """Filter model for the ``/pages/?type=books.Book`` list route.

    ``book_state`` takes one of ``live``, ``coming_soon``, ``retired``,
    ``unlisted``, and ``deprecated``. ``publish_date`` takes an ISO date
    (``2022-03-09``). ``locale`` takes a locale code (``es``).
    """

    model_config = _SharedConfig

    slug: _StrFilter = None
    publish_date: _StrFilter = None
    book_state: _StrFilter = None
    is_ap: bool | None = None
    locale: _StrFilter = None


__all__ = ["BookFilters"]
