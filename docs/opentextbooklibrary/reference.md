---
title: Open Textbook Library API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.opentextbooklibrary.OpenTextbookLibraryClient
    options:
      members:
        - textbooks
        - subjects
        - request

The sync twin `OpenTextbookLibrarySyncClient` mirrors the client method for
method and exports from the same module:
`from bibliofabric.opentextbooklibrary import OpenTextbookLibrarySyncClient`.

## Settings

::: bibliofabric.opentextbooklibrary.OpenTextbookLibrarySettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`, `count`). Only the members
that the client changes or adds are shown here.

::: bibliofabric.opentextbooklibrary.TextbooksResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - by_subject
        - marc

::: bibliofabric.opentextbooklibrary.SubjectsResource
    options:
      members:
        - search
        - iterate

## Models

The models live in `bibliofabric.opentextbooklibrary.models` and are
re-exported from the top-level package. They are plain Pydantic models with
`extra="allow"` and optional fields.

::: bibliofabric.opentextbooklibrary.models.Textbook
    options:
      members: []

::: bibliofabric.opentextbooklibrary.models.TextbookContributor
    options:
      members: []

::: bibliofabric.opentextbooklibrary.models.TextbookFormat
    options:
      members: []

::: bibliofabric.opentextbooklibrary.models.TextbookPublisher
    options:
      members: []

::: bibliofabric.opentextbooklibrary.models.TextbookReview
    options:
      members: []

::: bibliofabric.opentextbooklibrary.models.TextbookSubject
    options:
      members: []

::: bibliofabric.opentextbooklibrary.models.Subject
    options:
      members: []

## Filters

::: bibliofabric.opentextbooklibrary.TextbookFilters
    options:
      members: []

## Helpers

The module constants `OTL_API_BASE_URL`, `OTL_PAGE_SIZE`, `ORDER_FIELDS`,
`LICENSE_VALUES`, and `FORMAT_VALUES` live in
`bibliofabric.opentextbooklibrary.dialect`.
