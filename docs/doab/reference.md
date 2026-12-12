---
title: DOAB API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.doab.DoabClient
    options:
      members:
        - works
        - oai
        - request

The sync twin `DoabSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.doab import
DoabSyncClient`.

## Settings

::: bibliofabric.doab.DoabSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`search`, `get`, `iterate`, `collect`, `first`, `batch_get`); the tables
below list only what the resource adds or changes.

### WorksResource

::: bibliofabric.doab.WorksResource
    options:
      members:
        - by_handle

The sync twin `WorksSyncResource` mirrors the resource method for method.

## Models

::: bibliofabric.doab.DoabWork
    options:
      members: false

## Helpers

::: bibliofabric.doab.filters
::: bibliofabric.doab.normalize_handle
