"""Async Europe PMC resource clients; the sync twins are generated."""

from .annotations import AnnotationsResource
from .articles import ArticlesResource, split_article_id
from .client import EuropePmcClient
from .grants import GrantsResource
from .preprints import PPR_SOURCE, PreprintsResource
from .profiles import ProfilesResource
from .search import ResultType, SearchResource

__all__ = [
    "AnnotationsResource",
    "ArticlesResource",
    "PPR_SOURCE",
    "PreprintsResource",
    "ProfilesResource",
    "ResultType",
    "SearchResource",
    "EuropePmcClient",
    "split_article_id",
]
