# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.datacite.DataCiteClient
    options:
      heading_level: 3
      show_source: false
      members:
        - dois
        - activities
        - clients
        - client_prefixes
        - providers
        - provider_prefixes
        - repositories
        - prefixes
        - events
        - graphql
        - heartbeat
        - get_settings
        - request
        - is_retryable

## Sync client

::: bibliofabric.datacite.DataCiteSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - dois
        - activities
        - clients
        - client_prefixes
        - providers
        - provider_prefixes
        - repositories
        - prefixes
        - events
        - graphql
        - heartbeat
        - get_settings
        - request
        - is_retryable

The sync twins of the resource clients are exported from the package root
(``DoisSyncClient``, ``ClientsSyncClient``, and so on). They mirror the
async resource clients method for method.

## Settings

::: bibliofabric.datacite.DataCiteSettings
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.get_settings
    options:
      heading_level: 3
      show_source: false

## Resource clients

Each resource client inherits the generic operations from
`bibliofabric.ResourceClient` (`get`, `exists`, `search`, `iterate`,
`collect`, `first`, `count`, `batch_get`) through
`bibliofabric.datacite._async.dialect.DataCiteResourceClient`. Only class-specific
members are shown here.

::: bibliofabric.datacite._async.dois.DoisClient
    options:
      heading_level: 3
      show_source: false
      members:
        - activities

::: bibliofabric.datacite._async.dois.ActivitiesClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite._async.registry.ClientsClient
    options:
      heading_level: 3
      show_source: false
      members:
        - activities
        - dois
        - totals

::: bibliofabric.datacite._async.registry.ProvidersClient
    options:
      heading_level: 3
      show_source: false
      members:
        - activities
        - dois
        - totals

::: bibliofabric.datacite._async.registry.RepositoriesClient
    options:
      heading_level: 3
      show_source: false
      members:
        - dois

::: bibliofabric.datacite._async.registry.PrefixesClient
    options:
      heading_level: 3
      show_source: false
      members:
        - dois
        - totals

::: bibliofabric.datacite._async.registry.ClientPrefixesClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite._async.registry.ProviderPrefixesClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite._async.events.EventsClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite._async.graphql.GraphqlClient
    options:
      heading_level: 3
      show_source: false

## Filter models

Every filter model dumps with `by_alias=True` into DataCite hyphenated keys
and allows extra fields.

::: bibliofabric.datacite.filters.DoiFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.filters.ClientFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.filters.ProviderFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.filters.RepositoryFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.filters.PrefixFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.filters.ClientPrefixFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.filters.ProviderPrefixFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.filters.EventFilters
    options:
      heading_level: 3
      show_source: false

## Dialect and helpers

::: bibliofabric.datacite.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - DATACITE_API_BASE_URL
        - DATACITE_MAX_PAGE_SIZE
        - DATACITE_MAX_NUMBERED_RESULTS
        - DATACITE_DIALECT

::: bibliofabric.datacite._async.dialect.DataCiteResourceClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.filters.serialize_filter_params
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.common.DataCiteResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.common.resource_ids
    options:
      heading_level: 3
      show_source: false

## Models

Record models live in `bibliofabric.datacite.models` and re-export from the
top-level package (`from bibliofabric.datacite import DataCiteDoi, ...`). They
are plain Pydantic models; see the source for the full field list.

::: bibliofabric.datacite.models.DataCiteDoi
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.DataCiteClientRecord
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.DataCiteProvider
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.DataCiteRepository
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.DataCitePrefix
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.DataCiteEvent
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.DataCiteActivity
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.DataCiteClientPrefix
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.DataCiteProviderPrefix
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.DataCiteTotals
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.Issn
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.datacite.models.FacetCount
    options:
      heading_level: 3
      show_source: false
