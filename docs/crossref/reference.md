---
title: "Crossref API reference"
---

# API reference

The public surface lives in `bibliofabric.crossref`. Everything below is
importable from there; deeper modules are implementation details.

## Client

::: bibliofabric.crossref.CrossrefClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.CrossrefSyncClient
    options:
      heading_level: 3
      show_source: false

`CrossrefSyncClient` is the generated sync twin of `CrossrefClient`: same
constructor, same resource attributes, same method signatures without
`async`/`await`. The resource classes below have matching `...SyncResource`
twins.

## Settings

::: bibliofabric.crossref.CrossrefSettings
    options:
      heading_level: 3
      show_source: false

## Resources

::: bibliofabric.crossref.WorksResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.FunderWorksResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.FundersResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.JournalsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.MembersResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.TypesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.PrefixesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.LicensesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.DataCitationsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.RetractionWatchResource
    options:
      heading_level: 3
      show_source: false

## Filters

::: bibliofabric.crossref.WorksFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.FunderFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.MemberFilters
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.crossref.Work
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.DataCitation
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.RetractionWatchRecord
    options:
      heading_level: 3
      show_source: false

The remaining models (`Agency`, `Journal`, `Funder`, `Member`, `Prefix`,
`License`, `LicenseRef`, `FunderRef`, `Contributor`, `UpdateTo`,
`WorkAgency`, `CrossrefDate`, `CrossrefType`, `IssnType`,
`DataCitationEnd`) are imported from `bibliofabric.crossref` and documented
through the resource and model fields above.

## Helpers

::: bibliofabric.crossref.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - CrossrefDialect
        - CrossrefOffsetDialect
        - CrossrefUnpagedDialect
        - serialize_filters
        - split_sort

::: bibliofabric.crossref.parse_retraction_watch
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.iter_retraction_watch_rows
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.crossref.group_retractions_by_doi
    options:
      heading_level: 3
      show_source: false
