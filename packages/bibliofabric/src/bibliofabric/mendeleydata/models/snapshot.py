"""Pydantic models for the metadata snapshot of a dataset.

``GET /datasets/{id}/snapshot`` answers the record that Mendeley Data
registers with DataCite. Its field names differ from the dataset record of
the same version: ``doi`` is a string, ``is_confidential`` replaces
``confidential``, contributors name their institution twice (a string and
an ``institution_detail`` object), and related links use other key names.
A list that the record lacks arrives as ``null``, so every list field
coerces ``None`` to ``[]``.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

from .dataset import MendeleyDataCategory, MendeleyDataLicence
from .metrics import MendeleyDataCustomer

_ModelConfig = ConfigDict(extra="allow", populate_by_name=True)


class MendeleyDataProfileRef(BaseModel):
    """A reference to a Mendeley profile (``id`` plus the API path)."""

    model_config = _ModelConfig

    id: SafeStr | None = None
    ref: SafeStr | None = Field(default=None, alias="$ref")
    """Path of the profile in the website API (``/profiles/<id>``)."""


class MendeleyDataSnapshotOwner(BaseModel):
    """The owner of a snapshot.

    Carries the fields of a contributor plus ``display_name`` and the
    profile reference.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    first_name: SafeStr | None = None
    last_name: SafeStr | None = None
    display_name: SafeStr | None = None
    contribution: SafeStr | None = None
    institution: SafeStr | None = None
    ref: SafeStr | None = Field(default=None, alias="$ref")
    profile: MendeleyDataProfileRef | None = None

    @property
    def name(self) -> str:
        """Return ``display_name``, else ``Given Family``, else ``""``."""
        if self.display_name:
            return self.display_name
        return " ".join(part for part in (self.first_name, self.last_name) if part)


class MendeleyDataLocation(BaseModel):
    """A place of an institution in a snapshot."""

    model_config = _ModelConfig

    name: SafeStr | None = None
    country: SafeStr | None = None
    country_code: SafeStr | None = None
    country_subdivision: SafeStr | None = None


class MendeleyDataEdmIdentifier(BaseModel):
    """One identifier of an institution (``idtype:ROR`` with the ROR URL)."""

    model_config = _ModelConfig

    type: SafeStr | None = None
    value: SafeStr | None = None


class MendeleyDataInstitutionDetail(BaseModel):
    """The institution of a snapshot contributor or in the institution list.

    ``edm_identifier`` holds the identifiers of the institution under the
    wire name ``edm:identifier``.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    name: SafeStr | None = None
    url: SafeStr | None = None
    location: MendeleyDataLocation | None = None
    edm_identifier: SafeList[MendeleyDataEdmIdentifier] = Field(
        default=[], alias="edm:identifier"
    )


class MendeleyDataSnapshotContributor(BaseModel):
    """One contributor of a snapshot.

    ``institution`` is the institution's name and ``institution_detail`` its
    record; both are often absent.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    first_name: SafeStr | None = None
    last_name: SafeStr | None = None
    orcid_id: SafeStr | None = None
    institution: SafeStr | None = None
    institution_detail: MendeleyDataInstitutionDetail | None = None
    ref: SafeStr | None = Field(default=None, alias="$ref")

    @property
    def name(self) -> str:
        """Return ``Given Family`` with the parts that are present."""
        return " ".join(part for part in (self.first_name, self.last_name) if part)


class MendeleyDataSnapshotFunder(BaseModel):
    """One funder of a snapshot."""

    model_config = _ModelConfig

    name: SafeStr | None = None
    identity: SafeStr | None = None
    grant_id: SafeStr | None = None
    parent_name: SafeStr | None = None
    location: SafeStr | None = None
    subdivision_location: SafeStr | None = None


class MendeleyDataSnapshotRelatedLink(BaseModel):
    """One link from a snapshot to a related resource."""

    model_config = _ModelConfig

    relation_type: SafeStr | None = None
    source_type: SafeStr | None = None
    href: SafeStr | None = None


class MendeleyDataSnapshot(BaseModel):
    """The registered metadata of one dataset version.

    ``doi`` is the versioned DOI (``10.17632/2ysyhzww6t.2``) as a string,
    ``is_confidential`` marks a dataset whose files need access, and
    ``is_metadata_only`` a record without files. ``custom_metadata`` holds
    the values of any institutional metadata template, empty for most
    datasets. ``customer`` names the tenant by ``id`` and ``name`` only;
    :attr:`MendeleyDataClient.customers` resolves the full record.
    """

    model_config = _ModelConfig

    id: SafeStr | None = None
    version: int | None = None
    name: SafeStr | None = None
    description: SafeStr | None = None
    doi: SafeStr | None = None
    publish_date: datetime | None = None
    last_modification_date: datetime | None = None
    is_confidential: bool | None = None
    is_metadata_only: bool | None = None
    customer: MendeleyDataCustomer | None = None
    owner: MendeleyDataSnapshotOwner | None = None
    licence: MendeleyDataLicence | None = None
    categories: SafeList[MendeleyDataCategory] = []
    contributors: SafeList[MendeleyDataSnapshotContributor] = []
    institutions: SafeList[MendeleyDataInstitutionDetail] = []
    funders: SafeList[MendeleyDataSnapshotFunder] = []
    related_links: SafeList[MendeleyDataSnapshotRelatedLink] = []
    organisational_unit_names: SafeList[SafeStr] = []
    custom_metadata: dict[str, Any] | None = None


__all__ = [
    "MendeleyDataEdmIdentifier",
    "MendeleyDataInstitutionDetail",
    "MendeleyDataLocation",
    "MendeleyDataProfileRef",
    "MendeleyDataSnapshot",
    "MendeleyDataSnapshotContributor",
    "MendeleyDataSnapshotFunder",
    "MendeleyDataSnapshotOwner",
    "MendeleyDataSnapshotRelatedLink",
]
