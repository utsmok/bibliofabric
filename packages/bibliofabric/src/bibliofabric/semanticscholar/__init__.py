"""bibliofabric.semanticscholar: Python interface for the Semantic Scholar APIs."""

from ._async.authors import AuthorsResource
from ._async.client import SemanticScholarClient
from ._async.datasets import DatasetsResource
from ._async.papers import PapersResource
from ._async.patents import PatentsResource
from ._async.recommendations import RecommendationsResource
from ._async.snippets import SnippetsResource
from ._sync.authors import AuthorsSyncResource
from ._sync.client import SemanticScholarSyncClient
from ._sync.datasets import DatasetsSyncResource
from ._sync.papers import PapersSyncResource
from ._sync.patents import PatentsSyncResource
from ._sync.recommendations import RecommendationsSyncResource
from ._sync.snippets import SnippetsSyncResource
from .config import SemanticScholarSettings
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

__all__ = [
    "AUTHOR_BATCH_MAX_IDS",
    "AUTHOR_SEARCH_MAX_LIMIT",
    "Author",
    "AuthorsResource",
    "AuthorsSyncResource",
    "AutocompletePaper",
    "Citation",
    "CitationContext",
    "DatasetDiff",
    "DatasetDiffList",
    "DatasetMetadata",
    "DatasetSummary",
    "DatasetsResource",
    "DatasetsSyncResource",
    "Embedding",
    "ExternalIds",
    "Journal",
    "NormalizedAffiliation",
    "OpenAccessPdf",
    "PAPER_BATCH_MAX_IDS",
    "PAPER_SEARCH_MAX_LIMIT",
    "Paper",
    "PaperMatch",
    "PaperSearchFilters",
    "PapersResource",
    "PapersSyncResource",
    "Patent",
    "PatentCitations",
    "PatentsResource",
    "PatentsSyncResource",
    "PublicationVenue",
    "RecommendationsResource",
    "RecommendationsSyncResource",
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
    "SnippetsResource",
    "SnippetsSyncResource",
    "SemanticScholarClient",
    "SemanticScholarSettings",
    "SemanticScholarSyncClient",
    "Tldr",
]
