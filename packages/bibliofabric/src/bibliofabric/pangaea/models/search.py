"""Pydantic model of one hit of the PANGAEA search index."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr


class PangaeaSearchHit(BaseModel):
    """One dataset as the search index lists it.

    ``id`` is the PANGAEA number and ``score`` the relevance. The index also
    holds records that are not yet published; ``status`` then names the
    editorial state (``in review``, ``validated``, ``questionable``) instead
    of ``published``, and ``doi`` is ``None``. ``moratorium_until`` is the
    day a moratorium ends; the DOI landing does not state it.

    The citation, the extent, and the technical entries come from the
    ``xml-thumb`` document of the hit; the lists (``authors``, ``locations``,
    ``oai_sets``, ``tech_keywords``) and the date-time extent come from the
    denormalized fields of the index. ``technical_info`` keeps every entry
    of the thumbnail.
    """

    id: int
    score: float | None = None
    uri: SafeStr | None = Field(default=None, alias="URI")
    title: SafeStr | None = None
    authors: SafeList[SafeStr] = Field(default_factory=list, alias="agg-author")
    author_line: SafeStr | None = None
    year: int | None = None
    dataset_type: SafeStr | None = None
    landing_page: SafeStr | None = None
    published: datetime | None = None
    abstract: SafeStr | None = None
    status: SafeStr | None = None
    status_num: int | None = None
    doi_registry_status: SafeStr | None = None
    doi_registration_date: datetime | None = None
    login_option: SafeStr | None = None
    login_option_num: int | None = None
    moratorium_until: date | None = None
    hierarchy_level: SafeStr | None = None
    collection_type: SafeStr | None = None
    children: SafeList[int] = Field(default_factory=list)
    mime_type: SafeStr | None = None
    file_stem: SafeStr | None = None
    size_value: float | None = None
    size_unit: SafeStr | None = None
    data_points: int | None = Field(default=None, alias="nDataPoints")
    west: float | None = None
    east: float | None = None
    south: float | None = None
    north: float | None = None
    min_date_time: datetime | None = Field(default=None, alias="minDateTime")
    max_date_time: datetime | None = Field(default=None, alias="maxDateTime")
    last_modified: datetime | None = None
    main_topic: SafeList[SafeStr] = Field(default_factory=list, alias="agg-mainTopic")
    locations: SafeList[SafeStr] = Field(default_factory=list, alias="agg-location")
    project: SafeList[SafeStr] = Field(default_factory=list, alias="agg-project")
    oai_sets: SafeList[SafeStr] = Field(default_factory=list, alias="oaiSet")
    tech_keywords: SafeList[SafeStr] = Field(default_factory=list, alias="techKeyword")
    technical_info: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def doi(self) -> str | None:
        """The DOI of the dataset, or ``None`` while none is registered."""
        if self.uri and self.uri.startswith("https://doi.org/"):
            return self.uri.removeprefix("https://doi.org/")
        return None

    @property
    def is_published(self) -> bool:
        """``True`` when the record is published; ``None`` when no status came."""
        return self.status == "published"

    @property
    def is_series(self) -> bool:
        """``True`` for a publication series; ``children`` names its members."""
        return self.dataset_type == "dataset publication series"

    @property
    def is_restricted(self) -> bool:
        """``True`` when a download needs a login (moratorium or signup)."""
        return self.login_option in {"access rights needed", "signup required"}


__all__ = ["PangaeaSearchHit"]
