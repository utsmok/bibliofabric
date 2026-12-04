"""Typed filter models for the GTR-3 API.

The API reads facet filters as repeated query parameters (`funder=BBSRC&funder=EPSRC`
means "BBSRC OR EPSRC"); the resource base serializes every list criterion as
repeated parameters. A comma-joined single value would read as one literal
value upstream.
"""

from pydantic import BaseModel, ConfigDict, Field


class V3AwardFilters(BaseModel):
    """Filters for an award search.

    ``status`` accepts ``Active`` and ``Closed``; ``amount`` accepts
    ``lt100k``, ``100k-1m``, ``1m-10m``, and ``gte10m``; ``region`` accepts
    the UK ITL1 names the API documents (``South East``, ``Scotland``, ...).
    ``category`` and ``funder`` are open value sets; the response facets list
    the values available for the active query. ``person`` and ``organisation``
    take one GTR id each. Within one criterion the values OR; separate
    criteria combine with AND.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    status: list[str] | None = None
    amount: list[str] | None = None
    region: list[str] | None = None
    category: list[str] | None = None
    funder: list[str] | None = None
    year: list[int] | None = None
    person: str | None = None
    organisation: str | None = None


class V3OrganisationFilters(BaseModel):
    """Filters for an organisation search: the lead organisation UK region."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    region: list[str] | None = None


class V3OutcomeFilters(BaseModel):
    """Filters for an outcome search.

    ``outcome_type`` accepts the outcome type codes the API documents
    (``publication``, ``keyFinding``, ...); ``pub_type`` is an open value
    set; ``year`` takes project start years. Within one criterion the values
    OR; separate criteria combine with AND.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    outcome_type: list[str] | None = Field(None, alias="outcometype")
    funder: list[str] | None = None
    pub_type: list[str] | None = Field(None, alias="pubtype")
    year: list[int] | None = None


__all__ = ["V3AwardFilters", "V3OrganisationFilters", "V3OutcomeFilters"]
