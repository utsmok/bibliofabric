"""Pydantic models for the VIAF API.

The models validate the dicts that :func:`bibliofabric.viaf.cluster.parse_cluster`
builds from the cluster XML and that the SRU and AutoSuggest parsers build for
their answers. Every field is optional; numeric attributes such as ``count``
or ``scaled`` land in the models through ``extra="allow"``.
"""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeInt, SafeList, SafeStr

#: The keys the AutoSuggest route answers with; every other key of a
#: suggestion is an authority-source code such as ``lc`` or ``dnb``.
_SUGGEST_KNOWN_KEYS = frozenset(
    {"term", "displayForm", "nametype", "viafid", "score", "recordID"}
)


def _extra_allow() -> ConfigDict:
    return ConfigDict(extra="allow", populate_by_name=True)


class ViafSource(BaseModel):
    """One contributing authority file of a cluster, as the cluster's top-level ``source`` element carries it.

    ``text`` reads ``CODE|local id``; :attr:`code` and :attr:`id` split it.
    """

    nsid: SafeStr | None = None
    text: SafeStr | None = None

    model_config = _extra_allow()

    @property
    def code(self) -> str | None:
        """The authority file code before the pipe, such as ``LC``."""
        return self.text.split("|", 1)[0] if self.text else None

    @property
    def id(self) -> str | None:
        """The local id after the pipe, such as ``n 79032879``."""
        return self.text.split("|", 1)[1] if self.text and "|" in self.text else None


class ViafSourceRef(BaseModel):
    """The ``sources`` wrapper of one data element: authority codes and their local ids."""

    s: SafeList[str] = Field(default_factory=list)
    sid: SafeList[str] = Field(default_factory=list)

    model_config = _extra_allow()


class ViafSubfield(BaseModel):
    """One MARC subfield: ``code`` plus its text."""

    code: SafeStr | None = None
    text: SafeStr | None = None

    model_config = _extra_allow()


class ViafDatafield(BaseModel):
    """One MARC datafield of a heading, with tag, indicators, and subfields."""

    tag: SafeStr | None = None
    dtype: SafeStr | None = None
    ind1: SafeStr | None = None
    ind2: SafeStr | None = None
    subfield: SafeList[ViafSubfield] = Field(default_factory=list)

    model_config = _extra_allow()


class ViafData(BaseModel):
    """One value of a grouped field (``nationalityOfEntity``, ``ISBNs``, ...)."""

    text: SafeStr | None = None
    sources: SafeList[ViafSourceRef] = Field(default_factory=list)

    model_config = _extra_allow()


class ViafMainHeadingElement(BaseModel):
    """One source's own heading form (``mainHeadingEl``): a MARC datafield with its source."""

    id: SafeStr | None = None
    datafield: ViafDatafield | None = None
    sources: SafeList[ViafSourceRef] = Field(default_factory=list)

    model_config = _extra_allow()


class ViafMainHeadings(BaseModel):
    """The ``mainHeadings`` of a cluster: cluster-wide forms and per-source forms."""

    data: SafeList[ViafData] = Field(default_factory=list)
    main_heading_elements: SafeList[ViafMainHeadingElement] = Field(
        default_factory=list, alias="mainHeadingEl"
    )

    model_config = _extra_allow()

    @property
    def headings(self) -> list[str]:
        """The cluster-wide heading texts, in source order."""
        return [entry.text for entry in self.data if entry.text]

    @property
    def preferred(self) -> str | None:
        """The first cluster-wide heading text, or ``None``."""
        return self.headings[0] if self.headings else None


class ViafVariant(BaseModel):
    """One alternate or see-also heading (``x400`` for alternates, ``x500`` for related names)."""

    datafield: ViafDatafield | None = None
    sources: SafeList[ViafSourceRef] = Field(default_factory=list)

    model_config = _extra_allow()

    @property
    def heading(self) -> str | None:
        """The ``a`` subfield text of the datafield, or ``None``."""
        if self.datafield is None:
            return None
        for subfield in self.datafield.subfield:
            if subfield.code == "a" and subfield.text:
                return subfield.text
        return None


class ViafWork(BaseModel):
    """One uniform title attached to a cluster."""

    title: SafeStr | None = None
    sources: SafeList[ViafSourceRef] = Field(default_factory=list)

    model_config = _extra_allow()


class ViafTitles(BaseModel):
    """The ``titles`` wrapper: uniform titles of works (and expressions)."""

    work: SafeList[ViafWork] = Field(default_factory=list)

    model_config = _extra_allow()


class ViafXLink(BaseModel):
    """One external link of a cluster, such as a Wikipedia article."""

    type: SafeStr | None = None
    text: SafeStr | None = None
    sources: SafeList[ViafSourceRef] = Field(default_factory=list)

    model_config = _extra_allow()


class ViafHistoryEntry(BaseModel):
    """One cluster history event (``ht``): when a source record joined the cluster."""

    recid: SafeStr | None = None
    time: SafeStr | None = None
    type: SafeStr | None = None

    model_config = _extra_allow()


class ViafFixed(BaseModel):
    """The ``fixed`` block of coded cluster facts, such as ``gender``."""

    gender: SafeStr | None = None

    model_config = _extra_allow()


class ViafCluster(BaseModel):
    """One VIAF authority cluster, as ``GET /viaf/{id}`` and the full-cluster search answer it."""

    viaf_id: SafeInt | None = Field(default=None, alias="viafID")
    name_type: SafeStr | None = Field(default=None, alias="nameType")
    sources: SafeList[ViafSource] = Field(default_factory=list)
    main_headings: ViafMainHeadings | None = Field(default=None, alias="mainHeadings")
    x400s: SafeList[ViafVariant] = Field(default_factory=list)
    x500s: SafeList[ViafVariant] = Field(default_factory=list)
    fixed: ViafFixed | None = None
    birth_date: SafeStr | None = Field(default=None, alias="birthDate")
    death_date: SafeStr | None = Field(default=None, alias="deathDate")
    date_type: SafeStr | None = Field(default=None, alias="dateType")
    dates: SafeList[ViafData] = Field(default_factory=list)
    titles: ViafTitles | None = None
    x_links: SafeList[ViafXLink] = Field(default_factory=list, alias="xLinks")
    history: SafeList[ViafHistoryEntry] = Field(default_factory=list)
    nationality_of_entity: SafeList[ViafData] = Field(
        default_factory=list, alias="nationalityOfEntity"
    )
    language_of_entity: SafeList[ViafData] = Field(
        default_factory=list, alias="languageOfEntity"
    )
    occupation: SafeList[ViafData] = Field(default_factory=list)
    field_of_activity: SafeList[ViafData] = Field(
        default_factory=list, alias="fieldOfActivity"
    )
    countries: SafeList[ViafData] = Field(default_factory=list)
    coauthors: SafeList[ViafData] = Field(default_factory=list)
    publishers: SafeList[ViafData] = Field(default_factory=list)
    covers: SafeList[ViafData] = Field(default_factory=list)
    isbns: SafeList[ViafData] = Field(default_factory=list, alias="ISBNs")
    relator_codes: SafeList[ViafData] = Field(
        default_factory=list, alias="RelatorCodes"
    )
    rec_formats: SafeList[ViafData] = Field(default_factory=list, alias="RecFormats")
    creation_time: SafeStr | None = Field(default=None, alias="creationtime")
    last_modified: SafeStr | None = Field(default=None, alias="lastmodified")

    model_config = _extra_allow()

    @property
    def url(self) -> str | None:
        """The canonical VIAF URL of the cluster."""
        return f"https://viaf.org/viaf/{self.viaf_id}" if self.viaf_id else None

    @property
    def headings(self) -> list[str]:
        """Every cluster-wide heading text of the first ``mainHeadings`` block."""
        return self.main_headings.headings if self.main_headings else []

    @property
    def source_codes(self) -> list[str]:
        """The codes of the contributing authority files."""
        return [source.code for source in self.sources if source.code]


class ViafBriefCluster(BaseModel):
    """One BriefVIAF record of the minified search schema.

    The brief schema carries only ``viafID``, ``nameType``, ``mainHeadings``,
    and ``titles``.
    """

    viaf_id: SafeInt | None = Field(default=None, alias="viafID")
    name_type: SafeStr | None = Field(default=None, alias="nameType")
    main_headings: ViafMainHeadings | None = Field(default=None, alias="mainHeadings")
    titles: ViafTitles | None = None

    model_config = _extra_allow()

    @property
    def headings(self) -> list[str]:
        """Every cluster-wide heading text of the first ``main_headings`` block."""
        return self.main_headings.headings if self.main_headings else []


class ViafSuggestion(BaseModel):
    """One AutoSuggest hit: a display form plus the ids the sources know.

    Every authority-source code of the answer (``lc``, ``dnb``, ``bnf``,
    ...) lands in :attr:`source_ids`, keyed by lowercase source code.
    """

    term: SafeStr | None = None
    display_form: SafeStr | None = Field(default=None, alias="displayForm")
    nametype: SafeStr | None = None
    viafid: SafeStr | None = None
    score: SafeStr | None = None
    record_id: SafeStr | None = Field(default=None, alias="recordID")
    source_ids: dict[str, str] = {}

    model_config = _extra_allow()

    @property
    def viaf_id(self) -> str | None:
        """The cluster id as the string the route answers with."""
        return self.viafid or None


class ViafExplain(BaseModel):
    """The SRU ``explain`` facts of the search service."""

    host: SafeStr | None = None
    port: SafeInt | None = None
    database: SafeStr | None = None
    num_records: SafeInt | None = None
    last_update: SafeStr | None = None
    title: SafeStr | None = None
    description: SafeStr | None = None
    indexes: SafeList[str] = Field(default_factory=list)

    model_config = _extra_allow()


__all__ = [
    "ViafBriefCluster",
    "ViafCluster",
    "ViafData",
    "ViafDatafield",
    "ViafExplain",
    "ViafFixed",
    "ViafHistoryEntry",
    "ViafMainHeadings",
    "ViafMainHeadingElement",
    "ViafSource",
    "ViafSourceRef",
    "ViafSubfield",
    "ViafSuggestion",
    "ViafTitles",
    "ViafVariant",
    "ViafWork",
    "ViafXLink",
]
