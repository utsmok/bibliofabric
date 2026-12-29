"""bibliofabric.figshare: Python interface for the Figshare REST API v2."""

from . import export as _export  # registers as_record adapters
from ._async.articles import ArticlesResource
from ._async.client import FigshareClient
from ._async.collections import CollectionsResource
from ._async.projects import ProjectsResource
from ._async.vocabularies import (
    AltmetricInstitutionsResource,
    CategoriesResource,
    InstitutionsResource,
    ItemTypesResource,
    LicensesResource,
)
from ._sync.articles import ArticlesSyncResource
from ._sync.client import FigshareSyncClient
from ._sync.collections import CollectionsSyncResource
from ._sync.projects import ProjectsSyncResource
from ._sync.vocabularies import (
    AltmetricInstitutionsSyncResource,
    CategoriesSyncResource,
    InstitutionsSyncResource,
    ItemTypesSyncResource,
    LicensesSyncResource,
)
from .config import FigshareSettings
from .dialect import (
    ARTICLE_ORDER_FIELDS,
    COLLECTION_ORDER_FIELDS,
    FIGSHARE_API_BASE_URL,
    FIGSHARE_MAX_OFFSET,
    FIGSHARE_MAX_PAGE_SIZE,
    ITEM_TYPE_IDS,
    PROJECT_ORDER_FIELDS,
)
from .filters import ArticlesFilter, CollectionsFilter, ProjectsFilter
from .ids import doi_of, is_figshare_doi, normalize_id
from .models import (
    FigshareAltmetricInstitution,
    FigshareArticle,
    FigshareArticleVersionRef,
    FigshareAuthor,
    FigshareCategory,
    FigshareCollaborator,
    FigshareCollection,
    FigshareCollectionVersionRef,
    FigshareConfidentiality,
    FigshareCustomField,
    FigshareEmbargo,
    FigshareFile,
    FigshareFunding,
    FigshareItemType,
    FigshareLicense,
    FigshareProject,
    FigshareRelatedMaterial,
    FigshareTimeline,
)

__all__ = [
    "ARTICLE_ORDER_FIELDS",
    "AltmetricInstitutionsResource",
    "AltmetricInstitutionsSyncResource",
    "ArticlesFilter",
    "ArticlesResource",
    "ArticlesSyncResource",
    "CategoriesResource",
    "CategoriesSyncResource",
    "COLLECTION_ORDER_FIELDS",
    "CollectionsFilter",
    "CollectionsResource",
    "CollectionsSyncResource",
    "FIGSHARE_API_BASE_URL",
    "FIGSHARE_MAX_OFFSET",
    "FIGSHARE_MAX_PAGE_SIZE",
    "FigshareAltmetricInstitution",
    "FigshareArticle",
    "FigshareArticleVersionRef",
    "FigshareAuthor",
    "FigshareCategory",
    "FigshareClient",
    "FigshareCollection",
    "FigshareCollectionVersionRef",
    "FigshareCollaborator",
    "FigshareConfidentiality",
    "FigshareCustomField",
    "FigshareEmbargo",
    "FigshareFile",
    "FigshareFunding",
    "FigshareItemType",
    "FigshareLicense",
    "FigshareProject",
    "FigshareRelatedMaterial",
    "FigshareSettings",
    "FigshareSyncClient",
    "FigshareTimeline",
    "InstitutionsResource",
    "InstitutionsSyncResource",
    "ITEM_TYPE_IDS",
    "ItemTypesResource",
    "ItemTypesSyncResource",
    "LicensesResource",
    "LicensesSyncResource",
    "doi_of",
    "is_figshare_doi",
    "normalize_id",
    "PROJECT_ORDER_FIELDS",
    "ProjectsFilter",
    "ProjectsResource",
    "ProjectsSyncResource",
]
