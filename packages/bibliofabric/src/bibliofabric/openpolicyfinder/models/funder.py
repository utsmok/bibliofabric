"""Funder and funder group records."""

from typing import Any

from pydantic import Field

from bibliofabric import SafeList, SafeStr

from .common import (
    DataArchivingPolicy,
    EffectiveDates,
    IdentifierEntry,
    NameEntry,
    PublishingWhere,
    SystemMetadata,
    UrlEntry,
    WhereRule,
    _Record,
)


class FunderGroupRef(_Record):
    """One entry of a funder's ``groups`` array."""

    id: int | None = None
    name: SafeStr | None = None
    uri: SafeStr | None = None
    entity_type: SafeStr | None = Field(None, alias="type")


class PublishingPolicy(_Record):
    """The ``publishing_policy`` section of a funder's OA policy."""

    requirement: SafeList[SafeStr] = []
    where: PublishingWhere | None = None


class ArchivingPolicyBody(_Record):
    """The ``archiving_policy`` section of a funder's OA policy.

    The deep ``what``, ``when``, ``within``, and ``permitted_embargo``
    objects stay raw; their published shapes still validate through
    ``extra="allow"``.
    """

    requirement: SafeStr | None = None
    conditions: SafeList[SafeStr] = []
    special_conditions: SafeList[SafeStr] = []
    license: SafeList[dict[str, Any]] = []
    what: dict[str, Any] | None = None
    when: dict[str, Any] | None = None
    within: dict[str, Any] | None = None
    permitted_embargo: dict[str, Any] | None = None
    metadata_deposit_at_date_of_publication_required: SafeStr | None = None
    where: WhereRule | None = None


class FunderOaPublicationsPolicy(_Record):
    """The ``open_access_publications_policy`` section of a funder."""

    urls: SafeList[UrlEntry] = []
    scope: SafeList[SafeStr] = []
    special_conditions: SafeList[SafeStr] = []
    notes: SafeStr | None = None
    policy_effective_data: EffectiveDates | None = None
    archiving_policy: ArchivingPolicyBody | None = None
    publishing_policy: PublishingPolicy | None = None


class Funder(_Record):
    """A funder record of ``item-type=funder``."""

    id: int | None = None
    system_metadata: SystemMetadata | None = None
    name: SafeList[NameEntry] = []
    groups: SafeList[FunderGroupRef] = []
    identifiers: SafeList[IdentifierEntry] = []
    url: SafeStr | None = None
    country: SafeStr | None = None
    description: SafeStr | None = None
    notes: SafeStr | None = None
    open_access_publications_policy: FunderOaPublicationsPolicy | None = None
    open_access_data_archiving_policy: DataArchivingPolicy | None = None


class FunderGroup(_Record):
    """A funder group record of ``item-type=funder_group``."""

    id: int | None = None
    system_metadata: SystemMetadata | None = None
    name: SafeList[NameEntry] = []
    url: SafeStr | None = None
    country: SafeStr | None = None
    description: SafeStr | None = None
    notes: SafeStr | None = None


__all__ = [
    "ArchivingPolicyBody",
    "Funder",
    "FunderGroup",
    "FunderGroupRef",
    "FunderOaPublicationsPolicy",
    "PublishingPolicy",
]
