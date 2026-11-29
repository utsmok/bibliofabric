---
title: "bioRxiv and medRxiv API reference"
---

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

::: bibliofabric.rxiv.DetailsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.PublishedResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.FundersResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.rxiv.StatisticsResource
    options:
      heading_level: 3
      show_source: false

## Settings

::: bibliofabric.rxiv.RxivSettings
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
