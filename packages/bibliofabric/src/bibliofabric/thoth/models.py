"""Pydantic models for Thoth open-book GraphQL responses."""

from pydantic import BaseModel, ConfigDict, Field


class _ThothModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class ThothPublisher(_ThothModel):
    """A Thoth publisher record."""

    publisher_id: str | None = Field(default=None, alias="publisherId")
    publisher_name: str | None = Field(default=None, alias="publisherName")
    publisher_shortname: str | None = Field(default=None, alias="publisherShortname")
    publisher_url: str | None = Field(default=None, alias="publisherUrl")


class ThothImprint(_ThothModel):
    """An imprint attached to a Thoth work."""

    imprint_id: str | None = Field(default=None, alias="imprintId")
    imprint_name: str | None = Field(default=None, alias="imprintName")
    imprint_url: str | None = Field(default=None, alias="imprintUrl")
    publisher: ThothPublisher | None = None


class ThothPublication(_ThothModel):
    """One format manifestation (PDF, paperback, EPUB, ...) of a Thoth work."""

    publication_id: str | None = Field(default=None, alias="publicationId")
    publication_type: str | None = Field(default=None, alias="publicationType")
    isbn: str | None = None


class ThothContribution(_ThothModel):
    """One contributor credit (author, editor, translator, ...) on a Thoth work."""

    full_name: str | None = Field(default=None, alias="fullName")
    contribution_type: str | None = Field(default=None, alias="contributionType")


class ThothWork(_ThothModel):
    """A Thoth work (book, monograph, edited volume, or chapter)."""

    work_id: str | None = Field(default=None, alias="workId")
    full_title: str | None = Field(default=None, alias="fullTitle")
    doi: str | None = None
    publication_date: str | None = Field(default=None, alias="publicationDate")
    work_status: str | None = Field(default=None, alias="workStatus")
    work_type: str | None = Field(default=None, alias="workType")
    license: str | None = None
    imprint: ThothImprint | None = None
    publications: list[ThothPublication] = Field(default_factory=list)
    contributions: list[ThothContribution] = Field(default_factory=list)


__all__ = [
    "ThothContribution",
    "ThothImprint",
    "ThothPublication",
    "ThothPublisher",
    "ThothWork",
]
