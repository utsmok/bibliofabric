---
title: "Yiigle API reference"
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.yiigle.YiigleClient
    options:
      members:
        - works
        - request

The sync twin `YiigleSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.yiigle import YiigleSyncClient`.

## Settings

::: bibliofabric.yiigle.YiigleSettings
    options:
      members: []

## Resources

The resource inherits the list operations from `bibliofabric.Resource`
(`search`, `first`, `count`, `iterate`, `collect`). `get` and `exists`
raise `ConfigurationError` because the endpoint has no record route.

::: bibliofabric.yiigle.WorksResource
    options:
      members:
        - facets

## Models

The model lives in `bibliofabric.yiigle.models` and is re-exported from
the top-level package. It is a plain Pydantic model with `extra="allow"`;
every field holds its default when the row lacks the key.

::: bibliofabric.yiigle.models.YiigleArticle
    options:
      members:
        - landing_url

## Helpers

::: bibliofabric.yiigle.search_terms
    options:
      members: []

::: bibliofabric.yiigle.article_url
    options:
      members: []
