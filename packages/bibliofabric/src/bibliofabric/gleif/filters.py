"""Pydantic filter models for the GLEIF API.

Each field maps to one ``filter[<key>]`` parameter. The keys follow the
field names of the ``fields`` endpoint; an unknown key comes back as a 400
answer, because the API rejects every parameter it does not know. Every
model allows extra fields, so filters added upstream stay usable before
they land here.

Values serialize through the core ``serialize_filter_params``: a sequence
joins with commas, which the API reads as OR. The operator syntax of the
search engine is value syntax (``!value`` negates, ``a..b`` is a range,
``>x`` and ``<=x`` compare), so pass it as part of the string.
"""

from collections.abc import Sequence
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

_StrFilter = str | Sequence[str] | None
_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)

#: The ``field`` values the completion routes accept.
SearchField = Literal["fulltext", "entity.legalName", "owns", "ownedBy"]


class LeiRecordFilters(BaseModel):
    """Filter model for the ``/lei-records`` route.

    ``lei`` takes one LEI or a sequence of LEIs (comma-joined OR, up to
    roughly 100 per request). ``owns`` and ``owned_by`` take the LEI whose
    parents or children the query returns.
    """

    model_config = _SharedConfig

    lei: _StrFilter = None
    bic: _StrFilter = None
    isin: _StrFilter = None
    fulltext: _StrFilter = None
    legal_name: _StrFilter = Field(None, alias="entity.legalName")
    country: _StrFilter = Field(None, alias="entity.legalAddress.country")
    category: _StrFilter = Field(None, alias="entity.category")
    jurisdiction: _StrFilter = Field(None, alias="entity.jurisdiction")
    registration_status: _StrFilter = Field(None, alias="registration.status")
    managing_lou: _StrFilter = Field(None, alias="registration.managingLou")
    expiration_date: _StrFilter = Field(None, alias="entity.expiration.date")
    owns: _StrFilter = None
    owned_by: _StrFilter = Field(None, alias="ownedBy")


class FieldModificationFilters(BaseModel):
    """Filter model for the ``field-modifications`` routes."""

    model_config = _SharedConfig

    modification_type: _StrFilter = Field(None, alias="modificationType")
    record_type: _StrFilter = Field(None, alias="recordType")
    field: _StrFilter = None
    date: _StrFilter = None


class CompletionFilters(BaseModel):
    """Filter model for the ``fuzzycompletions`` and ``autocompletions`` routes.

    ``field`` is required and chooses the searchable field; the search term
    travels in the ``query=`` argument of ``search()``. The routes differ
    per field: ``autocompletions`` rejects ``entity.legalName`` with a 400
    answer, so use ``fulltext`` there; ``fuzzycompletions`` accepts
    ``entity.legalName``.
    """

    model_config = _SharedConfig

    field: SearchField


__all__ = [
    "CompletionFilters",
    "FieldModificationFilters",
    "LeiRecordFilters",
    "SearchField",
]
