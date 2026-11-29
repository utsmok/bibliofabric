"""bibliofabric.orcid: Python interface for the ORCID Public API v3.0."""

from ._async.client import OrcidClient
from ._async.resources import (
    ActivitiesResource,
    ExpandedSearchResource,
    PersonResource,
    RecordResource,
    SolrSearchResource,
)
from ._sync.client import OrcidSyncClient
from ._sync.resources import (
    ActivitiesSyncResource,
    ExpandedSearchSyncResource,
    PersonSyncResource,
    RecordSyncResource,
    SolrSearchSyncResource,
)
from .config import OrcidSettings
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

__all__ = [
    "ActivitiesResource",
    "ActivitiesSummary",
    "ActivitiesSyncResource",
    "Biography",
    "DEFAULT_SEARCH_ROWS",
    "Email",
    "ExpandedResult",
    "FuzzyDate",
    "ExpandedSearchResource",
    "EXPANDED_SEARCH_MAX_ROWS",
    "ExpandedSearchSyncResource",
    "ExternalIdentifiers",
    "Funding",
    "History",
    "NormalizationError",
    "ORCID_API_BASE_URL",
    "Person",
    "PersonResource",
    "PersonalDetails",
    "PersonSyncResource",
    "RecordResource",
    "RecordSyncResource",
    "ResearcherUrls",
    "SolrResult",
    "TextValue",
    "SolrSearchResource",
    "SolrSearchSyncResource",
    "OrcidClient",
    "OrcidRecord",
    "OrcidSettings",
    "OrcidSyncClient",
    "text",
    "Work",
    "WorksSection",
]
