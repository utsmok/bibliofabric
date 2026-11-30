---
title: DBLP API reference
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public import path; private plumbing stays out of the pages. The sync twins mirror every async resource under the suffixed name (`PublicationsSyncResource`, `RecordsSyncResource`, and so on); their pages are identical, so they are not listed again here.

## Client

::: bibliofabric.dblp.DblpClient
    options:
      heading_level: 3
      show_source: false
      members:
        - publications
        - authors
        - venues
        - records
        - request

## Settings

::: bibliofabric.dblp.DblpSettings
    options:
      heading_level: 3
      show_source: false
      members:
        - max_requests_per_second
        - max_concurrency

## Resources

::: bibliofabric.dblp.PublicationsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.AuthorsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.VenuesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.RecordsResource
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.dblp.Publication
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.Author
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.Venue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.PublicationRecord
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.AuthorRef
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.PersonNote
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.Completion
    options:
      heading_level: 3
      show_source: false

## Helpers

::: bibliofabric.dblp.record_key
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.dblp.parse_record
    options:
      heading_level: 3
      show_source: false
