"""Publisher policy records (``item-type=publisher_policy``)."""

from typing import Annotated, Any

from pydantic import BeforeValidator

from bibliofabric import SafeList, SafeStr

from .common import SystemMetadata, UrlEntry, _blank_to_none, _Record
from .publisher import PolicySummary, PublicationSummary, PublisherSummary


class PrerequisiteFunder(_Record):
    """One entry of the ``prerequisite_funders`` array."""

    funder_metadata: dict[str, Any] | None = None
    system_metadata: SystemMetadata | None = None


class Prerequisites(_Record):
    """The ``prerequisites`` object of one permitted-OA rule."""

    prerequisites: SafeList[SafeStr] = []
    prerequisite_funders: SafeList[PrerequisiteFunder] = []
    prerequisite_subjects: SafeList[SafeStr] = []


class LocationRule(_Record):
    """Where one permitted-OA rule allows a deposit."""

    location: SafeList[SafeStr] = []
    named_repository: SafeList[SafeStr] = []
    named_academic_social_network: SafeList[SafeStr] = []


class Embargo(_Record):
    """One embargo length."""

    amount: Annotated[int | float | None, BeforeValidator(_blank_to_none)] = None
    units: SafeStr | None = None


class LicenseGrant(_Record):
    """One license of a permitted-OA rule."""

    license: SafeStr | None = None
    license_phrases: SafeList[dict[str, Any]] = []
    licence_phrases: SafeList[dict[str, Any]] = []
    version: SafeStr | int | float | None = None
    applies: SafeStr | None = None


class PermittedOa(_Record):
    """One entry of a policy's ``permitted_oa`` array."""

    id: int | None = None
    prerequisites: Prerequisites | list[SafeStr] | None = None
    article_version: SafeList[SafeStr] = []
    location: LocationRule | list[SafeStr] | None = None
    embargo: Embargo | None = None
    copyright_owner: SafeStr | list[SafeStr] | None = None
    license: SafeList[LicenseGrant] = []
    additional_oa_fee: SafeStr | None = None
    conditions: SafeList[SafeStr] = []


class PublicationPolicySummary(PolicySummary):
    """The policy summary nested in publication records.

    Its ``permitted_oa`` carries the full rule objects, not a
    ``yes``/``no`` string.
    """

    permitted_oa: SafeList[PermittedOa] = []


class PublisherPolicy(_Record):
    """A publisher policy record of ``item-type=publisher_policy``."""

    id: int | None = None
    system_metadata: SystemMetadata | None = None
    internal_moniker: SafeStr | None = None
    urls: SafeList[UrlEntry] = []
    open_access_prohibited: SafeStr | None = None
    notes: SafeStr | None = None
    contributors: SafeList[SafeStr] = []
    publisher: PublisherSummary | None = None
    publication_count: int | None = None
    publications: SafeList[PublicationSummary] = []
    permitted_oa: SafeList[PermittedOa] = []


__all__ = [
    "Embargo",
    "LicenseGrant",
    "LocationRule",
    "PermittedOa",
    "PrerequisiteFunder",
    "Prerequisites",
    "PublicationPolicySummary",
    "PublisherPolicy",
]
