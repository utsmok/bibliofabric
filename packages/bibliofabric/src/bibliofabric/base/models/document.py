"""Pydantic models for the records the BASE HTTP interface returns."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Document(BaseModel):
    """One BASE document record (a ``<doc>`` element of a search answer).

    Field names follow the Dublin Core fields of the BASE index without the
    ``dc`` prefix; the wire name is the pydantic alias. All fields are
    optional because the answer carries only the fields of the record, and
    ``fields=`` can narrow the answer further. ``dcoa`` keeps its wire
    values: 0 is closed access, 1 is open access, 2 is unknown.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = Field(None, alias="dcdocid")
    collection: str | None = Field(None, alias="dccollection")
    provider: str | None = Field(None, alias="dcprovider")
    title: str | None = Field(None, alias="dctitle")
    creator: list[str] | None = Field(None, alias="dccreator")
    person: list[str] | None = Field(None, alias="dcperson")
    author_ids: list[str] | None = Field(None, alias="dcauthorid")
    orcids: list[str] | None = Field(None, alias="dcorcid")
    subject: list[str] | None = Field(None, alias="dcsubject")
    description: str | None = Field(None, alias="dcdescription")
    publisher: list[str] | None = Field(None, alias="dcpublisher")
    contributor: list[str] | None = Field(None, alias="dccontributor")
    date: str | None = Field(None, alias="dcdate")
    year: int | None = Field(None, alias="dcyear")
    doi: list[str] | None = Field(None, alias="dcdoi")
    identifier: list[str] | None = Field(None, alias="dcidentifier")
    link: str | None = Field(None, alias="dclink")
    language: list[str] | None = Field(None, alias="dclanguage")
    lang: list[str] | None = Field(None, alias="dclang")
    formats: list[str] | None = Field(None, alias="dcformat")
    types: list[str] | None = Field(None, alias="dctype")
    type_codes: list[str] | None = Field(None, alias="dctypenorm")
    rights: str | None = Field(None, alias="dcrights")
    rights_norm: list[str] | None = Field(None, alias="dcrightsnorm")
    source: str | None = Field(None, alias="dcsource")
    coverage: str | None = Field(None, alias="dccoverage")
    content_type: list[str] | None = Field(None, alias="dccontenttype")
    continent: str | None = Field(None, alias="dccontinent")
    country: str | None = Field(None, alias="dccountry")
    class_codes: list[str] | None = Field(None, alias="dcclasscode")
    auto_class_codes: list[str] | None = Field(None, alias="dcautoclasscode")
    dewey_full: list[str] | None = Field(None, alias="dcdeweyfull")
    dewey_hundreds: list[str] | None = Field(None, alias="dcdeweyhuns")
    dewey_tens: list[str] | None = Field(None, alias="dcdeweytens")
    dewey_ones: list[str] | None = Field(None, alias="dcdeweyones")
    harvest_date: datetime | None = Field(None, alias="dchdate")
    open_access: int | None = Field(None, alias="dcoa")


class Repository(BaseModel):
    """One content provider as listed by ``ListRepositories``.

    ``internal_name`` is the ``target`` value that scopes searches to this
    repository and that :meth:`RepositoriesResource.profile` takes.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    internal_name: str | None = Field(None, alias="internal_name")
    name: str | None = Field(None, alias="name")
    name_en: str | None = Field(None, alias="name_en")
    activation_date: datetime | None = Field(None, alias="activation_date")


class RepositoryProfile(BaseModel):
    """The record counts of one repository as answered by ``ListProfile``."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: str | None = Field(None, alias="name")
    name_en: str | None = Field(None, alias="name_en")
    country: str | None = Field(None, alias="country")
    activation_date: datetime | None = Field(None, alias="activation_date")
    num_records: int | None = Field(None, alias="num_records")
    num_oa_records: int | None = Field(None, alias="num_oa_records")
    num_oa_cc_records: int | None = Field(None, alias="num_oa_cc_records")
    num_oa_pd_records: int | None = Field(None, alias="num_oa_pd_records")
    num_non_oa_records: int | None = Field(None, alias="num_non_oa_records")


__all__ = ["Document", "Repository", "RepositoryProfile"]
