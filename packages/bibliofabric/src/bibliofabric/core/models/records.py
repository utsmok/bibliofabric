"""Pydantic models for the CORE record entities."""

from typing import Any

from bibliofabric import SafeList

from .common import (
    AuthorList,
    CoreDatetime,
    IdentifierList,
    JournalSummaryList,
    LanguageField,
    LinkList,
    ReferenceList,
    _CoreModel,
    _field,
    _list_field,
)
from .stats import DataProviderStats


class Work(_CoreModel):
    """A CORE work: the deduplicated record across its outputs.

    Field names follow the camelCase wire names of the production responses;
    the snake_case spellings of the published OpenAPI document validate too.
    """

    id: int | None = _field("id")
    title: str | None = _field("title")
    authors: AuthorList = _list_field("authors")
    contributors: SafeList[str] = _list_field("contributors")
    abstract: str | None = _field("abstract")
    doi: str | None = _field("doi")
    arxiv_id: str | None = _field("arxivId")
    mag_id: str | None = _field("magId")
    pubmed_id: str | int | dict[str, Any] | None = _field("pubmedId")
    year_published: int | None = _field("yearPublished")
    created_date: CoreDatetime = _field("createdDate")
    updated_date: CoreDatetime = _field("updatedDate")
    accepted_date: CoreDatetime = _field("acceptedDate")
    deposited_date: CoreDatetime = _field("depositedDate")
    published_date: CoreDatetime = _field("publishedDate")
    document_type: str | None = _field("documentType")
    field_of_study: str | None = _field("fieldOfStudy")
    download_url: str | None = _field("downloadUrl")
    full_text: str | None = _field("fullText")
    language: LanguageField | None = None
    publisher: str | dict[str, Any] | None = _field("publisher")
    oai_ids: SafeList[str] = _list_field("oaiIds")
    source_fulltext_urls: SafeList[str] = _list_field("sourceFulltextUrls")
    outputs: SafeList[str] = _list_field("outputs")
    data_providers: SafeList[str | dict[str, Any]] = _list_field("dataProviders")
    identifiers: IdentifierList = _list_field("identifiers")
    links: LinkList = _list_field("links")
    journals: JournalSummaryList = _list_field("journals")
    references: ReferenceList = _list_field("references")


class Output(_CoreModel):
    """One output: a version or source-specific instance of a work."""

    id: int | None = _field("id")
    title: str | None = _field("title")
    authors: AuthorList = _list_field("authors")
    contributors: SafeList[str] = _list_field("contributors")
    abstract: str | None = _field("abstract")
    doi: str | None = _field("doi")
    oai: str | None = _field("oai")
    year_published: int | str | None = _field("yearPublished")
    created_date: CoreDatetime = _field("createdDate")
    updated_date: CoreDatetime = _field("updatedDate")
    accepted_date: CoreDatetime = _field("acceptedDate")
    deposited_date: CoreDatetime = _field("depositedDate")
    published_date: CoreDatetime = _field("publishedDate")
    last_update: CoreDatetime = _field("lastUpdate")
    document_type: SafeList[str] = _list_field("documentType")
    versions: SafeList[str] = _list_field("versions")
    download_url: str | None = _field("downloadUrl")
    full_text: str | None = _field("fullText")
    language: LanguageField | None = None
    publisher: str | dict[str, Any] | None = _field("publisher")
    data_provider: SafeList[str | dict[str, Any]] = _list_field("dataProvider")
    source_fulltext_urls: SafeList[str] = _list_field("sourceFulltextUrls")
    urls: SafeList[str] = _list_field("urls")
    tags: SafeList[str] = _list_field("tags")
    set_specs: SafeList[str] = _list_field("setSpecs")
    subjects: SafeList[str] = _list_field("subjects")
    sdg: SafeList[str] = _list_field("sdg")
    orcids: SafeList[str] = _list_field("orcids")
    fulltext_status: str | None = _field("fulltextStatus")
    license: str | None = _field("license")
    deleted: str | bool | None = _field("deleted")
    disabled: int | None = _field("disabled")
    identifiers: IdentifierList = _list_field("identifiers")
    links: LinkList = _list_field("links")
    journals: JournalSummaryList = _list_field("journals")
    repositories: SafeList[dict[str, Any]] = _list_field("repositories")
    repository_document: dict[str, Any] | None = _field("repositoryDocument")
    references: ReferenceList = _list_field("references")


class Journal(_CoreModel):
    """A journal known to CORE."""

    title: str | None = _field("title")
    identifiers: SafeList[str] = _list_field("identifiers")
    language: str | None = _field("language")
    publisher: str | None = _field("publisher")
    subjects: SafeList[str] = _list_field("subjects")
    data_provider_id: int | None = _field("dataProviderId")


class DataProviderLocation(_CoreModel):
    """Where a data provider is located."""

    country_code: str | None = _field("countryCode")
    latitude: float | None = _field("latitude")
    longitude: float | None = _field("longitude")


class DataProvider(_CoreModel):
    """A data provider: the repository or journal CORE harvests from."""

    id: int | None = _field("id")
    name: str | None = _field("name")
    institution_name: str | None = _field("institutionName")
    aliases: SafeList[str] = _list_field("aliases")
    open_doar_id: int | None = _field("openDoarId")
    ror_id: str | None = _field("rorId")
    other_identifiers: SafeList[dict[str, Any]] = _list_field("otherIdentifiers")
    email: str | None = _field("email")
    uri: str | None = _field("uri")
    oai_pmh_url: str | None = _field("oaiPmhUrl")
    homepage_url: str | None = _field("homepageUrl")
    source: str | None = _field("source")
    software: str | None = _field("software")
    metadata_format: str | None = _field("metadataFormat")
    entity_type: str | None = _field("type")
    created_date: CoreDatetime = _field("createdDate")
    location: DataProviderLocation | None = _field("location")
    logo: str | None = _field("logo")
    stats: DataProviderStats | None = _field("stats")


__all__ = [
    "DataProvider",
    "DataProviderLocation",
    "Journal",
    "Output",
    "Work",
]
