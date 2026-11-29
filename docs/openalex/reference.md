---
title: "OpenAlex API reference"
---

# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.openalex.OpenAlexClient
    options:
      heading_level: 3
      show_source: false
      members:
        - works
        - authors
        - sources
        - institutions
        - topics
        - keywords
        - publishers
        - funders
        - awards
        - locations
        - links
        - autocomplete
        - rate_limit
        - request
        - _on_response
        - _last_rate_limit_headers
        - _is_retryable

## Sync client

::: bibliofabric.openalex.OpenAlexSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - works
        - authors
        - sources
        - institutions
        - topics
        - keywords
        - publishers
        - funders
        - awards
        - locations
        - links
        - autocomplete
        - rate_limit
        - request
        - _on_response
        - _last_rate_limit_headers
        - _is_retryable

The sync twins of the resource clients are exported from the package root
(`WorksSyncClient`, `AuthorsSyncClient`, and so on). They mirror the
async resource clients method for method.

## Settings

::: bibliofabric.openalex.OpenAlexSettings
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.config.get_settings
    options:
      heading_level: 3
      show_source: false

## Resource clients

Each resource client inherits the generic operations from
`bibliofabric.Resource` (`get`, `search`, `iterate`,
`collect`, `first`, `count`, `batch_get`) through the client's internal
`OpenAlexResource` base. Only class-specific members are
shown here.

::: bibliofabric.openalex.WorksResource
    options:
      heading_level: 3
      show_source: false
      members:
        - search
        - search_scoped
        - sample
        - batch_get_by_doi
        - batch_get
        - citing
        - referenced
        - oa_pdf_urls

::: bibliofabric.openalex.AuthorsResource
    options:
      heading_level: 3
      show_source: false
      members:
        - batch_get

::: bibliofabric.openalex.LocationsResource
    options:
      heading_level: 3
      show_source: false
      members:
        - _normalize_id

::: bibliofabric.openalex.LinksResource
    options:
      heading_level: 3
      show_source: false
      members:
        - origin
        - target

## Filter models

Every filter model dumps with `by_alias=True` into OpenAlex dot-notation
keys and allows extra fields.

::: bibliofabric.openalex.filters.WorksFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.AuthorsFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.SourcesFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.InstitutionsFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.TopicsFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.KeywordsFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.PublishersFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.FundersFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.AwardsFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.LocationsFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.filters.LinksFilters
    options:
      heading_level: 3
      show_source: false

## Dialect and helpers

::: bibliofabric.openalex.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - OPENALEX_API_BASE_URL
        - MAX_OR_VALUES
        - MAX_BASIC_PAGING_RESULTS
        - MAX_SAMPLE_SIZE

## Shared resource helpers

Every OpenAlex resource adds `sample(sample_size)`, `group_by(field)`, and
`iterate_group_by(field)` on top of the common operations. The [works
page](usage/works.md) shows them with their corpus and pagination options.

::: bibliofabric.openalex.reconstruct_abstract
    options:
      heading_level: 3
      show_source: false

## Models

Entity models live in `bibliofabric.openalex.models` and re-export from the top-level
package (`from bibliofabric.openalex import Work, Author, ...`). They are plain Pydantic
models; see the source for the full field list.

::: bibliofabric.openalex.models.Work
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.models.GroupByBucket
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.models.AutocompleteResult
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.models.RateLimitStatus
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.models.LocationRecord
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openalex.models.Link
    options:
      heading_level: 3
      show_source: false
