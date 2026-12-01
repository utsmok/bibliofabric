"""Record models of the NASA ADS search API.

A returned document carries exactly the fields the request named in ``fl``
(the API default is the internal ``id`` only), so every field is optional
and unknown fields land in ``extra``. Multivalued Solr fields come back as
lists of strings; ``id``, ``bibcode``, ``doi``, and other single-valued
fields come back as strings or integers.
"""

from pydantic import BaseModel, ConfigDict

from bibliofabric.types import SafeInt, SafeList, SafeStr


class Doc(BaseModel):
    """One bibliographic record of a search answer.

    Which fields are populated depends on the ``fl`` the search asked for.
    ``id`` is an internal, non-persistent integer served as a string; use
    ``bibcode`` as the stable identifier.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    # Identifiers
    id: SafeStr = ""
    bibcode: SafeStr = ""
    alternate_bibcode: SafeList[str] = []
    identifier: SafeList[str] = []
    doi: SafeList[str] = []
    issn: SafeList[str] = []
    isbn: SafeList[str] = []
    eid: SafeStr = ""

    # Bibliographic metadata
    title: SafeList[str] = []
    alternate_title: SafeList[str] = []
    abstract: SafeStr = ""
    author: SafeList[str] = []
    author_norm: SafeList[str] = []
    first_author: SafeStr = ""
    first_author_norm: SafeStr = ""
    author_count: SafeInt = 0
    aff: SafeList[str] = []
    aff_id: SafeList[str] = []
    inst: SafeList[str] = []
    orcid_pub: SafeList[str] = []
    orcid_user: SafeList[str] = []
    orcid_other: SafeList[str] = []
    keyword: SafeList[str] = []
    keyword_norm: SafeList[str] = []
    keyword_schema: SafeList[str] = []
    ack: SafeStr = ""
    comment: SafeStr = ""
    copyright: SafeList[str] = []
    lang: SafeStr = ""

    # Publication metadata
    pub: SafeStr = ""
    pub_raw: SafeStr = ""
    pubdate: SafeStr = ""
    date: SafeStr = ""
    entry_date: SafeStr = ""
    entdate: SafeStr = ""
    indexstamp: SafeStr = ""
    year: SafeInt = 0
    volume: SafeStr = ""
    issue: SafeStr = ""
    page: SafeList[str] = []
    page_range: SafeStr = ""
    page_count: SafeInt = 0
    bibstem: SafeList[str] = []
    bibgroup: SafeList[str] = []
    database: SafeList[str] = []
    doctype: SafeStr = ""
    property: SafeList[str] = []
    arxiv_class: SafeList[str] = []
    vizier: SafeList[str] = []

    # Citations, usage, and links
    citation_count: SafeInt = 0
    citation_count_norm: float | None = None
    cite_read_boost: float | None = None
    classic_factor: float | None = None
    read_count: SafeInt = 0
    citation: SafeList[str] = []
    reference: SafeList[str] = []
    data: SafeList[str] = []
    esources: SafeList[str] = []
    links_data: SafeList[str] = []
    grant: SafeList[str] = []
    grant_agencies: SafeList[str] = []
    grant_id: SafeList[str] = []
    facility: SafeList[str] = []
    nedid: SafeList[str] = []
    nedtype: SafeList[str] = []
    simbid: SafeList[str] = []
    pubnote: SafeStr = ""


class Token(BaseModel):
    """One token of a parsed query.

    The ``/search/tokens`` route is not described in the ADS OpenAPI
    document; the model keeps the three fields the route is known to carry
    and passes everything else through ``extra``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type: SafeStr = ""
    value: SafeStr = ""
    tokens: SafeList[str] = []


class TokenAnalysis(BaseModel):
    """The parsed tokens of a query string."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    tokens: SafeList[Token] = []


class ExportResult(BaseModel):
    """The answer of an export request."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    msg: SafeStr = ""
    export: SafeStr = ""


__all__ = ["Doc", "ExportResult", "Token", "TokenAnalysis"]
