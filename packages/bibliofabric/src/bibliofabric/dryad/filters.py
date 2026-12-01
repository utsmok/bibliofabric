"""Filter models for the Dryad dataset routes.

The browse route (``GET /datasets``) and the search route (``GET /search``)
take different query parameters. Both models dump to query parameters under
their camelCase wire names and skip unset fields.
"""

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class DryadBrowseFilters(BaseModel):
    """Filters of the ``GET /datasets`` browse route."""

    model_config = ConfigDict(populate_by_name=True)

    publication_issn: str | None = Field(
        default=None,
        validation_alias=AliasChoices("publicationISSN", "publication_issn"),
        serialization_alias="publicationISSN",
    )
    """ISSN of a journal associated with the datasets."""
    publication_name: str | None = Field(
        default=None,
        validation_alias=AliasChoices("publicationName", "publication_name"),
        serialization_alias="publicationName",
    )
    """Journal name associated with the datasets."""
    manuscript_number: str | None = Field(
        default=None,
        validation_alias=AliasChoices("manuscriptNumber", "manuscript_number"),
        serialization_alias="manuscriptNumber",
    )
    """Manuscript number associated with the datasets."""
    curation_status: str | None = Field(
        default=None,
        validation_alias=AliasChoices("curationStatus", "curation_status"),
        serialization_alias="curationStatus",
    )
    """Curation status filter, for example ``Published``."""


class DryadSearchFilters(BaseModel):
    """Filters of the ``GET /search`` route.

    ``published_since`` and friends accept a date (``2020-01-31``) or a
    full timestamp. The ROR identifier filters (``affiliation``, ``facility``,
    ``funder``, ``org``) take the full ``https://ror.org/...`` spelling.
    """

    model_config = ConfigDict(populate_by_name=True)

    subject: str | None = None
    """Subject keyword."""
    orcid: str | None = None
    """Author ORCID; several are space-separated."""
    author: str | None = None
    """Author name."""
    affiliation: str | None = None
    """ROR identifier of an author affiliation."""
    facility: str | None = None
    """ROR identifier of the research facility."""
    funder: str | None = None
    """ROR identifier of a funder."""
    org: str | None = None
    """ROR identifier of a funder, affiliation, or facility."""
    tenant: str | None = None
    """Abbreviation of a Dryad partner organization."""
    award: str | None = None
    """Award or grant number."""
    publication_issn: str | None = Field(
        default=None,
        validation_alias=AliasChoices("publicationISSN", "publication_issn"),
        serialization_alias="publicationISSN",
    )
    """Journal ISSN."""
    related_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("relatedId", "related_id"),
        serialization_alias="relatedId",
    )
    """Related work id, such as a manuscript number or PubMed id."""
    published_since: str | None = Field(
        default=None,
        validation_alias=AliasChoices("publishedSince", "published_since"),
        serialization_alias="publishedSince",
    )
    """Publication date or timestamp lower bound."""
    published_before: str | None = Field(
        default=None,
        validation_alias=AliasChoices("publishedBefore", "published_before"),
        serialization_alias="publishedBefore",
    )
    """Publication date or timestamp upper bound."""
    related_work_identifier: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "relatedWorkIdentifier", "related_work_identifier"
        ),
        serialization_alias="relatedWorkIdentifier",
    )
    """DOI or URL linking a related work; ``*`` wildcard allowed at the start."""
    related_work_relationship: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "relatedWorkRelationship", "related_work_relationship"
        ),
        serialization_alias="relatedWorkRelationship",
    )
    """Type of the related-work relationship."""
    modified_since: str | None = Field(
        default=None,
        validation_alias=AliasChoices("modifiedSince", "modified_since"),
        serialization_alias="modifiedSince",
    )
    """Last-modification lower bound."""
    modified_before: str | None = Field(
        default=None,
        validation_alias=AliasChoices("modifiedBefore", "modified_before"),
        serialization_alias="modifiedBefore",
    )
    """Last-modification upper bound."""


__all__ = ["DryadBrowseFilters", "DryadSearchFilters"]
