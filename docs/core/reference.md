---
title: CORE API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.core.CoreClient
    options:
      members:
        - works
        - outputs
        - journals
        - data_providers
        - discovery
        - recommendations
        - request
        - last_rate_limit_headers

The sync twin `CoreSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.core import CoreSyncClient`.

## Settings

::: bibliofabric.core.CoreSettings
    options:
      members: []

## Resources

Each search resource inherits the generic operations from
`bibliofabric.Resource` (`get`, `search`, `iterate`, `collect`, `first`,
`count`). Only the members that the client adds or changes are shown here.

::: bibliofabric.core.WorksResource
    options:
      members:
        - stats
        - outputs
        - tei
        - download
        - search_post
        - aggregate

::: bibliofabric.core.OutputsResource
    options:
      members:
        - stats
        - history
        - raw
        - download
        - search_post
        - aggregate

::: bibliofabric.core.JournalsResource
    options:
      members:
        - stats
        - search_post
        - aggregate

::: bibliofabric.core.DataProvidersResource
    options:
      members:
        - stats
        - stats_history
        - outputs
        - search_post
        - aggregate

::: bibliofabric.core.DiscoveryResource
    options:
      members:
        - find

::: bibliofabric.core.RecommendationsResource
    options:
      members:
        - find

## Models

::: bibliofabric.core.Work
    options:
      members: []

::: bibliofabric.core.Output
    options:
      members: []

::: bibliofabric.core.Journal
    options:
      members: []

::: bibliofabric.core.DataProvider
    options:
      members: []

::: bibliofabric.core.DiscoveryResult
    options:
      members: []
