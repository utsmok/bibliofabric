# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.zenodo.ZenodoClient
    options:
      heading_level: 3
      show_source: false
      members:
        - records
        - communities
        - vocabularies
        - oai
        - request
        - rate_class

## Sync client

::: bibliofabric.zenodo.ZenodoSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - records
        - communities
        - vocabularies
        - oai
        - request

The sync twins of the resource clients are exported from the package root
(`ZenodoRecordsSyncClient`, `ZenodoCommunitiesSyncClient`,
`VocabulariesSyncClient`, `OaiSyncClient`). They
mirror the async resource clients method for method.

## Settings

::: bibliofabric.zenodo.ZenodoSettings
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.config.get_settings
    options:
      heading_level: 3
      show_source: false

## Resource clients

Each resource client inherits the generic operations from
`bibliofabric.ResourceClient` (`get`, `search`, `iterate`, `collect`,
`first`, `count`) through `bibliofabric.zenodo._async.dialect.ZenodoResourceClient`.
Only the members that Zenodo changes or adds are shown here.

::: bibliofabric.zenodo._async.records.ZenodoRecordsClient
    options:
      heading_level: 3
      show_source: false
      members:
        - get
        - search
        - iterate
        - collect
        - first
        - count
        - versions
        - latest
        - files
        - download_file
        - communities
        - export

::: bibliofabric.zenodo._async.communities.ZenodoCommunitiesClient
    options:
      heading_level: 3
      show_source: false
      members:
        - records
        - subcommunities

::: bibliofabric.zenodo._async.vocabularies.VocabulariesClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo._async.oai.OaiClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo._async.dialect.ZenodoResourceClient
    options:
      heading_level: 3
      show_source: false

## Query helpers

::: bibliofabric.zenodo.filters.term
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.filters.phrase
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.filters.community
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.filters.resource_type
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.filters.any_of
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.filters.all_of
    options:
      heading_level: 3
      show_source: false

## Identifier helpers

::: bibliofabric.zenodo.ids.normalize_record_id
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.ids.normalize_community_slug
    options:
      heading_level: 3
      show_source: false

## Dialect

::: bibliofabric.zenodo.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - ZENODO_API_BASE_URL
        - ZENODO_OAI_BASE_URL
        - ZENODO_MAX_PAGE_SIZE
        - ZENODO_DEFAULT_PAGE_SIZE
        - ZENODO_MAX_RESULT_WINDOW
        - RECORD_SORT_OPTIONS
        - RECORD_EXPORT_FORMATS
        - TOP_LEVEL_VOCABULARIES
        - ZENODO_SEARCH_RATE_CLASS
        - ZENODO_SEARCH_REQUESTS_PER_SECOND
        - is_search_route

## Models

Entity models live in `bibliofabric.zenodo.models` and re-export from the top-level
package (`from bibliofabric.zenodo import ZenodoRecord, ...`). They are plain
Pydantic models with `extra="allow"`; see the source for the full field
list.

::: bibliofabric.zenodo.models.ZenodoRecord
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.ZenodoRecordMetadata
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.ZenodoFiles
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.ZenodoFileEntry
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.ZenodoCommunity
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.ZenodoCommunityMetadata
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.ZenodoVocabulary
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.OaiIdentifyResponse
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.OaiFormats
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.OaiSets
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.OaiIdentifiers
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.OaiRecords
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.OaiRecordResponse
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.OaiRecord
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.OaiHeader
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.zenodo.models.OaiResumptionToken
    options:
      heading_level: 3
      show_source: false
