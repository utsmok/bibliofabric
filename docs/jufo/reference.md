---
title: JUFO API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.jufo.JufoClient
    options:
      members:
        - channels
        - journals
        - book_publishers
        - conferences
        - request

The sync twin `JufoSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.jufo import JufoSyncClient`.

## Settings

::: bibliofabric.jufo.JufoSettings
    options:
      members: []

## Resources

Each resource inherits the generic list operations from
`bibliofabric.Resource` (`search`, `iterate`, `collect`, `first`). Only
the members that JUFO changes or adds are shown here.

::: bibliofabric.jufo.ChannelsResource
    options:
      members:
        - get
        - exists
        - search

::: bibliofabric.jufo.JournalsResource
    options:
      members:
        - by_issn

::: bibliofabric.jufo.BookPublishersResource
    options:
      members:
        - by_isbn_prefix

::: bibliofabric.jufo.ConferencesResource
    options:
      members:
        - by_issn
        - by_abbreviation

## Filters

The filter models live in `bibliofabric.jufo.filters` and are re-exported
from the top-level package. They forbid extra fields, because the API
silently ignores unknown parameters.

::: bibliofabric.jufo.filters.ChannelFilters
    options:
      members: []

::: bibliofabric.jufo.filters.JournalFilters
    options:
      members: []

::: bibliofabric.jufo.filters.BookPublisherFilters
    options:
      members: []

::: bibliofabric.jufo.filters.ConferenceFilters
    options:
      members: []

::: bibliofabric.jufo.filters.require_issn
::: bibliofabric.jufo.filters.require_isbn_prefix
::: bibliofabric.jufo.filters.require_abbreviation

## Models

The models live in `bibliofabric.jufo.models` and are re-exported from the
top-level package. They are plain Pydantic models with `extra="allow"`.

::: bibliofabric.jufo.models.Channel
    options:
      members:
        - isbn_prefixes
        - level_history

::: bibliofabric.jufo.models.ChannelHit
    options:
      members: []
