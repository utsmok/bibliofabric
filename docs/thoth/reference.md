---
title: Thoth API reference
---

# Thoth API reference

Generated from the source with mkdocstrings. Every name below is importable
from `bibliofabric.thoth`.

## Client

::: bibliofabric.thoth.ThothClient
    options:
      members:
        - works
        - books
        - publishers
        - graphql

## Settings

::: bibliofabric.thoth.ThothSettings

## Resources

::: bibliofabric.thoth.WorksResource
    options:
      members:
        - search
        - count
        - get
        - get_by_doi

::: bibliofabric.thoth.BooksResource
    options:
      members:
        - search
        - count
        - get_by_doi

::: bibliofabric.thoth.PublishersResource
    options:
      members:
        - search
        - count
        - get

## Sync twins

`ThothSyncClient`, `WorksSyncResource`, `BooksSyncResource`, and
`PublishersSyncResource` are the generated sync twins of the classes above,
with the same methods without `async` and `await`. See
[Async and sync clients](../guide/async-sync.md).

## Models

::: bibliofabric.thoth.ThothWork

::: bibliofabric.thoth.ThothImprint

::: bibliofabric.thoth.ThothPublication

::: bibliofabric.thoth.ThothContribution

::: bibliofabric.thoth.ThothPublisher

## Constants

::: bibliofabric.thoth.THOTH_API_BASE_URL

::: bibliofabric.thoth.THOTH_GRAPHQL_PATH
