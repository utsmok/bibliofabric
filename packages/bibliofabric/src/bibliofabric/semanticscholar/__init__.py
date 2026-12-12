"""bibliofabric.semanticscholar: Python interface for the Semantic Scholar APIs."""

from . import export as _export  # registers as_record adapters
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
    "Paper",
    "PaperMatch",
    "PaperSearchFilters",
    "PapersResource",
    "PapersSyncResource",
    "Patent",
    "PatentsResource",
    "PatentsSyncResource",
    "PublicationVenue",
    "RecommendationsResource",
    "RecommendationsSyncResource",
    "RefMention",
    "Reference",
    "Release",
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
