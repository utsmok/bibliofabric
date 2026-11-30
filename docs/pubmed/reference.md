---
title: "PubMed API reference"
---

# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.pubmed.PubmedClient
    options:
      heading_level: 3
      show_source: false
      members:
        - ids
        - summaries
        - records
        - links
        - info

The sync client `PubmedSyncClient` mirrors the async classes method for
method, with `IdsSyncResource`, `SummariesSyncResource`, `RecordsSyncResource`,
`LinksSyncResource`, and `InfoSyncResource` on the same attributes.

## Settings

::: bibliofabric.pubmed.PubmedSettings
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.pubmed.Uid
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.pubmed.Summary
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.pubmed.SummaryReference
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.pubmed.PubmedArticle
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.pubmed.DbInfo
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.pubmed.LinkSet
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.pubmed.IdUrlSet
    options:
      heading_level: 3
      show_source: false
