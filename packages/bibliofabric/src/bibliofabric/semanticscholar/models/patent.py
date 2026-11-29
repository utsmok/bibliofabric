"""Pydantic models for Semantic Scholar patents.

Fields use snake_case; each carries the wire name as a validation alias
(``preferred_ucid`` accepts ``preferredUcid``).
"""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

_MODEL_CONFIG = ConfigDict(extra="allow", populate_by_name=True)


class Patent(BaseModel):
    """A patent record from the Academic Graph patent routes.

    Like papers, patents answer ``ucid`` (plus ``title`` on some routes)
    even without ``fields``; the other fields appear only when asked for
    in ``fields`` (the ``select`` argument). Party names (``inventors``,
    ``assignees``, ``applicants``) are lists of strings. ``claims`` is
    the text of the claims, which only the detail route answers.
    """

    ucid: SafeStr | None = None
    preferred_ucid: SafeStr | None = Field(default=None, alias="preferredUcid")
    title: SafeStr | None = None
    abstract: SafeStr | None = None
    brief_summary: SafeStr | None = Field(default=None, alias="briefSummary")
    corpus_id: int | None = Field(default=None, alias="corpusId")
    doc_number: SafeStr | None = Field(default=None, alias="docNumber")
    doc_type: SafeStr | None = Field(default=None, alias="docType")
    kind: SafeStr | None = None
    office: SafeStr | None = None
    application_key: SafeStr | None = Field(default=None, alias="applicationKey")
    application_number: SafeStr | None = Field(default=None, alias="applicationNumber")
    application_ucids: SafeList[str] = Field(default=[], alias="applicationUcids")
    assignees: SafeList[str] = []
    applicants: SafeList[str] = []
    inventors: SafeList[str] = []
    inventor_countries: SafeList[str] = Field(default=[], alias="inventorCountries")
    cpc_codes: SafeList[str] = Field(default=[], alias="cpcCodes")
    claims: SafeStr | None = None
    claim_count: int | None = Field(default=None, alias="claimCount")
    cited_ucids: SafeList[str] = Field(default=[], alias="citedUcids")
    cited_application_count: int | None = Field(
        default=None, alias="citedApplicationCount"
    )
    cited_foreign_count: int | None = Field(default=None, alias="citedForeignCount")
    cited_npl_count: int | None = Field(default=None, alias="citedNplCount")
    cited_npl_resolved_count: int | None = Field(
        default=None, alias="citedNplResolvedCount"
    )
    cited_paper_corpus_ids: SafeList[int] = Field(
        default=[], alias="citedPaperCorpusIds"
    )
    cited_patent_count: int | None = Field(default=None, alias="citedPatentCount")
    filing_date: date | None = Field(default=None, alias="filingDate")
    filing_year: int | None = Field(default=None, alias="filingYear")
    publication_date: date | None = Field(default=None, alias="publicationDate")
    publication_year: int | None = Field(default=None, alias="publicationYear")
    indexed_at: date | None = Field(default=None, alias="indexedAt")
    source: SafeStr | None = None
    specification_chars: int | None = Field(default=None, alias="specificationChars")
    stage: SafeStr | None = None

    model_config = _MODEL_CONFIG


__all__ = ["Patent"]
