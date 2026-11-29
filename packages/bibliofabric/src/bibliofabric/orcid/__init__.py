"""bibliofabric.orcid: Python interface for the ORCID Public API v3.0."""

from bibliofabric import Page
from bibliofabric.exceptions import (
    APIError,
    AuthError,
    BibliofabricError,
    ConfigurationError,
    NetworkError,
    NotFoundError,
    RateLimitError,
    TimeoutError,
    ValidationError,
)

from ._async.client import OrcidClient
from ._async.resources import (
    ActivitiesClient,
    ExpandedSearchClient,
    PersonClient,
    RecordClient,
    SolrSearchClient,
)
from ._sync.client import OrcidSyncClient
from ._sync.resources import (
    ActivitiesSyncClient,
    ExpandedSearchSyncClient,
    PersonSyncClient,
    RecordSyncClient,
    SolrSearchSyncClient,
)
from .config import OrcidSettings, get_settings
from .dialect import (
    DEFAULT_SEARCH_ROWS,
    EXPANDED_SEARCH_MAX_ROWS,
    ORCID_API_BASE_URL,
)
from .models import (
    ActivitiesSummary,
    Biography,
    Email,
    ExpandedResult,
    ExternalIdentifiers,
    Funding,
    FuzzyDate,
    History,
    NormalizationError,
    OrcidRecord,
    Person,
    PersonalDetails,
    ResearcherUrls,
    SolrResult,
    TextValue,
    Work,
    WorksSection,
    text,
)
from .unwrapper import OrcidUnwrapper

__all__ = [
    "ActivitiesClient",
    "ActivitiesSummary",
    "ActivitiesSyncClient",
    "APIError",
    "AuthError",
    "Biography",
    "BibliofabricError",
    "ConfigurationError",
    "DEFAULT_SEARCH_ROWS",
    "Email",
    "ExpandedResult",
    "FuzzyDate",
    "ExpandedSearchClient",
    "EXPANDED_SEARCH_MAX_ROWS",
    "ExpandedSearchSyncClient",
    "ExternalIdentifiers",
    "Funding",
    "get_settings",
    "History",
    "NetworkError",
    "NormalizationError",
    "NotFoundError",
    "ORCID_API_BASE_URL",
    "Page",
    "Person",
    "PersonClient",
    "PersonalDetails",
    "PersonSyncClient",
    "RateLimitError",
    "RecordClient",
    "RecordSyncClient",
    "ResearcherUrls",
    "SolrResult",
    "TextValue",
    "SolrSearchClient",
    "SolrSearchSyncClient",
    "OrcidClient",
    "OrcidRecord",
    "OrcidSettings",
    "OrcidSyncClient",
    "OrcidUnwrapper",
    "text",
    "TimeoutError",
    "ValidationError",
    "Work",
    "WorksSection",
]
