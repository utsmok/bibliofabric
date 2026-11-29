"""bibliofabric.semanticscholar: Python interface for the Semantic Scholar APIs."""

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

from ._async.authors import AuthorsClient
from ._async.client import SemanticScholarClient
from ._async.datasets import DatasetsClient
from ._async.papers import PapersClient
from ._async.patents import PatentsClient
from ._async.recommendations import RecommendationsClient
from ._async.resources import SemanticScholarResourceClient
from ._async.snippets import SnippetsClient
from ._sync.authors import AuthorsSyncClient
from ._sync.client import SemanticScholarSyncClient
from ._sync.datasets import DatasetsSyncClient
from ._sync.papers import PapersSyncClient
from ._sync.patents import PatentsSyncClient
from ._sync.recommendations import RecommendationsSyncClient
from ._sync.resources import SemanticScholarResourceSyncClient
from ._sync.snippets import SnippetsSyncClient
from .config import SemanticScholarSettings, get_settings
from .dialect import (
    AUTHOR_BATCH_MAX_IDS,
    AUTHOR_SEARCH_MAX_LIMIT,
    PAPER_BATCH_MAX_IDS,
    PAPER_SEARCH_MAX_LIMIT,
    SEARCH_MAX_OFFSET,
    SEMANTICSCHOLAR_AUTHOR_DIALECT,
    SEMANTICSCHOLAR_DATASETS_BASE_URL,
    SEMANTICSCHOLAR_DIALECT,
    SEMANTICSCHOLAR_GRAPH_BASE_URL,
    SEMANTICSCHOLAR_RECOMMENDATIONS_BASE_URL,
)
from .filters import PaperSearchFilters
from .models import (
    Author,
    AutocompletePaper,
    Citation,
    CitationContext,
    DatasetDiff,
    DatasetDiffList,
    DatasetMetadata,
    DatasetSummary,
    Embedding,
    ExternalIds,
    Journal,
    NormalizedAffiliation,
    OpenAccessPdf,
    Paper,
    PaperMatch,
    Patent,
    PatentCitations,
    PublicationVenue,
    Reference,
    RefMention,
    Release,
    S2FieldOfStudy,
    Sentence,
    Snippet,
    SnippetAnnotations,
    SnippetMatch,
    SnippetOffset,
    SnippetPaper,
    SnippetSearchResult,
    Tldr,
)
from .unwrapper import SemanticScholarUnwrapper

__all__ = [
    "APIError",
    "AuthError",
    "AUTHOR_BATCH_MAX_IDS",
    "AUTHOR_SEARCH_MAX_LIMIT",
    "Author",
    "AuthorsClient",
    "AuthorsSyncClient",
    "AutocompletePaper",
    "BibliofabricError",
    "Citation",
    "CitationContext",
    "ConfigurationError",
    "DatasetDiff",
    "DatasetDiffList",
    "DatasetMetadata",
    "DatasetSummary",
    "DatasetsClient",
    "DatasetsSyncClient",
    "Embedding",
    "ExternalIds",
    "Journal",
    "NetworkError",
    "NormalizedAffiliation",
    "NotFoundError",
    "OpenAccessPdf",
    "PAPER_BATCH_MAX_IDS",
    "PAPER_SEARCH_MAX_LIMIT",
    "Page",
    "Paper",
    "PaperMatch",
    "PaperSearchFilters",
    "PapersClient",
    "PapersSyncClient",
    "Patent",
    "PatentCitations",
    "PatentsClient",
    "PatentsSyncClient",
    "PublicationVenue",
    "RateLimitError",
    "RecommendationsClient",
    "RecommendationsSyncClient",
    "RefMention",
    "Reference",
    "Release",
    "SEARCH_MAX_OFFSET",
    "SEMANTICSCHOLAR_AUTHOR_DIALECT",
    "SEMANTICSCHOLAR_DATASETS_BASE_URL",
    "SEMANTICSCHOLAR_DIALECT",
    "SEMANTICSCHOLAR_GRAPH_BASE_URL",
    "SEMANTICSCHOLAR_RECOMMENDATIONS_BASE_URL",
    "S2FieldOfStudy",
    "Sentence",
    "Snippet",
    "SnippetAnnotations",
    "SnippetMatch",
    "SnippetOffset",
    "SnippetPaper",
    "SnippetSearchResult",
    "SnippetsClient",
    "SnippetsSyncClient",
    "TimeoutError",
    "SemanticScholarClient",
    "SemanticScholarResourceClient",
    "SemanticScholarResourceSyncClient",
    "SemanticScholarSettings",
    "SemanticScholarSyncClient",
    "SemanticScholarUnwrapper",
    "Tldr",
    "ValidationError",
    "get_settings",
]
