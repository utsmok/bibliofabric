"""bibliofabric.wikidata: Python interface for Wikidata's Action API, REST API, and SPARQL."""

from ._async.claims import ClaimsResource
from ._async.client import WikidataClient
from ._async.entities import EntitiesResource
from ._async.entity_data import EntityDataResource
from ._async.lexemes import LexemesResource
from ._async.rest_items import ItemsResource, PropertiesResource
from ._async.sitelinks import SitelinksResource
from ._async.sparql import SparqlResource
from ._async.statements import StatementsResource
from ._async.utilities import UtilitiesResource
from ._sync.claims import ClaimsSyncResource
from ._sync.client import WikidataSyncClient
from ._sync.entities import EntitiesSyncResource
from ._sync.entity_data import EntityDataSyncResource
from ._sync.lexemes import LexemesSyncResource
from ._sync.rest_items import ItemsSyncResource, PropertiesSyncResource
from ._sync.sitelinks import SitelinksSyncResource
from ._sync.sparql import SparqlSyncResource
from ._sync.statements import StatementsSyncResource
from ._sync.utilities import UtilitiesSyncResource
from .config import WikidataSettings
from .ids import normalize_wikidata_id
from .models import (
    CheckedClaim,
    Claim,
    ClaimsByProperty,
    Constraint,
    ConstraintCheckResult,
    ConstraintChecksByProperty,
    DataValue,
    Entity,
    EntityDataDocument,
    EntityDataResult,
    EntitySearchResult,
    MonolingualText,
    ParsedValue,
    PropertySuggestion,
    Reference,
    RestItem,
    RestLexeme,
    RestLexemeForm,
    RestLexemeSense,
    RestProperty,
    RestQualifier,
    RestQualifierProperty,
    RestReference,
    RestReferenceValue,
    RestSearchResult,
    RestSitelink,
    RestStatement,
    RestTerm,
    RestTermResponse,
    Sitelink,
    Snak,
    SparqlResult,
    StatementsByProperty,
    Term,
)

__all__ = [
    "Claim",
    "ClaimsByProperty",
    "ClaimsResource",
    "CheckedClaim",
    "ClaimsSyncResource",
    "Constraint",
    "ConstraintCheckResult",
    "ConstraintChecksByProperty",
    "DataValue",
    "EntitiesResource",
    "EntitiesSyncResource",
    "Entity",
    "EntityDataResource",
    "EntityDataDocument",
    "EntityDataResult",
    "EntityDataSyncResource",
    "EntitySearchResult",
    "ItemsResource",
    "ItemsSyncResource",
    "LexemesResource",
    "LexemesSyncResource",
    "MonolingualText",
    "normalize_wikidata_id",
    "ParsedValue",
    "PropertySuggestion",
    "PropertiesResource",
    "PropertiesSyncResource",
    "Reference",
    "RestItem",
    "RestLexeme",
    "RestLexemeForm",
    "RestLexemeSense",
    "RestProperty",
    "RestQualifier",
    "RestQualifierProperty",
    "RestReference",
    "RestReferenceValue",
    "RestSearchResult",
    "RestSitelink",
    "RestStatement",
    "RestTerm",
    "RestTermResponse",
    "Sitelink",
    "SitelinksResource",
    "SitelinksSyncResource",
    "Snak",
    "SparqlResource",
    "SparqlResult",
    "SparqlSyncResource",
    "StatementsByProperty",
    "StatementsResource",
    "StatementsSyncResource",
    "WikidataClient",
    "WikidataSettings",
    "WikidataSyncClient",
    "Term",
    "UtilitiesResource",
    "UtilitiesSyncResource",
]
