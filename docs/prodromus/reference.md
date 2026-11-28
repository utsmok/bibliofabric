# API reference

Generated from the source with mkdocstrings.

## Client

::: prodromus.ProdromusClient
    options:
      heading_level: 3
      show_source: false
      members:
        - details
        - published
        - funders
        - statistics

The sync client `ProdromusSyncClient` mirrors the async class method for
method.

## Route clients

::: prodromus.DetailsClient
    options:
      heading_level: 3
      show_source: false

::: prodromus.PublishedClient
    options:
      heading_level: 3
      show_source: false

::: prodromus.FundersClient
    options:
      heading_level: 3
      show_source: false

::: prodromus.StatisticsClient
    options:
      heading_level: 3
      show_source: false

## Unwrapper and status check

::: prodromus.ProdromusUnwrapper
    options:
      heading_level: 3
      show_source: false

::: prodromus.check_status
    options:
      heading_level: 3
      show_source: false

::: prodromus.message
    options:
      heading_level: 3
      show_source: false

## Settings

::: prodromus.ProdromusSettings
    options:
      heading_level: 3
      show_source: false

::: prodromus.get_settings
    options:
      heading_level: 3
      show_source: false

## Models

::: prodromus.Preprint
    options:
      heading_level: 3
      show_source: false

::: prodromus.PublishedArticle
    options:
      heading_level: 3
      show_source: false

::: prodromus.FunderDeclaration
    options:
      heading_level: 3
      show_source: false

::: prodromus.ContentStatistic
    options:
      heading_level: 3
      show_source: false

::: prodromus.UsageStatistic
    options:
      heading_level: 3
      show_source: false

## Path helpers

::: prodromus.date_range
    options:
      heading_level: 3
      show_source: false

::: prodromus.server_segment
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
