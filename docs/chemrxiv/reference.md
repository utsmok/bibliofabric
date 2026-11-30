---
title: ChemRxiv API reference
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public
import path; private plumbing stays out of the pages. The sync twins mirror
every async resource under the suffixed name (`ItemsSyncResource`,
`CategoriesSyncResource`, `SubjectsSyncResource`, `LicensesSyncResource`,
`OaiPmhSyncResource`); their pages are identical, so they are not listed
again here.

## Client

::: bibliofabric.chemrxiv.ChemRxivClient
    options:
      heading_level: 3
      show_source: false
      members:
        - items
        - categories
        - subjects
        - licenses
        - oai
        - api_version
        - request

## Settings

::: bibliofabric.chemrxiv.ChemRxivSettings
    options:
      heading_level: 3
      show_source: false
      members:
        - max_requests_per_second
        - max_concurrency

## Resources

::: bibliofabric.chemrxiv.ItemsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.chemrxiv.CategoriesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.chemrxiv.SubjectsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.chemrxiv.LicensesResource
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.chemrxiv.Item
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.chemrxiv.Author
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.chemrxiv.Category
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.chemrxiv.Subject
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.chemrxiv.License
    options:
      heading_level: 3
      show_source: false

## Filters and helpers

::: bibliofabric.chemrxiv.ItemFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.chemrxiv.sort_token
    options:
      heading_level: 3
      show_source: false
