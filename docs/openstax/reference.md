---
title: OpenStax API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.openstax.OpenStaxClient
    options:
      members:
        - books
        - request

The sync twin `OpenStaxSyncClient` mirrors the client method for method
and exports from the same module: `from bibliofabric.openstax import
OpenStaxSyncClient`.

## Settings

::: bibliofabric.openstax.OpenStaxSettings
    options:
      members: []

## Resources

The books resource inherits the generic operations from
`bibliofabric.Resource` (`search`, `iterate`, `collect`, `first`, `count`,
`get`, `exists`). Only the members the client adds are shown here.

::: bibliofabric.openstax.BooksResource
    options:
      members:
        - get
        - by_slug

## Filters

::: bibliofabric.openstax.BookFilters
    options:
      members: []

## Models

::: bibliofabric.openstax.Book
    options:
      members:
        - author_names
        - slug_value
        - locale_value

::: bibliofabric.openstax.BookAuthor
    options:
      members: []
