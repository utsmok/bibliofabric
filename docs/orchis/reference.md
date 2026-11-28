# API reference

Generated from the source with mkdocstrings.

## Client

::: orchis.OrchisClient
    options:
      heading_level: 3
      show_source: false
      members:
        - record
        - person
        - activities
        - expanded_search
        - search
        - default_headers
        - request

## Sync client

::: orchis.OrchisSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - record
        - person
        - activities
        - expanded_search
        - search
        - default_headers
        - request

## Settings

::: orchis.OrchisSettings
    options:
      heading_level: 3
      show_source: false

::: orchis.get_settings
    options:
      heading_level: 3
      show_source: false

## Resource clients

Each resource client inherits the generic operations of `bibliofabric.ResourceClient` where the ORCID routes can serve them. The record-bound clients (`RecordClient`, `PersonClient`, `ActivitiesClient`) support `get()` and `exists()`; their inherited `search()`, `iterate()`, `collect()`, `first()`, and `count()` raise `ConfigurationError`, because every ORCID route is bound to one ORCID iD. The search clients (`ExpandedSearchClient`, `SolrSearchClient`) support `search()`, `iterate()`, `collect()`, `first()`, and `count()`; their `get()` and `exists()` raise `ConfigurationError`. `batch_get()` is disabled on every resource client (`batch_size = 0`), and both search clients require a non-blank `query`. Only the members that ORCID adds are shown here.

::: orchis._async.resources.RecordClient
    options:
      heading_level: 3
      show_source: false
      members:
        - representation

::: orchis._async.resources.PersonClient
    options:
      heading_level: 3
      show_source: false

::: orchis._async.resources.ActivitiesClient
    options:
      heading_level: 3
      show_source: false

::: orchis._async.resources.ExpandedSearchClient
    options:
      heading_level: 3
      show_source: false

::: orchis._async.resources.SolrSearchClient
    options:
      heading_level: 3
      show_source: false

::: orchis._async.resources.OrchisResourceClient
    options:
      heading_level: 3
      show_source: false
      members:
        - normalize_id
        - item_path
        - exists

## Values and helpers

::: orchis.models.values.TextValue
    options:
      heading_level: 3
      show_source: false

::: orchis.models.values.IntValue
    options:
      heading_level: 3
      show_source: false

::: orchis.models.common.FuzzyDate
    options:
      heading_level: 3
      show_source: false

::: orchis.text
    options:
      heading_level: 3
      show_source: false

## Dialect

::: orchis.dialect
    options:
      heading_level: 3
      show_source: false

## Unwrapper

::: orchis.OrchisUnwrapper
    options:
      heading_level: 3
      show_source: false
