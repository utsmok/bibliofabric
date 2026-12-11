---
title: HK-dir kanalregister API reference
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public import path; private plumbing stays out of the pages. The sync twins mirror every async resource under the suffixed name (`HkdirSyncClient`, `JournalsSyncResource`, and so on); their pages are identical, so they are not listed again here.

## Client

::: bibliofabric.hkdir.HkdirClient
    options:
      heading_level: 3
      show_source: false
      members:
        - publishers
        - journals
        - publisher_levels
        - journal_levels
        - request

## Settings

::: bibliofabric.hkdir.HkdirSettings
    options:
      heading_level: 3
      show_source: false
      members:
        - max_requests_per_second
        - max_concurrency
        - cache_ttl

## Resources

::: bibliofabric.hkdir.PublishersResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.hkdir.JournalsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.hkdir.PublisherLevelsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.hkdir.JournalLevelsResource
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.hkdir.Publisher
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.hkdir.Journal
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.hkdir.PublisherLevel
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.hkdir.JournalLevel
    options:
      heading_level: 3
      show_source: false

## Query filters

::: bibliofabric.hkdir.DbhFilter
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.hkdir.DbhFilterSet
    options:
      heading_level: 3
      show_source: false

## Bulk CSV reader

::: bibliofabric.hkdir.iter_table_csv
    options:
      heading_level: 3
      show_source: false
