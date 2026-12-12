"""bibliofabric.europepmc: Python interface for the Europe PMC REST web services."""

from . import export as _export  # registers as_record adapters
from ._async.annotations import AnnotationsResource
from ._async.articles import ArticlesResource, split_article_id
from ._async.client import EuropePmcClient
from ._async.grants import GrantsResource
from ._async.preprints import PPR_SOURCE, PreprintsResource
from ._async.profiles import ProfilesResource
from ._sync.annotations import AnnotationsSyncResource
from ._sync.articles import ArticlesSyncResource
from ._sync.client import EuropePmcSyncClient
from ._sync.grants import GrantsSyncResource
from ._sync.preprints import PreprintsSyncResource
from ._sync.profiles import ProfilesSyncResource
from .config import EuropePmcSettings
from .models import (
    Article,
    ArticleAnnotations,
    Citation,
    DatabaseLink,
    DataLinksResponse,
    EvaluationsResponse,
    FieldsResponse,
    GrantRecord,
    LabsLinksResponse,
    ProfileResponse,
    StatusUpdateResponse,
    XmlDocument,
)
from .models.search import ResultType

__all__ = [
    "AnnotationsResource",
    "AnnotationsSyncResource",
    "ArticlesResource",
    "ArticlesSyncResource",
    "Article",
    "ArticleAnnotations",
    "Citation",
    "DatabaseLink",
    "DataLinksResponse",
    "EvaluationsResponse",
    "EuropePmcClient",
    "EuropePmcSettings",
    "EuropePmcSyncClient",
    "FieldsResponse",
    "GrantRecord",
    "GrantsResource",
    "GrantsSyncResource",
    "LabsLinksResponse",
    "PPR_SOURCE",
    "PreprintsResource",
    "PreprintsSyncResource",
    "ProfilesResource",
    "ProfilesSyncResource",
    "ProfileResponse",
    "ResultType",
    "StatusUpdateResponse",
    "XmlDocument",
    "split_article_id",
]
