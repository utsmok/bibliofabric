---
title: "NSSD API reference"
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.nssd.NssdClient
    options:
      members:
        - works
        - request

The sync twin `NssdSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.nssd import NssdSyncClient`.

## Settings

::: bibliofabric.nssd.NssdSettings
    options:
      members: []

## Resources

The resource inherits the list operations from `bibliofabric.Resource`
(`search`, `first`, `count`, `iterate`, `collect`). `get` and `exists`
raise `ConfigurationError` because the endpoint has no record route.

::: bibliofabric.nssd.WorksResource
    options:
      members: []

## Models

The model lives in `bibliofabric.nssd.models` and is re-exported from the
top-level package. It is a plain Pydantic model with `extra="allow"`;
every field holds its default when the row lacks the key.

::: bibliofabric.nssd.models.NssdArticle
    options:
      members:
        - authors
        - url

## Helpers

::: bibliofabric.nssd.search_expression
    options:
      members: []

::: bibliofabric.nssd.is_expression
    options:
      members: []

::: bibliofabric.nssd.article_url
    options:
      members: []
