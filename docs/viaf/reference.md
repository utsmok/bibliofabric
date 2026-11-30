---
title: "VIAF API reference"
---

# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.viaf.ViafClient
    options:
      heading_level: 3
      show_source: false
      members:
        - clusters
        - brief_clusters
        - suggest

The sync client `ViafSyncClient` and its `*SyncResource` twins mirror the
async classes method for method.

## Cluster resource

::: bibliofabric.viaf.ClustersResource
    options:
      heading_level: 3
      show_source: false

## Brief cluster resource

::: bibliofabric.viaf.BriefClustersResource
    options:
      heading_level: 3
      show_source: false

## AutoSuggest resource

::: bibliofabric.viaf.SuggestResource
    options:
      heading_level: 3
      show_source: false

## CQL helper

::: bibliofabric.viaf.cql
    options:
      heading_level: 3
      show_source: false

## Settings

::: bibliofabric.viaf.ViafSettings
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.viaf.ViafCluster
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.ViafBriefCluster
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.ViafSuggestion
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.ViafExplain
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.ViafVariant
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.ViafTitles
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.ViafSource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.ViafFixed
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.ViafHistoryEntry
    options:
      heading_level: 3
      show_source: false

## Parsers

::: bibliofabric.viaf.parse_cluster
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.parse_search_response
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.viaf.parse_explain
    options:
      heading_level: 3
      show_source: false

## Constants

| Name | Value | Meaning |
|---|---|---|
| `VIAF_API_BASE_URL` | `https://viaf.org/viaf` | Base URL of the lookup and search routes |
| `VIAF_DEFAULT_PAGE_SIZE` | 10 | Default and largest `page_size` of a full cluster search |
| `VIAF_MAX_PAGE_SIZE` | 10 | Server clamp on `maximumRecords` for the full schema |
| `VIAF_BRIEF_DEFAULT_PAGE_SIZE` | 100 | Default and largest `page_size` of a BriefVIAF search |
| `VIAF_BRIEF_MAX_PAGE_SIZE` | 100 | Server clamp on `maximumRecords` for BriefVIAF |
| `VIAF_SORT_KEY` | `holdingscount` | The only `sort` value the server accepts |
