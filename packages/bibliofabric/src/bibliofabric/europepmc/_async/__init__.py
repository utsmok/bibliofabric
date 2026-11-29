"""Async Europe PMC resource clients; the sync twins are generated."""

from .annotations import AnnotationsResource
from .articles import ArticlesResource, ResultType, split_article_id
from .client import EuropePmcClient
from .grants import GrantsResource
from .preprints import PPR_SOURCE, PreprintsResource
from .profiles import ProfilesResource

__all__ = [
    "AnnotationsResource",
    "ArticlesResource",
    "EuropePmcClient",
    "PPR_SOURCE",
    "PreprintsResource",
    "ProfilesResource",
    "ResultType",
    "split_article_id",
]
