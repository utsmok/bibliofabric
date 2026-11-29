"""Filter criteria for the Semantic Scholar paper-search routes.

Every criterion becomes its own query parameter under its wire name
(``year=2020-2023``, ``minCitationCount=50``). Fields use snake_case and
carry the wire name as an alias, so dumping with ``by_alias=True`` (what
the framework does) sends the API's names. Multi-value criteria are
comma-joined strings, as the API expects them
(``fieldsOfStudy=Physics,Computer Science``). Unknown extra keys pass
through, so new API filters stay usable without a package release.
"""

from pydantic import BaseModel, ConfigDict, Field


class PaperSearchFilters(BaseModel):
    """Filters accepted by ``/paper/search``, ``/paper/search/bulk``, and
    ``/paper/search/match``.

    String criteria take the API's own comma-joined syntax (for example
    ``year="2020-2023"``, ``venue="Nature,Science"``,
    ``publication_date_or_year="2020-06:2021"``). ``open_access_pdf`` is a
    flag the API documents without a value; pass ``""`` to restrict the
    results to papers with a public PDF.
    """

    year: str | None = None
    venue: str | None = None
    fields_of_study: str | None = Field(default=None, alias="fieldsOfStudy")
    publication_types: str | None = Field(default=None, alias="publicationTypes")
    open_access_pdf: str | None = Field(default=None, alias="openAccessPdf")
    min_citation_count: int | None = Field(default=None, alias="minCitationCount")
    publication_date_or_year: str | None = Field(
        default=None, alias="publicationDateOrYear"
    )

    model_config = ConfigDict(extra="allow", populate_by_name=True)


__all__ = ["PaperSearchFilters"]
