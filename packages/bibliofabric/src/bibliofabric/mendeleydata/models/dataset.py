"""Pydantic models for the dataset record of the Mendeley Data public API.

Field names match the wire, which is snake_case already. Every model keeps
undocumented fields through ``extra="allow"`` and treats every value as
optional: the record of an old dataset omits fields that newer ones carry
(for example ``owner_id`` and ``method``), and ``owner`` can be empty.
Timestamps become ``datetime``.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .file import MendeleyDataFile, MendeleyDataVersion

_ModelConfig = ConfigDict(extra="allow", populate_by_name=True)


class MendeleyDataDoiRecord(BaseModel):
    """The ``doi`` object of a dataset record.

    ``id`` is the versioned DOI of the latest version
    (``10.17632/2ysyhzww6t.2``) and ``prefix`` the registrant prefix.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    status: SafeStr | None = None
    prefix: SafeStr | None = None


class MendeleyDataInstitution(BaseModel):
    """One institution linked to a dataset or to a contributor."""

    model_config = _ModelConfig

    id: SafeStr | None = None
    name: SafeStr | None = None
    ror_id: SafeStr | None = None


class MendeleyDataContributor(BaseModel):
    """One contributor of a dataset, or its owner.

    ``profile_id`` is the Mendeley profile, ``orcid_id`` the ORCID iD, and
    ``contribution`` a free-text role description; each is often absent.
    """

    model_config = _ModelConfig

    first_name: SafeStr | None = None
    last_name: SafeStr | None = None
    profile_id: SafeStr | None = None
    orcid_id: SafeStr | None = None
    contribution: SafeStr | None = None
    institution: MendeleyDataInstitution | None = None

    @property
    def name(self) -> str:
        """Return ``Given Family`` with the parts that are present."""
        return " ".join(part for part in (self.first_name, self.last_name) if part)


class MendeleyDataArticleJournal(BaseModel):
    """The journal of an article linked to a dataset."""

    model_config = _ModelConfig

    issn: SafeStr | None = None
    name: SafeStr | None = None
    url: SafeStr | None = None


class MendeleyDataArticle(BaseModel):
    """An article the dataset belongs to (its related publication)."""

    model_config = _ModelConfig

    doi: SafeStr | None = None
    id: SafeStr | None = None
    title: SafeStr | None = None
    journal: MendeleyDataArticleJournal | None = None


class MendeleyDataCategory(BaseModel):
    """One subject category of a dataset (an Elsevier OmniScience concept)."""

    model_config = _ModelConfig

    id: SafeStr | None = None
    label: SafeStr | None = None


class MendeleyDataLicence(BaseModel):
    """The licence under which a dataset is published."""

    model_config = _ModelConfig

    id: SafeStr | None = None
    short_name: SafeStr | None = None
    full_name: SafeStr | None = None
    description: SafeStr | None = None
    url: SafeStr | None = None
    category: SafeStr | None = None


class MendeleyDataRelatedLink(BaseModel):
    """One link to a related resource (an article that compiles the data)."""

    model_config = _ModelConfig

    type: SafeStr | None = None
    rel: SafeStr | None = None
    href: SafeStr | None = None


class MendeleyDataFunder(BaseModel):
    """One funder of a dataset, with the grant when the record names one."""

    model_config = _ModelConfig

    name: SafeStr | None = None
    identity: SafeStr | None = None
    grant_id: SafeStr | None = None
    location: SafeStr | None = None


class MendeleyDataDatasetMetrics(BaseModel):
    """Usage counts stored in the dataset record."""

    model_config = _ModelConfig

    views: int | None = None
    file_downloads: int | None = None
    file_previews: int | None = None


class MendeleyDataDatasetLinks(BaseModel):
    """Links of a dataset record; ``view`` is the landing page."""

    model_config = _ModelConfig

    view: SafeStr | None = None


class MendeleyDataRepository(BaseModel):
    """The repository a record belongs to (``MENDELEY_DATA``)."""

    model_config = _ModelConfig

    id: SafeStr | None = None
    name: SafeStr | None = None


class MendeleyDataDataset(BaseModel):
    """One dataset of the latest or a selected version.

    ``id`` is the bare dataset id, ``version`` the version number, and
    ``files`` holds the files of that version across every folder; the
    record of an older version omits ``files`` and answers ``size`` 0.
    ``versions`` lists every published version and ``available`` is
    ``False`` while the version is withheld. ``confidential`` marks a
    dataset whose record is visible but whose files need access.
    ``channel`` is the upload channel (``WEB``, ``EES``, or ``EVISE``) and
    ``customer_id`` the tenant, which :attr:`MendeleyDataClient.customers`
    resolves.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    doi: MendeleyDataDoiRecord | None = None
    name: SafeStr | None = None
    description: SafeStr | None = None
    version: int | None = None
    versions: SafeList[MendeleyDataVersion] = []
    files: SafeList[MendeleyDataFile] = []
    contributors: SafeList[MendeleyDataContributor] = []
    owner: MendeleyDataContributor | None = None
    owner_id: SafeStr | None = None
    articles: SafeList[MendeleyDataArticle] = []
    categories: SafeList[MendeleyDataCategory] = []
    institutions: SafeList[MendeleyDataInstitution] = []
    funders: SafeList[MendeleyDataFunder] = []
    related_links: SafeList[MendeleyDataRelatedLink] = []
    data_licence: MendeleyDataLicence | None = None
    metrics: MendeleyDataDatasetMetrics | None = None
    method: SafeStr | None = None
    available: bool | None = None
    confidential: bool | None = None
    channel: SafeStr | None = None
    customer_id: SafeStr | None = None
    repository: MendeleyDataRepository | None = None
    links: MendeleyDataDatasetLinks | None = None
    size: int | None = None
    publish_date: datetime | None = None
    embargo_date: datetime | None = None
    created_on: datetime | None = None
    modified_on: datetime | None = None

    @property
    def versioned_doi(self) -> str | None:
        """Return the DOI of this version, as the record carries it."""
        return self.doi.id if self.doi is not None else None

    @property
    def dataset_doi(self) -> str | None:
        """Return the DOI of the dataset without the version suffix.

        Mendeley Data appends ``.<version>`` to the dataset DOI for each
        version (``10.17632/2ysyhzww6t.2``); the suffix comes off when the
        record names its version. Without a version number the DOI comes
        back unchanged.
        """
        doi = self.versioned_doi
        if doi is None or self.version is None:
            return doi
        return doi.removesuffix(f".{self.version}")


__all__ = [
    "MendeleyDataArticle",
    "MendeleyDataArticleJournal",
    "MendeleyDataCategory",
    "MendeleyDataContributor",
    "MendeleyDataDataset",
    "MendeleyDataDatasetLinks",
    "MendeleyDataDatasetMetrics",
    "MendeleyDataDoiRecord",
    "MendeleyDataFunder",
    "MendeleyDataInstitution",
    "MendeleyDataLicence",
    "MendeleyDataRelatedLink",
    "MendeleyDataRepository",
]
