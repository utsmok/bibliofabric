"""Pydantic models for HAL document records.

Solr marks most HAL fields multivalued, so list-typed fields use
``SafeList`` and scalar candidates use ``SafeStr``. Every field is optional
(``None`` default) because the caller picks the fields with ``fl``; the
model keeps ``extra="allow"`` so fields outside the declared set survive.
"""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeInt, SafeList, SafeStr


class HalDocument(BaseModel):
    """One HAL document record (a Solr doc of ``/search/``).

    The declared fields cover the stable core of the schema. A record
    carries only the fields the caller selected with ``fl``; the remaining
    keys of the raw document stay reachable through ``model_extra``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    docid: SafeStr = Field("", alias="docid")
    """Internal numeric identifier, unique across the HAL referentials."""
    hal_id: SafeStr = Field("", alias="halId_s")
    """Public identifier, for example ``hal-03923934`` or ``tel-00999994``."""
    uri: SafeStr = Field("", alias="uri_s")
    """Canonical public URL, versioned (``.../hal-03923934v1``)."""
    label: SafeStr = Field("", alias="label_s")
    """Ready-made citation string HAL renders for the record."""
    title: SafeList[str] = Field(default_factory=list, alias="title_s")
    abstract: SafeList[str] = Field(default_factory=list, alias="abstract_s")
    en_title: SafeList[str] = Field(default_factory=list, alias="en_title_s")
    en_abstract: SafeList[str] = Field(default_factory=list, alias="en_abstract_s")
    authors: SafeList[str] = Field(default_factory=list, alias="authFullName_s")
    author_first_names: SafeList[str] = Field(
        default_factory=list, alias="authFirstName_s"
    )
    author_last_names: SafeList[str] = Field(
        default_factory=list, alias="authLastName_s"
    )
    author_id_hal: SafeList[str] = Field(default_factory=list, alias="authIdHal_s")
    """HAL author identifiers, for example ``pascal-tilmant``."""
    author_orcid: SafeList[str] = Field(default_factory=list, alias="authORCIDIdExt_s")
    doc_type: SafeStr = Field("", alias="docType_s")
    """``ART``, ``COMM``, ``COUV``, ``THESE``, ``HDR``, ``OUV``, ..."""
    submit_type: SafeStr = Field("", alias="submitType_s")
    """``file``, ``notice``, or ``file+notice``."""
    language: SafeList[str] = Field(default_factory=list, alias="language_s")
    keywords: SafeList[str] = Field(default_factory=list, alias="keyword_s")
    domains: SafeList[str] = Field(default_factory=list, alias="domain_s")
    primary_domain: SafeStr = Field("", alias="primaryDomain_s")
    doi: SafeStr = Field("", alias="doiId_s")
    open_access: bool | None = Field(None, alias="openAccess_bool")
    in_press: bool | None = Field(None, alias="inPress_bool")
    version: SafeInt = Field(0, alias="version_i")
    status: SafeInt = Field(0, alias="status_i")
    audience: SafeStr = Field("", alias="audience_s")
    file_main: SafeStr = Field("", alias="fileMain_s")
    """URL of the main deposited file (``.../document``), empty without one."""
    files: SafeList[str] = Field(default_factory=list, alias="files_s")
    file_licenses: SafeList[str] = Field(default_factory=list, alias="fileLicenses_s")
    collections: SafeList[str] = Field(default_factory=list, alias="collCode_s")
    collection_names: SafeList[str] = Field(default_factory=list, alias="collName_s")
    lab_names: SafeList[str] = Field(default_factory=list, alias="labStructName_s")
    lab_acronyms: SafeList[str] = Field(
        default_factory=list, alias="labStructAcronym_s"
    )
    journal_title: SafeStr = Field("", alias="journalTitle_s")
    journal_issn: SafeStr = Field("", alias="journalIssn_s")
    journal_eissn: SafeStr = Field("", alias="journalEissn_s")
    journal_publisher: SafeStr = Field("", alias="journalPublisher_s")
    journal_id: SafeInt = Field(0, alias="journalId_i")
    volume: SafeStr = Field("", alias="volume_s")
    pages: SafeStr = Field("", alias="page_s")
    produced_date: SafeStr = Field("", alias="producedDate_s")
    produced_year: SafeInt = Field(0, alias="producedDateY_i")
    publication_date: SafeStr = Field("", alias="publicationDate_s")
    publication_year: SafeInt = Field(0, alias="publicationDateY_i")
    submitted_date: SafeStr = Field("", alias="submittedDate_s")
    submitted_year: SafeInt = Field(0, alias="submittedDateY_i")
    modified_date: SafeStr = Field("", alias="modifiedDate_s")

    @property
    def main_title(self) -> str:
        """The first title, or ``""`` when the record carries none."""
        return self.title[0] if self.title else ""

    @property
    def first_abstract(self) -> str:
        """The first abstract, or ``""`` when the record carries none."""
        return self.abstract[0] if self.abstract else ""


__all__ = ["HalDocument"]
