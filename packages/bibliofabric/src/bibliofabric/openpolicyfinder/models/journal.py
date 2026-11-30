"""Publication records (``item-type=publication``), the journal records."""

from pydantic import Field

from bibliofabric import SafeList, SafeStr

from .common import IssnEntry, SystemMetadata, TitleEntry, _Record
from .policy import PublicationPolicySummary
from .publisher import PublisherSummary


class JournalPublisher(_Record):
    """One entry of a publication's ``publishers`` array."""

    relationship_type: SafeStr | None = None
    publisher: PublisherSummary | None = None


class Publication(_Record):
    """A journal record of ``item-type=publication``."""

    id: int | None = None
    system_metadata: SystemMetadata | None = None
    title: SafeList[TitleEntry] = []
    issns: SafeList[IssnEntry] = []
    entity_type: SafeStr | None = Field(None, alias="type")
    notes: SafeStr | None = None
    url: SafeStr | None = None
    listed_in_doaj: SafeStr | None = None
    tj_status: SafeList[SafeStr] = []
    publishers: SafeList[JournalPublisher] = []
    publisher_policy: SafeList[PublicationPolicySummary] = []


__all__ = ["JournalPublisher", "Publication"]
