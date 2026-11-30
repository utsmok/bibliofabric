"""Pydantic filter models for the OSF Preprints API.

The API validates filter names and answers 400 for an unknown one, so these
models only carry the filters the API accepted in live probes. Date filters
accept comparison operators as bracketed sub-keys, for example
``filter[date_created][gte]=2025-01-01``. The API silently ignores
comparison values it cannot parse as dates, so the client sends them as
given.
"""

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field

_StrFilter = str | Sequence[str] | None
_BoolFilter = bool | None
_DateFilter = str | None
_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class PreprintFilters(BaseModel):
    """Filter model for the ``/preprints/`` and provider preprint routes.

    Every field here answered 200 in a live probe; the API rejects anything
    else with 400. ``subjects`` matches subject ids. Sequence values join
    with commas, booleans serialize lowercase.
    """

    model_config = _SharedConfig

    title: _StrFilter = Field(None, alias="filter[title]")
    description: _StrFilter = Field(None, alias="filter[description]")
    is_published: _BoolFilter = Field(None, alias="filter[is_published]")
    provider: _StrFilter = Field(None, alias="filter[provider]")
    reviews_state: _StrFilter = Field(None, alias="filter[reviews_state]")
    tags: _StrFilter = Field(None, alias="filter[tags]")
    subjects: _StrFilter = Field(None, alias="filter[subjects]")
    date_created: _DateFilter = Field(None, alias="filter[date_created]")
    date_created_gte: _DateFilter = Field(None, alias="filter[date_created][gte]")
    date_created_gt: _DateFilter = Field(None, alias="filter[date_created][gt]")
    date_created_lte: _DateFilter = Field(None, alias="filter[date_created][lte]")
    date_created_lt: _DateFilter = Field(None, alias="filter[date_created][lt]")
    date_modified: _DateFilter = Field(None, alias="filter[date_modified]")
    date_modified_gte: _DateFilter = Field(None, alias="filter[date_modified][gte]")
    date_modified_gt: _DateFilter = Field(None, alias="filter[date_modified][gt]")
    date_modified_lte: _DateFilter = Field(None, alias="filter[date_modified][lte]")
    date_modified_lt: _DateFilter = Field(None, alias="filter[date_modified][lt]")
    date_published: _DateFilter = Field(None, alias="filter[date_published]")
    date_published_gte: _DateFilter = Field(None, alias="filter[date_published][gte]")
    date_published_gt: _DateFilter = Field(None, alias="filter[date_published][gt]")
    date_published_lte: _DateFilter = Field(None, alias="filter[date_published][lte]")
    date_published_lt: _DateFilter = Field(None, alias="filter[date_published][lt]")
    original_publication_date: _DateFilter = Field(
        None, alias="filter[original_publication_date]"
    )
    original_publication_date_gte: _DateFilter = Field(
        None, alias="filter[original_publication_date][gte]"
    )
    original_publication_date_gt: _DateFilter = Field(
        None, alias="filter[original_publication_date][gt]"
    )
    original_publication_date_lte: _DateFilter = Field(
        None, alias="filter[original_publication_date][lte]"
    )
    original_publication_date_lt: _DateFilter = Field(
        None, alias="filter[original_publication_date][lt]"
    )


class ProviderFilters(BaseModel):
    """Filter model for the ``/providers/preprints/`` list route.

    The API rejects unknown filters on this route too; ``name`` matched
    exactly in a live probe (``osf`` does not match ``Open Science
    Framework``).
    """

    model_config = _SharedConfig

    name: _StrFilter = Field(None, alias="filter[name]")


__all__ = ["PreprintFilters", "ProviderFilters"]
