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

## v2 resources

The v2 surface hangs off `JufoClient.v2` and validates into the
`V2Channel` model. Only the members the v2 resources change or add are
shown here; they inherit `search`, `iterate`, `collect`, and `first` from
`bibliofabric.Resource`.

::: bibliofabric.jufo.V2SearchResource
    options:
      members:
        - by_issn
        - by_isbn_prefix
        - by_abbreviation

::: bibliofabric.jufo.V2ChannelsResource
    options:
      members:
        - get
        - exists

## v2 filters

::: bibliofabric.jufo.filters.V2SearchFilters
    options:
      members: []

::: bibliofabric.jufo.filters.require_modified_date

## Dump reader

::: bibliofabric.jufo.iter_dump_records

## Models

The models live in `bibliofabric.jufo.models` and are re-exported from the
top-level package. They are plain Pydantic models with `extra="allow"`;
the `V2Channel` family ignores unknown keys instead, because the upstream
adds v2 fields between minor versions.

::: bibliofabric.jufo.models.Channel
    options:
      members:
        - isbn_prefixes
        - level_history

::: bibliofabric.jufo.models.ChannelHit
    options:
      members: []

::: bibliofabric.jufo.V2Channel
    options:
      members: []

::: bibliofabric.jufo.IdentifiedObject
    options:
      members: []

::: bibliofabric.jufo.V2External
    options:
      members: []

::: bibliofabric.jufo.V2License
    options:
      members: []

::: bibliofabric.jufo.V2OAInfo
    options:
      members: []
