"""Publisher records and the publisher and publication summaries."""

from typing import Any

from pydantic import Field

from bibliofabric import SafeList, SafeStr

from .common import (
    IdentifierEntry,
    IssnEntry,
    NameEntry,
    SystemMetadata,
    UrlEntry,
    _Record,
)


class PublisherSummary(_Record):
    """The flat publisher object nested in other records."""

    id: int | None = None
    name: SafeStr | list[NameEntry] | None = None
    url: SafeStr | None = None
    country: SafeStr | None = None
    notes: SafeStr | None = None
    imprint_of_id: int | list[int] | None = None
    imprints_id: int | list[int] | None = None
    publication_count: int | None = None
    uri: SafeStr | None = None


class PolicySummary(_Record):
    """The flat policy object nested in publisher and publication records.

    ``permitted_oa`` has a different shape per parent record, so it lives
    on the two subclasses only.
    """

    id: int | None = None
    internal_moniker: SafeStr | None = None
    publication_count: int | None = None
    urls: SafeList[UrlEntry] = []
    open_access_prohibited: SafeStr | None = None
    uri: SafeStr | None = None


class PublisherPolicySummary(PolicySummary):
    """The policy summary inside publisher records."""

    permitted_oa: SafeStr | list[dict[str, Any]] | None = None


class PublicationSummary(_Record):
    """The flat publication object nested in publisher and policy records."""

    id: int | None = None
    title: SafeStr | list[dict[str, Any]] | None = None
    issns: SafeList[SafeStr | IssnEntry] = []
    entity_type: SafeStr | None = Field(None, alias="type")
    uri: SafeStr | None = None


class Publisher(_Record):
    """A publisher record of ``item-type=publisher``."""

    id: int | None = None
    system_metadata: SystemMetadata | None = None
    name: SafeList[NameEntry] = []
    url: SafeStr | None = None
    identifiers: SafeList[IdentifierEntry] = []
    country: SafeStr | None = None
    notes: SafeStr | None = None
    imprint_of: PublisherSummary | None = None
    imprints: SafeList[PublisherSummary] = []
    policies: SafeList[PublisherPolicySummary] = []
    publication_count: int | None = None
    publications: SafeList[PublicationSummary] = []


__all__ = [
    "PolicySummary",
    "PublicationSummary",
    "Publisher",
    "PublisherPolicySummary",
    "PublisherSummary",
]
