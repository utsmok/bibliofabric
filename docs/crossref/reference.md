# API reference

## Async client

::: bibliofabric.crossref._async.client
    options:
      members:
        - CrossrefClient

## Sync client

::: bibliofabric.crossref._sync.client
    options:
      members:
        - CrossrefSyncClient

## Settings

::: bibliofabric.crossref.config
    options:
      members:
        - CrossrefSettings
        - get_settings

## Async resources

::: bibliofabric.crossref._async.works
::: bibliofabric.crossref._async.journals
::: bibliofabric.crossref._async.funders
::: bibliofabric.crossref._async.members
::: bibliofabric.crossref._async.types
::: bibliofabric.crossref._async.prefixes
::: bibliofabric.crossref._async.licenses
::: bibliofabric.crossref._async.datacitations

## Sync resources

::: bibliofabric.crossref._sync.works
::: bibliofabric.crossref._sync.journals
::: bibliofabric.crossref._sync.funders
::: bibliofabric.crossref._sync.members
::: bibliofabric.crossref._sync.types
::: bibliofabric.crossref._sync.prefixes
::: bibliofabric.crossref._sync.licenses
::: bibliofabric.crossref._sync.datacitations

## Resource base classes

::: bibliofabric.crossref._async.dialect
::: bibliofabric.crossref._sync.dialect

## Dialects

::: bibliofabric.crossref.dialect

## Filters

::: bibliofabric.crossref.filters

## Models

::: bibliofabric.crossref.models.base
::: bibliofabric.crossref.models.work
::: bibliofabric.crossref.models.entities
::: bibliofabric.crossref.models.agency
::: bibliofabric.crossref.models.datacitation

## Exceptions

Exceptions are re-exported from bibliofabric; see its documentation for details. `bibliofabric.crossref` exports `APIError`, `AuthError`, `BibliofabricError`, `ConfigurationError`, `NetworkError`, `NotFoundError`, `RateLimitError`, `TimeoutError`, and `ValidationError`, plus `Page`.
