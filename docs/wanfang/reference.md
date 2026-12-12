---
title: "Wanfang API reference"
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.wanfang.WanfangClient
    options:
      members:
        - works
        - request

The sync twin `WanfangSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.wanfang import WanfangSyncClient`.

## Settings

::: bibliofabric.wanfang.WanfangSettings
    options:
      members: []

## Resources

The resource inherits the list operations from `bibliofabric.Resource`
(`search`, `first`, `count`, `iterate`, `collect`) and implements `get`
through the document route. A PQ query expression is required on every
list call.

::: bibliofabric.wanfang.WorksResource
    options:
      members:
        - get

## Models

The model lives in `bibliofabric.wanfang.models` and is re-exported from
the top-level package. It accepts both wire shapes of the API (the
documented `fields` map and the plain shape the live API serves) and
keeps the full field map in `fields`; anything the typed fields do not
cover lands in `model_extra`.

::: bibliofabric.wanfang.models.WanfangWork
    options:
      members:
        - url

::: bibliofabric.wanfang.models.WanfangFilters
    options:
      members:
        - to_api

## Helpers

::: bibliofabric.wanfang.sort_request
    options:
      members: []

::: bibliofabric.wanfang.field_value
    options:
      members: []

::: bibliofabric.wanfang.work_url
    options:
      members: []
