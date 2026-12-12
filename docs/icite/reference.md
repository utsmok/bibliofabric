---
title: "iCite API reference"
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.icite.ICiteClient
    options:
      members:
        - pubs
        - request

The sync twin `ICiteSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.icite import ICiteSyncClient`.

## Settings

::: bibliofabric.icite.ICiteSettings
    options:
      members: []

## Resources

The resource inherits the single-record operations from
`bibliofabric.Resource` (`get`, `exists`). The list operations raise
`ConfigurationError` because iCite has no route for them.

::: bibliofabric.icite.PubsResource
    options:
      members:
        - batch_get_by_pmid

## Models

The models live in `bibliofabric.icite.models` and are re-exported from
the top-level package. They are plain Pydantic models with
`extra="allow"`; every field is optional.

::: bibliofabric.icite.models.Publication
    options:
      members: []

::: bibliofabric.icite.models.Author
    options:
      members: []
