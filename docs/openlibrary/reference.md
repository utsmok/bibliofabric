---
title: Open Library API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.openlibrary.OpenLibraryClient
    options:
      members:
        - works
        - editions
        - authors
        - books
        - subjects
        - covers
        - request

The sync twin `OpenLibrarySyncClient` mirrors the client method for method
and exports from the same module: `from bibliofabric.openlibrary import
OpenLibrarySyncClient`.

## Settings

::: bibliofabric.openlibrary.OpenLibrarySettings
    options:
      members: []

## Resources

Each record resource inherits the generic operations from
`bibliofabric.Resource` (`get`, `exists`, and, on the search-backed
resources, `search`, `iterate`, `collect`, `first`, `count`). Only the
members the client changes or adds are shown here.

::: bibliofabric.openlibrary.WorksResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - editions

::: bibliofabric.openlibrary.AuthorsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - works

::: bibliofabric.openlibrary.EditionsResource
    options:
      members: []

::: bibliofabric.openlibrary.BooksResource
    options:
      members: []

::: bibliofabric.openlibrary.SubjectsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count

::: bibliofabric.openlibrary.CoversResource
    options:
      members:
        - by_isbn
        - by_cover_id
        - by_edition_olid
        - by_author_id
        - cover_url
        - download

## Models

::: bibliofabric.openlibrary.Work
    options:
      members: []

::: bibliofabric.openlibrary.Edition
    options:
      members: []

::: bibliofabric.openlibrary.Author
    options:
      members: []

::: bibliofabric.openlibrary.Subject
    options:
      members: []

::: bibliofabric.openlibrary.SubjectWork
    options:
      members: []

## Helpers

::: bibliofabric.openlibrary.normalize_olid

::: bibliofabric.openlibrary.normalize_subject_slug

::: bibliofabric.openlibrary.WorkFilters
    options:
      members: []

::: bibliofabric.openlibrary.AuthorFilters
    options:
      members: []

::: bibliofabric.openlibrary.SubjectFilters
    options:
      members: []
