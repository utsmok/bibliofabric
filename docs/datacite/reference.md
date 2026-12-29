---
title: DataCite API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.datacite.DataCiteClient
    options:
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
        - request

The sync twin `DataCiteSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.datacite import
DataCiteSyncClient`.

## Settings

::: bibliofabric.datacite.DataCiteSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`;
`batch_get` is disabled). Only the members that DataCite changes or adds
are shown here.

::: bibliofabric.datacite.DoisResource
    options:
      members:
        - by_related_identifier
        - activities

::: bibliofabric.datacite.ActivitiesResource
    options:
      members: []

::: bibliofabric.datacite.ClientsResource
    options:
      members:
        - activities
        - dois
        - totals

::: bibliofabric.datacite.ProvidersResource
    options:
      members:
        - activities
        - dois
        - totals

::: bibliofabric.datacite.RepositoriesResource
    options:
      members:
        - dois

::: bibliofabric.datacite.PrefixesResource
    options:
      members:
        - dois
        - totals

::: bibliofabric.datacite.ClientPrefixesResource
    options:
      members: []

::: bibliofabric.datacite.ProviderPrefixesResource
    options:
      members: []

::: bibliofabric.datacite.EventsResource
    options:
      members: []

::: bibliofabric.datacite.GraphqlResource
    options:
      members:
        - query

## Models

Record models live in `bibliofabric.datacite.models` and re-export from the
top-level package (`from bibliofabric.datacite import DataCiteDoi, ...`).
They are plain Pydantic models; nested value models stay importable from
`bibliofabric.datacite.models`.

::: bibliofabric.datacite.models.DataCiteDoi
    options:
      members: []

::: bibliofabric.datacite.models.DataCiteClientRecord
    options:
      members: []

::: bibliofabric.datacite.models.DataCiteProvider
    options:
      members: []

::: bibliofabric.datacite.models.DataCiteRepository
    options:
      members: []

::: bibliofabric.datacite.models.DataCitePrefix
    options:
      members: []

::: bibliofabric.datacite.models.DataCiteEvent
    options:
      members: []

::: bibliofabric.datacite.models.DataCiteActivity
    options:
      members: []

::: bibliofabric.datacite.models.DataCiteClientPrefix
    options:
      members: []

::: bibliofabric.datacite.models.DataCiteProviderPrefix
    options:
      members: []

::: bibliofabric.datacite.models.DataCiteTotals
    options:
      members: []

## Filters

Every filter model dumps with `by_alias=True` into DataCite hyphenated keys
and allows extra fields. Filter values serialize through
`bibliofabric.filters.serialize_filter_params`: sequences join with commas
(DataCite's OR) and booleans lowercase.

::: bibliofabric.datacite.DoiFilters
    options:
      members: []

::: bibliofabric.datacite.ClientFilters
    options:
      members: []

::: bibliofabric.datacite.ProviderFilters
    options:
      members: []

::: bibliofabric.datacite.RepositoryFilters
    options:
      members: []

::: bibliofabric.datacite.PrefixFilters
    options:
      members: []

::: bibliofabric.datacite.ClientPrefixFilters
    options:
      members: []

::: bibliofabric.datacite.ProviderPrefixFilters
    options:
      members: []

::: bibliofabric.datacite.EventFilters
    options:
      members: []

## Helpers

The module constants `DATACITE_API_BASE_URL`, `DATACITE_MAX_PAGE_SIZE`,
`DATACITE_MAX_NUMBERED_RESULTS`, `DATACITE_SORT_OPTIONS` (`/dois`),
`DATACITE_ACCOUNT_SORT_OPTIONS` (`/clients`, `/providers`,
`/repositories`, `/prefixes`), and `DATACITE_EVENT_SORT_OPTIONS`
(`/events`) all export from `bibliofabric.datacite`.

::: bibliofabric.datacite.resource_ids
    options:
      members: []
