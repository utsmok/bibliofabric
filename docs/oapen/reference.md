---
title: OAPEN API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.oapen.OapenClient
    options:
      members:
        - works
        - oai
        - request

The sync twin `OapenSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.oapen import
OapenSyncClient`.

## Settings

::: bibliofabric.oapen.OapenSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`search`, `get`, `iterate`, `collect`, `first`, `batch_get`); the tables
below list only what the resource adds or changes.

### WorksResource

::: bibliofabric.oapen.WorksResource
    options:
      members:
        - by_handle

The sync twin `WorksSyncResource` mirrors the resource method for method.

## Models

::: bibliofabric.oapen.OapenWork
    options:
      members: false

## Helpers

::: bibliofabric.oapen.filters
::: bibliofabric.oapen.normalize_handle
