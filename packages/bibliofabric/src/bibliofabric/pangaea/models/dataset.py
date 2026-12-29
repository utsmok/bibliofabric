"""Pydantic models of a PANGAEA dataset as its DOI landing serves it.

The landing answers a schema.org ``Dataset`` as JSON-LD with the Croissant
1.0 context: creators, the citation it supplements, geographic and temporal
coverage, the measured variables, the licence, the access conditions, and
``distribution``, the downloadable renditions. Every field is optional
because the landing also serves records that are not yet published; they
carry no ``identifier`` and no ``datePublished``.
"""

from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field
from pydantic.alias_generators import to_camel

from bibliofabric import SafeList, SafeStr
from bibliofabric.exceptions import ConfigurationError

from ..ids import pangaea_number


def _listify(value: Any) -> Any:
    """Return a value that arrives as one item or as a list as a list."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


_TypeList = Annotated[list[SafeStr], BeforeValidator(_listify)]
"""``@type`` arrives as one string or as a list of strings."""

_AgentList = Annotated[list["PangaeaAgent"], BeforeValidator(_listify)]
_WorkList = Annotated[list["PangaeaCreativeWork"], BeforeValidator(_listify)]
_FundingList = Annotated[list["PangaeaFunding"], BeforeValidator(_listify)]


class _JsonLd(BaseModel):
    """Base of the JSON-LD models: snake_case fields behind camelCase names."""

    model_config = ConfigDict(
        extra="allow", populate_by_name=True, alias_generator=to_camel
    )


class PangaeaAgent(_JsonLd):
    """A person or an organization named in a dataset record.

    One model serves the creators, the publisher, the data catalog, an
    author's affiliation, the funding organization, and the source
    organization, because the landing spells them the same way; a person
    carries ``family_name`` and ``given_name``, an organization carries
    ``disambiguating_description``.
    """

    type_: _TypeList | None = Field(default=None, alias="@type")
    id: SafeStr | None = Field(default=None, alias="@id")
    name: SafeStr | None = None
    family_name: SafeStr | None = None
    given_name: SafeStr | None = None
    email: SafeStr | None = None
    identifier: SafeStr | None = None
    url: SafeStr | None = None
    alternate_name: SafeStr | None = None
    disambiguating_description: SafeStr | None = None
    affiliation: "PangaeaAgent | None" = None
    """The organization a person creator works for."""

    @property
    def is_person(self) -> bool:
        """``True`` when the agent is a ``Person``."""
        return "Person" in (self.type_ or [])

    @property
    def orcid(self) -> str | None:
        """The ORCID iD of a person, or ``None`` when the record names none."""
        for candidate in (self.id, self.identifier):
            if candidate and candidate.startswith("https://orcid.org/"):
                return candidate.removeprefix("https://orcid.org/")
        return None


class PangaeaCreativeWork(_JsonLd):
    """A work the dataset cites: the article it supplements (``citation``
    and ``@reverse.isBasedOn``), its parent publication series, a related
    web page, or an example of the data.

    ``is_part_of`` repeats this model for the journal or series the work
    appeared in (``volume_number`` then holds the volume).
    """

    type_: _TypeList | None = Field(default=None, alias="@type")
    id: SafeStr | None = Field(default=None, alias="@id")
    identifier: SafeStr | None = None
    url: SafeStr | None = None
    name: SafeStr | None = None
    date_published: SafeStr | None = None
    additional_type: SafeStr | None = None
    pagination: SafeStr | None = None
    report_number: SafeStr | None = None
    volume_number: SafeStr | None = None
    creative_work_status: SafeStr | None = None
    is_part_of: "PangaeaCreativeWork | None" = None
    creator: _AgentList = Field(default_factory=list)
    source_organization: PangaeaAgent | None = None

    @property
    def doi(self) -> str | None:
        """The DOI of the work, or ``None`` when it has none."""
        return _doi_of(self.identifier) or _doi_of(self.id)


class PangaeaGeo(_JsonLd):
    """The geometry of a dataset: a point or a bounding box.

    ``latitude`` and ``longitude`` describe a point (``GeoCoordinates``);
    ``box`` describes a region (``GeoShape``) as ``"<south> <west> <north>
    <east>"``. ``elevation`` is text with a unit, a single value (``"11.0m"``)
    or a range (``"-4620.5m/3810.0m"``).
    """

    type_: _TypeList | None = Field(default=None, alias="@type")
    latitude: float | None = None
    longitude: float | None = None
    elevation: SafeStr | None = None
    box: SafeStr | None = None

    @property
    def bounds(self) -> tuple[float, float, float, float] | None:
        """``(south, west, north, east)`` of ``box``, or ``None`` for a point."""
        if not self.box:
            return None
        south, west, north, east = (float(part) for part in self.box.split())
        return south, west, north, east


class PangaeaPlace(_JsonLd):
    """The ``spatialCoverage`` of a dataset: a ``Place`` with one geometry."""

    type_: _TypeList | None = Field(default=None, alias="@type")
    geo: PangaeaGeo | None = None


class PangaeaSize(_JsonLd):
    """The ``size`` of a dataset: a count with a unit.

    The unit is ``data points`` for a table, ``datasets`` for a publication
    series, or ``MBytes`` for an uploaded file. The landing states no byte
    size for the downloadable renditions.
    """

    type_: _TypeList | None = Field(default=None, alias="@type")
    value: float | None = None
    unit_text: SafeStr | None = None


class PangaeaDefinedTerm(_JsonLd):
    """One ontology term that annotates a measured variable."""

    type_: _TypeList | None = Field(default=None, alias="@type")
    id: SafeStr | None = Field(default=None, alias="@id")
    identifier: SafeStr | None = None
    name: SafeStr | None = None
    alternate_name: SafeStr | None = None
    url: SafeStr | None = None


class PangaeaDefinedTermSet(_JsonLd):
    """The ontology terms a variable is ``subjectOf``."""

    type_: _TypeList | None = Field(default=None, alias="@type")
    has_defined_term: Annotated[list[PangaeaDefinedTerm], BeforeValidator(_listify)] = (
        Field(default_factory=list)
    )


class PangaeaVariable(_JsonLd):
    """One column of the data table (``variableMeasured``).

    ``subject_of`` carries the ontology terms that annotate the variable,
    for example a PATO depth term and a QUDT quantity kind.
    """

    type_: _TypeList | None = Field(default=None, alias="@type")
    name: SafeStr | None = None
    unit_text: SafeStr | None = None
    description: SafeStr | None = None
    measurement_technique: SafeStr | None = None
    url: SafeStr | None = None
    subject_of: PangaeaDefinedTermSet | None = None


class PangaeaFunding(_JsonLd):
    """A grant that funded the dataset (``MonetaryGrant``)."""

    type_: _TypeList | None = Field(default=None, alias="@type")
    identifier: SafeStr | None = None
    name: SafeStr | None = None
    url: SafeStr | None = None
    funder: PangaeaAgent | None = None


class PangaeaDistribution(_JsonLd):
    """One downloadable rendition of a dataset (``DataDownload``).

    A table dataset offers its data as ``text/tab-separated-values`` under
    ``?format=textfile`` (``id`` is then the file name ``data_matrix.tab``)
    and an HTML view under ``?format=html``. A publication series offers one
    zip (``?format=zip``) that holds the tables of its members. An uploaded
    file is served from ``download.pangaea.de`` by its absolute URL. The
    record names neither a byte size nor a checksum.
    """

    type_: _TypeList | None = Field(default=None, alias="@type")
    id: SafeStr | None = Field(default=None, alias="@id")
    content_url: SafeStr
    encoding_format: SafeStr | None = None

    @property
    def is_html_view(self) -> bool:
        """``True`` for the HTML view, which is a page and not a download."""
        return (self.encoding_format or "").strip().lower() == "text/html"

    @property
    def file_name(self) -> str | None:
        """The file name the record or the URL suggests, or ``None``.

        ``id`` wins; otherwise the last path segment of an uploaded file's
        URL. A ``?format=`` rendition of the DOI landing names no file.
        """
        if self.id:
            return self.id
        path = self.content_url.partition("?")[0]
        return path.rsplit("/", 1)[-1] if "?format=" not in self.content_url else None


def downloadable_renditions(dataset: "PangaeaDataset") -> list[PangaeaDistribution]:
    """Return the renditions of ``dataset`` that hold data, in record order.

    The HTML view is left out; it shows the data on a web page. A record
    without a download answers an empty list.
    """
    return [item for item in dataset.distribution if not item.is_html_view]


class PangaeaDataset(_JsonLd):
    """A PANGAEA dataset record (schema.org ``Dataset`` as JSON-LD).

    ``is_accessible_for_free`` is ``False`` for three kinds of record: a
    dataset under moratorium (``conditions_of_access`` is ``access rights
    needed``), a dataset that needs a signup (``signup required``), and a
    record that is not yet published (``creative_work_status`` names the
    editorial state). Each answers 401 to a download without a token. The
    moratorium end date is not in this record; the ``pan_md`` metadata of
    the OAI-PMH provider carries it as ``moratoriumUntil``.
    """

    type_: _TypeList | None = Field(default=None, alias="@type")
    context: dict[str, Any] | None = Field(default=None, alias="@context")
    id: SafeStr | None = Field(default=None, alias="@id")
    identifier: SafeStr | None = None
    url: SafeStr | None = None
    name: SafeStr | None = None
    description: SafeStr | None = None
    abstract: SafeStr | None = None
    comment: SafeStr | None = None
    additional_type: SafeStr | None = None
    creative_work_status: SafeStr | None = None
    conforms_to: SafeStr | None = None
    in_language: SafeStr | None = None
    date_published: SafeStr | None = None
    license: SafeStr | None = None
    conditions_of_access: SafeStr | None = None
    is_accessible_for_free: bool | None = None
    keywords: SafeStr | None = None
    is_part_of: SafeStr | None = None
    is_based_on: PangaeaCreativeWork | None = None
    temporal_coverage: SafeStr | None = None
    creator: _AgentList = Field(default_factory=list)
    publisher: PangaeaAgent | None = None
    included_in_data_catalog: PangaeaAgent | None = None
    source_organization: PangaeaAgent | None = None
    citation: _WorkList = Field(default_factory=list)
    reverse: dict[str, Any] | None = Field(default=None, alias="@reverse")
    spatial_coverage: PangaeaPlace | None = None
    size: PangaeaSize | None = None
    variable_measured: SafeList[PangaeaVariable] = Field(default_factory=list)
    funding: _FundingList = Field(default_factory=list)
    work_example: PangaeaCreativeWork | None = None
    distribution: SafeList[PangaeaDistribution] = Field(default_factory=list)

    @property
    def doi(self) -> str | None:
        """The DOI of the dataset, or ``None`` for an unpublished record."""
        return _doi_of(self.identifier)

    @property
    def number(self) -> int | None:
        """The PANGAEA number, read from ``identifier``, ``url``, or ``id``.

        An unpublished record has no ``identifier``; its ``url`` on
        ``doi.pangaea.de`` still carries the number.
        """
        for candidate in (self.identifier, self.url, self.id):
            if not candidate:
                continue
            try:
                return pangaea_number(candidate)
            except ConfigurationError:
                continue
        return None

    @property
    def publication_year(self) -> int | None:
        """The year of ``date_published``, which is a date or a bare year."""
        return int(self.date_published[:4]) if self.date_published else None

    @property
    def is_series(self) -> bool:
        """``True`` for a publication series, whose download is a zip of its members."""
        return self.additional_type == "dataset publication series"

    @property
    def keyword_list(self) -> list[str]:
        """``keywords`` split at the semicolons, stripped."""
        return [
            part.strip() for part in (self.keywords or "").split(";") if part.strip()
        ]

    @property
    def parent_doi(self) -> str | None:
        """The DOI of the publication series the dataset is part of, or ``None``."""
        return _doi_of(self.is_part_of)

    @property
    def temporal_range(self) -> tuple[datetime, datetime] | None:
        """``(start, end)`` of ``temporal_coverage``, or ``None``.

        ``temporal_coverage`` is one naive date-time or ``"<start>/<end>"``
        in ISO 8601; a single value is both the start and the end. The
        landing names no time zone.
        """
        if not self.temporal_coverage:
            return None
        start, _, end = self.temporal_coverage.partition("/")
        return (
            datetime.fromisoformat(start),
            datetime.fromisoformat(end or start),
        )


def _doi_of(value: str | None) -> str | None:
    """Return the DOI behind a ``https://doi.org/`` URL, or ``None``."""
    if value and value.startswith("https://doi.org/"):
        return value.removeprefix("https://doi.org/")
    return None


__all__ = [
    "PangaeaAgent",
    "PangaeaCreativeWork",
    "PangaeaDataset",
    "PangaeaDefinedTerm",
    "PangaeaDefinedTermSet",
    "PangaeaDistribution",
    "PangaeaFunding",
    "PangaeaGeo",
    "PangaeaPlace",
    "PangaeaSize",
    "PangaeaVariable",
    "downloadable_renditions",
]
