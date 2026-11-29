---
title: DOAJ API reference
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public import path; private plumbing stays out of the pages. The sync twins mirror every async resource under the suffixed name (`JournalsSyncResource`, `ArticlesSyncResource`); their pages are identical, so they are not listed again here.

## Client

::: bibliofabric.doaj.DoajClient
    options:
      heading_level: 3
      show_source: false
      members:
        - journals
        - articles
        - request

## Settings

::: bibliofabric.doaj.DoajSettings
    options:
      heading_level: 3
      show_source: false
      members:
        - max_requests_per_second
        - max_concurrency

## Resources

::: bibliofabric.doaj.JournalsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doaj.ArticlesResource
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.doaj.Journal
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doaj.Article
    options:
      heading_level: 3
      show_source: false

## Query helpers

::: bibliofabric.doaj.issn_query
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doaj.doi_query
    options:
      heading_level: 3
      show_source: false

## Journal CSV export

::: bibliofabric.doaj.iter_journal_csv
    options:
      heading_level: 3
      show_source: false
