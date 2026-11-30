---
title: "NASA ADS API reference"
---

# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.nasads.NasAdsClient
    options:
      heading_level: 3
      show_source: false
      members:
        - records
        - tokens
        - exports
        - request

## Sync client

::: bibliofabric.nasads.NasAdsSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - records
        - tokens
        - exports
        - request

The sync twins of the resource clients are exported from the package root
(`RecordsSyncResource`, `TokensSyncResource`, `ExportsSyncResource`). They
mirror the async resource clients method for method.

## Settings

::: bibliofabric.nasads.NasAdsSettings
    options:
      heading_level: 3
      show_source: false

## Resource clients

Each resource client inherits the generic operations from
`bibliofabric.Resource` (`get`, `search`, `iterate`, `collect`, `first`,
`count`, `batch_get`) through the client's internal `NasAdsResource` base.
Only class-specific members are shown here; `records.exists` and
`records.batch_get`, and every inherited operation of `tokens` and
`exports` except the ones listed, raise `ConfigurationError`.

::: bibliofabric.nasads.RecordsResource
    options:
      heading_level: 3
      show_source: false
      members:
        - search
        - iterate
        - count
        - get
        - bigquery

::: bibliofabric.nasads.TokensResource
    options:
      heading_level: 3
      show_source: false
      members:
        - parse

::: bibliofabric.nasads.ExportsResource
    options:
      heading_level: 3
      show_source: false
      members:
        - export
        - csl
        - custom
        - single

## Filter models

The filter model dumps into one `fq` entry per set field and allows extra
fields.

::: bibliofabric.nasads.filters.RecordFilters
    options:
      heading_level: 3
      show_source: false

## Dialect and helpers

::: bibliofabric.nasads.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - NASADS_API_BASE_URL
        - NASADS_MAX_PAGE_SIZE
        - MAX_BIBCODES_PER_REQUEST
        - DEFAULT_SELECT_FIELDS

::: bibliofabric.nasads.unwrapper.NasAdsUnwrapper
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.nasads.models.Doc
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.nasads.models.Token
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.nasads.models.TokenAnalysis
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.nasads.models.ExportResult
    options:
      heading_level: 3
      show_source: false
