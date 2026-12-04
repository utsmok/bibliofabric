"""Record models of the NASA ADS search API.

A returned document carries exactly the fields the request named in ``fl``
(the API default is the internal ``id`` only), so every field is optional
and unknown fields land in ``extra``. Multivalued Solr fields come back as
lists of strings; ``id``, ``bibcode``, ``doi``, and other single-valued
fields come back as strings or integers.

The module also holds the models of the metrics, libraries (biblib), and
stored-query (vault) reads. The metrics answers name their keys with spaces,
so those models validate through field aliases.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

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


class MetricsStats(BaseModel):
    """One publication and usage statistics block of a metrics answer.

    The API names its keys with spaces (``"number of papers"``), so every
    field carries an alias. A section is present only when the request asked
    for its type; ``MetricsResponse`` leaves it ``None`` otherwise.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    number_of_papers: SafeInt = Field(default=0, alias="number of papers")
    normalized_paper_count: float | None = Field(
        default=None, alias="normalized paper count"
    )
    median_number_of_reads: float | None = Field(
        default=None, alias="median number of reads"
    )
    average_number_of_reads: float | None = Field(
        default=None, alias="average number of reads"
    )
    total_number_of_reads: SafeInt = Field(default=0, alias="total number of reads")
    normalized_number_of_reads: float | None = Field(
        default=None, alias="normalized number of reads"
    )
    median_number_of_downloads: float | None = Field(
        default=None, alias="median number of downloads"
    )
    average_number_of_downloads: float | None = Field(
        default=None, alias="average number of downloads"
    )
    total_number_of_downloads: SafeInt = Field(
        default=0, alias="total number of downloads"
    )
    normalized_number_of_downloads: float | None = Field(
        default=None, alias="normalized number of downloads"
    )


class MetricsCitationStats(BaseModel):
    """One citation statistics block of a metrics answer."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    number_of_citing_papers: SafeInt = Field(default=0, alias="number of citing papers")
    median_number_of_citations: float | None = Field(
        default=None, alias="median number of citations"
    )
    average_number_of_citations: float | None = Field(
        default=None, alias="average number of citations"
    )
    total_number_of_citations: SafeInt = Field(
        default=0, alias="total number of citations"
    )
    normalized_number_of_citations: float | None = Field(
        default=None, alias="normalized number of citations"
    )
    median_number_of_refereed_citations: float | None = Field(
        default=None, alias="median number of refereed citations"
    )
    average_number_of_refereed_citations: float | None = Field(
        default=None, alias="average number of refereed citations"
    )
    total_number_of_refereed_citations: SafeInt = Field(
        default=0, alias="total number of refereed citations"
    )
    normalized_number_of_refereed_citations: float | None = Field(
        default=None, alias="normalized number of refereed citations"
    )
    number_of_self_citations: SafeInt = Field(
        default=0, alias="number of self-citations"
    )
    self_citations: SafeList[str] = Field(default=[], alias="self-citations")


class MetricsIndicators(BaseModel):
    """One bibliometric indicators block of a metrics answer.

    ``g``, ``h``, ``i10``, ``i100``, and ``riq`` are integer counts; ``m``,
    ``read10``, and ``tori`` are real-valued scores.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    g: SafeInt = 0
    h: SafeInt = 0
    i10: SafeInt = 0
    i100: SafeInt = 0
    riq: SafeInt = 0
    m: float | None = None
    read10: float | None = None
    tori: float | None = None


class MetricsHistograms(BaseModel):
    """The publication, reads, downloads, and citations histograms.

    Each attribute maps a histogram name (for example ``"all publications"``
    or ``"refereed to refereed"``) to its year-keyed values, as documented by
    the ``histograms`` type.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    publications: dict[str, dict[str, float]] = {}
    reads: dict[str, dict[str, float]] = {}
    downloads: dict[str, dict[str, float]] = {}
    citations: dict[str, dict[str, float]] = {}


class MetricsResponse(BaseModel):
    """The answer of a metrics request.

    Every section is ``None`` unless the request's ``types`` list asked for
    it (omitting ``types`` returns all of them). The GET route for one
    bibcode returns the basic, citation, and histogram sections only. The
    response always names the bibcodes the service could not find in
    ``skipped_bibcodes``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    basic_stats: MetricsStats | None = Field(default=None, alias="basic stats")
    basic_stats_refereed: MetricsStats | None = Field(
        default=None, alias="basic stats refereed"
    )
    citation_stats: MetricsCitationStats | None = Field(
        default=None, alias="citation stats"
    )
    citation_stats_refereed: MetricsCitationStats | None = Field(
        default=None, alias="citation stats refereed"
    )
    indicators: MetricsIndicators | None = None
    indicators_refereed: MetricsIndicators | None = Field(
        default=None, alias="indicators refereed"
    )
    histograms: MetricsHistograms | None = None
    time_series: dict[str, dict[str, float]] | None = Field(
        default=None, alias="time series"
    )
    skipped_bibcodes: SafeList[str] = Field(default=[], alias="skipped bibcodes")


class Library(BaseModel):
    """The metadata of one ADS library."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: SafeStr = ""
    id: SafeStr = ""
    description: SafeStr = ""
    num_documents: SafeInt = 0
    date_created: SafeStr = ""
    date_last_modified: SafeStr = ""
    permission: SafeStr = ""
    """The caller's access level: ``read``, ``write``, ``admin``, or ``owner``."""
    public: bool = False
    num_users: SafeInt = 0
    owner: SafeStr = ""


class LibraryList(BaseModel):
    """The answer of the list-my-libraries route."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    count: SafeInt = 0
    libraries: SafeList[Library] = []


class LibraryUpdates(BaseModel):
    """The bibcode updates the Solr validation of a library read produced."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    num_updated: SafeInt = 0
    duplicates_removed: SafeInt = 0
    update_list: SafeList[dict[str, str]] = []


class LibraryContents(BaseModel):
    """The answer of the read-one-library route.

    ``documents`` carries the bibcodes of the requested page;
    ``solr`` is the validation answer the service got from the Solr
    ``bigquery`` endpoint, and ``updates`` summarizes how that validation
    changed the stored bibcodes. ``notes`` is present only when the request
    asked for notes.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    metadata: Library = Field(default_factory=Library)
    documents: SafeList[str] = []
    solr: dict[str, Any] = {}
    updates: LibraryUpdates = Field(default_factory=LibraryUpdates)
    notes: dict[str, Any] | None = None


class StoredQuery(BaseModel):
    """The stored information about one ADS vault query.

    ``query`` is the serialized JSON of the search parameters the query was
    stored with. ``numfound`` reflects the last execution; it is current only
    right after the query was stored or executed.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    numfound: SafeInt = 0
    qid: SafeStr = ""
    query: SafeStr = ""


__all__ = [
    "Doc",
    "ExportResult",
    "Library",
    "LibraryContents",
    "LibraryList",
    "LibraryUpdates",
    "MetricsCitationStats",
    "MetricsHistograms",
    "MetricsIndicators",
    "MetricsResponse",
    "MetricsStats",
    "StoredQuery",
    "Token",
    "TokenAnalysis",
]
