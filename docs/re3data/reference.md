---
title: re3data API reference
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public import path; private plumbing stays out of the pages. The sync twins mirror every async resource under the suffixed name (`RepositoriesSyncResource`, `RepositorySyncResource`); their pages are identical, so they are not listed again here.

## Client

::: bibliofabric.re3data.Re3dataClient
    options:
      heading_level: 3
      show_source: false
      members:
        - repositories
        - repository
        - request

## Settings

::: bibliofabric.re3data.Re3dataSettings
    options:
      heading_level: 3
      show_source: false
      members:
        - max_requests_per_second
        - max_concurrency
        - cache_ttl

## Resources

::: bibliofabric.re3data.RepositoriesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.RepositoryResource
    options:
      heading_level: 3
      show_source: false

## Filters

::: bibliofabric.re3data.Re3dataFilters
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.re3data.RepositorySummary
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.Repository
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.RepositoryIdentifiers
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.RepositoryIdentifier
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.RepositoryContact
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.LocalizedName
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.Link
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.Subject
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.ContentType
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.Institution
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.InstitutionIdentifier
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.Policy
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.FunderIdentifier
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.FundingInformation
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.DatabaseAccess
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.DataAccess
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.License
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.DataUpload
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.Api
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.Syndication
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.MetadataStandard
    options:
      heading_level: 3
      show_source: false

## Helpers

::: bibliofabric.re3data.parse_repository_list
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.re3data.parse_repository
    options:
      heading_level: 3
      show_source: false
