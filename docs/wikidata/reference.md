# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.wikidata.WikidataClient
    options:
      heading_level: 3
      show_source: false
      members:
        - entities
        - search
        - claims
        - sitelinks
        - items
        - properties
        - statements
        - entity_data
        - lexemes
        - utilities
        - sparql
        - request

## Sync client

::: bibliofabric.wikidata.WikidataSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - entities
        - search
        - claims
        - sitelinks
        - items
        - properties
        - statements
        - entity_data
        - lexemes
        - utilities
        - sparql
        - request

## Query client

::: bibliofabric.wikidata.WikidataQueryClient
    options:
      heading_level: 3
      show_source: false

## Settings

::: bibliofabric.wikidata.WikidataSettings
    options:
      heading_level: 3
      show_source: false

## Resource clients

The `entities` and `search` resources inherit the generic operations from `bibliofabric.ResourceClient` (`get`, `search`, `iterate`, `collect`, `first`, `count`) through `bibliofabric.wikidata._async.base.WikidataResourceClient`. Only the members that Wikidata changes or adds are shown here.

::: bibliofabric.wikidata._async.entities.EntitiesClient
    options:
      heading_level: 3
      show_source: false
      members:
        - get
        - iterate_ids
        - _fetch_batch_chunk

::: bibliofabric.wikidata._async.search.SearchClient
    options:
      heading_level: 3
      show_source: false
      members:
        - search
        - count
        - search_items
        - search_properties
        - suggest_items
        - suggest_properties

::: bibliofabric.wikidata._async.claims.ClaimsClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata._async.sitelinks.SitelinksClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata._async.rest_items.ItemsClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata._async.rest_items.PropertiesClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata._async.statements.StatementsClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata._async.entity_data.EntityDataClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata._async.lexemes.LexemesClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata._async.utilities.UtilitiesClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata._async.sparql.SparqlClient
    options:
      heading_level: 3
      show_source: false

## Helpers and dialect

::: bibliofabric.wikidata.normalize_wikidata_id
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - ACTION_API_BASE_URL
        - ACTION_PATH
        - MAX_IDS_PER_REQUEST
        - MAX_SEARCH_LIMIT
        - REST_PREFIX
        - SPARQL_BASE_URL
        - SPARQL_PATH
        - WIKIDATA_DIALECT

::: bibliofabric.wikidata.unwrapper.WikidataUnwrapper
    options:
      heading_level: 3
      show_source: false

## Models

The models live in `bibliofabric.wikidata.models` and are re-exported from the top-level package. They are plain Pydantic models with `extra="allow"`.

::: bibliofabric.wikidata.models.Entity
    options:
      heading_level: 3
      show_source: false
      members:
        - label
        - description

::: bibliofabric.wikidata.models.Term
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.Claim
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.Snak
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.DataValue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.Reference
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.Sitelink
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.SitelinkMap
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.ClaimsByProperty
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.StatementsByProperty
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestTerm
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestTermResponse
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestLexemeForm
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestLexemeSense
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.ConstraintChecksByProperty
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.EntitySearchResult
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestItem
    options:
      heading_level: 3
      show_source: false
      members:
        - label
        - description

::: bibliofabric.wikidata.models.RestProperty
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestStatement
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestQualifier
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestReference
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestSitelink
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestSearchResult
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.SparqlResult
    options:
      heading_level: 3
      show_source: false
      members:
        - rows

::: bibliofabric.wikidata.models.SparqlBindingValue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.EntityDataResult
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.EntityDataDocument
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.RestLexeme
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.ParsedValue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.PropertySuggestion
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.models.CheckedClaim
    options:
      heading_level: 3
      show_source: false
