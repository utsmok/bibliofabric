"""bibliofabric.openalex: Python interface for the OpenAlex API."""

from . import export as _export  # registers as_record adapters
from ._async.authors import AuthorsResource
from ._async.awards import AwardsResource
from ._async.client import OpenAlexClient
from ._async.funders import FundersResource
from ._async.institutions import InstitutionsResource
from ._async.keywords import KeywordsResource
from ._async.links import LinksResource
from ._async.locations import LocationsResource
from ._async.publishers import PublishersResource
from ._async.sources import SourcesResource
from ._async.topics import TopicsResource
from ._async.works import WorksResource
from ._helpers import reconstruct_abstract
from ._sync.authors import AuthorsSyncResource
from ._sync.awards import AwardsSyncResource
from ._sync.client import OpenAlexSyncClient
from ._sync.funders import FundersSyncResource
from ._sync.institutions import InstitutionsSyncResource
from ._sync.keywords import KeywordsSyncResource
from ._sync.links import LinksSyncResource
from ._sync.locations import LocationsSyncResource
from ._sync.publishers import PublishersSyncResource
from ._sync.sources import SourcesSyncResource
from ._sync.topics import TopicsSyncResource
from ._sync.works import WorksSyncResource
from .config import OpenAlexSettings
from .filters import (
    AuthorsFilters,
    AwardsFilters,
    FundersFilters,
    InstitutionsFilters,
    KeywordsFilters,
    LinksFilters,
    LocationsFilters,
    PublishersFilters,
    SourcesFilters,
    TopicsFilters,
    WorksFilters,
)
from .models import (
    Author,
    AutocompleteResult,
    Award,
    BaseEntity,
    Funder,
    GroupByBucket,
    Institution,
    Keyword,
    Link,
    LocationRecord,
    PaidPdfAvailability,
    PerSecondLimits,
    Publisher,
    RateLimitInfo,
    RateLimitStatus,
    ReferenceLine,
    Source,
    TextAboutness,
    TextAboutnessMeta,
    Topic,
    Work,
)

__all__ = [
    "OpenAlexClient",
    "OpenAlexSettings",
    "OpenAlexSyncClient",
    "Author",
    "AuthorsResource",
    "AuthorsFilters",
    "AuthorsSyncResource",
    "AutocompleteResult",
    "Award",
    "AwardsResource",
    "AwardsFilters",
    "AwardsSyncResource",
    "BaseEntity",
    "Funder",
    "FundersResource",
    "FundersFilters",
    "FundersSyncResource",
    "GroupByBucket",
    "Institution",
    "InstitutionsResource",
    "InstitutionsFilters",
    "InstitutionsSyncResource",
    "Keyword",
    "KeywordsResource",
    "KeywordsFilters",
    "KeywordsSyncResource",
    "Link",
    "LinksResource",
    "LinksFilters",
    "LinksSyncResource",
    "LocationRecord",
    "LocationsResource",
    "LocationsFilters",
    "LocationsSyncResource",
    "PaidPdfAvailability",
    "PerSecondLimits",
    "Publisher",
    "PublishersResource",
    "PublishersFilters",
    "PublishersSyncResource",
    "RateLimitInfo",
    "RateLimitStatus",
    "ReferenceLine",
    "Source",
    "SourcesResource",
    "SourcesFilters",
    "SourcesSyncResource",
    "Topic",
    "TopicsResource",
    "TopicsFilters",
    "TopicsSyncResource",
    "TextAboutness",
    "TextAboutnessMeta",
    "Work",
    "WorksResource",
    "WorksFilters",
    "WorksSyncResource",
    "reconstruct_abstract",
]
