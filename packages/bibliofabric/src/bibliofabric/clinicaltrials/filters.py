"""Pydantic filter models for the ClinicalTrials.gov studies endpoint.

Every field maps to one query parameter of ``GET /studies`` through its
alias, so a filter model dumps straight into parameters named
``query.cond``, ``filter.advanced``, and so on. Query strings use the Essie
expression syntax upstream; a sequence value joins with commas, which the
API reads as an OR list. The free-text ``query=`` argument of the search
methods carries the ``query.term`` parameter, so it is not repeated here.

The API rejects unknown parameters with HTTP 400, and this model allows
extra fields so filters added upstream stay usable before they land here.
"""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric.filters import StrFilter

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class StudyFilters(BaseModel):
    """Query and filter parameters of ``GET /studies``.

    ``filter.*`` and ``postFilter.*`` parameters have the same effect
    upstream (neither affects ranking); both exist so callers can pass
    through the parameters of a website search request unchanged.
    ``geoDecay`` only applies together with ``filter.geo``.
    """

    model_config = _SharedConfig

    query_cond: StrFilter = Field(None, alias="query.cond")
    query_locn: StrFilter = Field(None, alias="query.locn")
    query_titles: StrFilter = Field(None, alias="query.titles")
    query_intr: StrFilter = Field(None, alias="query.intr")
    query_outc: StrFilter = Field(None, alias="query.outc")
    query_spons: StrFilter = Field(None, alias="query.spons")
    query_lead: StrFilter = Field(None, alias="query.lead")
    query_id: StrFilter = Field(None, alias="query.id")
    query_patient: StrFilter = Field(None, alias="query.patient")

    filter_overall_status: StrFilter = Field(None, alias="filter.overallStatus")
    filter_geo: StrFilter = Field(None, alias="filter.geo")
    filter_ids: StrFilter = Field(None, alias="filter.ids")
    filter_advanced: StrFilter = Field(None, alias="filter.advanced")
    filter_synonyms: StrFilter = Field(None, alias="filter.synonyms")

    post_filter_overall_status: StrFilter = Field(
        None, alias="postFilter.overallStatus"
    )
    post_filter_geo: StrFilter = Field(None, alias="postFilter.geo")
    post_filter_ids: StrFilter = Field(None, alias="postFilter.ids")
    post_filter_advanced: StrFilter = Field(None, alias="postFilter.advanced")
    post_filter_synonyms: StrFilter = Field(None, alias="postFilter.synonyms")

    agg_filters: StrFilter = Field(None, alias="aggFilters")
    geo_decay: StrFilter = Field(None, alias="geoDecay")


__all__ = ["StudyFilters"]
