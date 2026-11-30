---
title: "BASE API reference"
---

# BASE API reference

Generated from the source with mkdocstrings. Every name below is importable
from `bibliofabric.base`; nested value models stay importable from
`bibliofabric.base.models`.

## Client

::: bibliofabric.base.BaseClient
    options:
      members:
        - documents
        - repositories

## Settings

::: bibliofabric.base.BaseSettings

## Resources

::: bibliofabric.base.DocumentsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists

::: bibliofabric.base.RepositoriesResource
    options:
      members:
        - list
        - profile

## Sync twins

`BaseSyncClient`, `DocumentsSyncResource`, and `RepositoriesSyncResource`
are the generated sync twins of the classes above, with the same methods
without `async` and `await`. See
[Async and sync clients](../guide/async-sync.md).

## Models

::: bibliofabric.base.Document

::: bibliofabric.base.Repository

::: bibliofabric.base.RepositoryProfile

## Constants

::: bibliofabric.base.SORT_FIELDS

::: bibliofabric.base.FACET_FIELDS

::: bibliofabric.base.BASE_DIALECT
