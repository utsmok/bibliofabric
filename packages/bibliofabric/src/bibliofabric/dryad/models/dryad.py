"""Pydantic models for Dryad datasets, versions, files, and authors.

Field names are snake_case with the camelCase wire name as the pydantic
alias. Every model keeps undocumented fields through ``extra="allow"``
and treats most values as optional, because the routes answer different
subsets: list items carry fewer fields than search hits or the
single-record detail routes, and old datasets omit many fields.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr


def _wire(name: str) -> Any:
    """Accept the wire name and the field name on construction."""
    return Field(default=None, alias=name)


class DryadAffiliation(BaseModel):
    """One affiliation of an author, with its ROR identifier."""

    organization: SafeStr | None = None
    identifier: SafeStr | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class DryadRole(BaseModel):
    """One CRediT role of an author (``role`` plus its ``identifier`` URL).

    Older records answer plain strings instead of objects; ``roles`` on
    :class:`DryadAuthor` accepts both.
    """

    role: SafeStr | None = None
    identifier: SafeStr | None = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class DryadAuthor(BaseModel):
    """One author of a dataset or version.

    The list routes fill ``first_name`` and ``last_name``; ``email``,
    ``affiliation``, ``order``, and ``roles`` are often ``None``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    first_name: SafeStr | None = _wire("firstName")
    last_name: SafeStr | None = _wire("lastName")
    email: str | None = None
    affiliation: str | None = None
    affiliation_ror: str | None = _wire("affiliationROR")
    affiliations: SafeList[DryadAffiliation] = []
    orcid: str | None = None
    order: int | None = None
    roles: SafeList[DryadRole | SafeStr] = []

    @property
    def name(self) -> str:
        """Return the author name as ``Given Family``, empty when absent."""
        parts = [part for part in (self.first_name, self.last_name) if part]
        return " ".join(parts)


class DryadMetrics(BaseModel):
    """Usage counts of a dataset (views, downloads, citations)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    views: int | None = None
    downloads: int | None = None
    citations: int | None = None


class DryadLocation(BaseModel):
    """One geographic location of a dataset (``{"place": "Africa"}``)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    place: SafeStr | None = None


class DryadRelatedWork(BaseModel):
    """One work related to a dataset (the primary article, and others)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    relationship: SafeStr | None = None
    identifier_type: SafeStr | None = _wire("identifierType")
    identifier: SafeStr | None = None


class DryadFunder(BaseModel):
    """One funder of a dataset, with the award number when present."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    organization: SafeStr | None = None
    identifier: SafeStr | None = None
    award_number: SafeStr | None = _wire("awardNumber")


class DryadVersionFields(BaseModel):
    """Fields every dataset and version record carries.

    The versions routes answer this subset; the dataset routes add
    dataset-level fields on top.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    title: SafeStr | None = None
    abstract: SafeStr | None = None
    authors: SafeList[DryadAuthor] = []
    keywords: SafeList[SafeStr] = []
    publication_date: SafeStr | None = _wire("publicationDate")
    last_modification_date: SafeStr | None = _wire("lastModificationDate")
    usage_notes: str | None = _wire("usageNotes")
    version_number: int | None = _wire("versionNumber")
    version_status: SafeStr | None = _wire("versionStatus")
    version_changes: SafeStr | None = _wire("versionChanges")
    curation_status: SafeStr | None = _wire("curationStatus")
    visibility: SafeStr | None = None
    sharing_link: str | None = _wire("sharingLink")
    locations: SafeList[DryadLocation] = []
    related_works: SafeList[DryadRelatedWork] = Field(
        default_factory=list, alias="relatedWorks"
    )
    changed_fields: SafeList[Any] = Field(default_factory=list, alias="changedFields")
    """Fields changed since the previous version; the API mixes strings
    and objects in one list, so the entries stay untyped."""


class DryadVersion(DryadVersionFields):
    """One version of a Dryad dataset.

    The numeric version id travels in ``_links.self.href``
    (``/api/v2/versions/<id>``), not as a field; :attr:`id` reads it from
    there.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    links: dict[str, Any] | None = Field(default=None, alias="_links")

    @property
    def id(self) -> int | None:
        """Return the numeric version id from ``_links.self.href``."""
        return _link_id(self.links)


class DryadDataset(DryadVersionFields):
    """One Dryad dataset: the DOI, its latest version's metadata, and stats.

    ``identifier`` is the ``doi:10.5061/dryad.<suffix>`` spelling. List
    items, search hits, and the detail route answer overlapping subsets,
    so every field is optional. ``license`` is an SPDX license URL; every
    public dataset carries CC0 (``https://spdx.org/licenses/CC0-1.0.html``).
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    identifier: SafeStr | None = None
    id: int | None = None
    storage_size: int | None = _wire("storageSize")
    related_publication_issn: str | None = _wire("relatedPublicationISSN")
    license: str | None = None
    metrics: DryadMetrics | None = None
    methods: str | None = None
    field_of_science: str | None = _wire("fieldOfScience")
    funders: SafeList[DryadFunder] = []
    links: dict[str, Any] | None = Field(default=None, alias="_links")

    @property
    def doi(self) -> str | None:
        """Return the ``doi:10.5061/dryad.<suffix>`` identifier."""
        return self.identifier

    @property
    def version_id(self) -> int | None:
        """Return the numeric id of the current version, from the links."""
        return _related_id(self.links, "stash:version")


class DryadFile(BaseModel):
    """One file inside a dataset version.

    The file id travels in ``_links.self.href`` (``/api/v2/files/<id>``),
    not as a field; :attr:`id` reads it from there.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    path: SafeStr | None = None
    size: int | None = None
    mime_type: SafeStr | None = _wire("mimeType")
    status: SafeStr | None = None
    digest: str | None = None
    digest_type: SafeStr | None = _wire("digestType")
    description: str | None = None
    links: dict[str, Any] | None = Field(default=None, alias="_links")

    @property
    def id(self) -> int | None:
        """Return the numeric file id from ``_links.self.href``."""
        return _link_id(self.links)

    @property
    def version_id(self) -> int | None:
        """Return the numeric version id the file belongs to."""
        return _related_id(self.links, "stash:version")


def _link_id(links: dict[str, Any] | None) -> int | None:
    """Return the trailing integer of ``links['self']['href']``."""
    return _related_id(links, "self")


def _related_id(links: dict[str, Any] | None, rel: str) -> int | None:
    """Return the trailing integer of the path in ``links[rel]['href']``."""
    href = _href(links, rel)
    if href is None:
        return None
    tail = href.rstrip("/").rsplit("/", 1)[-1]
    return int(tail) if tail.isdigit() else None


def _href(links: dict[str, Any] | None, rel: str) -> str | None:
    """Return ``links[rel]['href']`` when it is a string."""
    if not isinstance(links, dict):
        return None
    entry = links.get(rel)
    if isinstance(entry, dict):
        href = entry.get("href")
        if isinstance(href, str):
            return href
    return None


__all__ = [
    "DryadAffiliation",
    "DryadAuthor",
    "DryadDataset",
    "DryadFile",
    "DryadFunder",
    "DryadLocation",
    "DryadMetrics",
    "DryadRelatedWork",
    "DryadRole",
    "DryadVersion",
    "DryadVersionFields",
]
