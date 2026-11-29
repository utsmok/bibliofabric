# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.rxiv.RxivClient
    options:
      heading_level: 3
      show_source: false
      members:
        - details
        - published
        - funders
        - statistics

The sync client `RxivSyncClient` mirrors the async class method for
method.

## Route clients

::: bibliofabric.rxiv.DetailsClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.PublishedClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.FundersClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.StatisticsClient
    options:
      heading_level: 3
      show_source: false

## Unwrapper and status check

::: bibliofabric.rxiv.RxivUnwrapper
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.check_status
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.message
    options:
      heading_level: 3
      show_source: false

## Settings

::: bibliofabric.rxiv.RxivSettings
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.get_settings
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.rxiv.Preprint
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.PublishedArticle
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.FunderDeclaration
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.ContentStatistic
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.UsageStatistic
    options:
      heading_level: 3
      show_source: false

## Path helpers

::: bibliofabric.rxiv.date_range
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.server_segment
    options:
      heading_level: 3
      show_source: false

## Constants

| Name | Value | Meaning |
|---|---|---|
| `BIORXIV_API_BASE_URL` | `https://api.biorxiv.org` | Base URL; it serves bioRxiv and medRxiv |
| `SERVERS` | `biorxiv`, `medrxiv` | The two preprint servers |
| `DETAILS_PAGE_SIZE` | 30 | Records per page of the `details` routes |
| `PUBLISHED_PAGE_SIZE` | 100 | Records per page of the other list routes |
| `STATISTICS_INTERVALS` | `m`, `y` | Intervals of the statistics routes |
