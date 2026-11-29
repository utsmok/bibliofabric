# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.orcid.OrcidClient
    options:
      heading_level: 3
      show_source: false
      members:
        - record
        - person
        - activities
        - expanded_search
        - search
        - _default_headers
        - request

## Sync client

::: bibliofabric.orcid.OrcidSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - record
        - person
        - activities
        - expanded_search
        - search
        - _default_headers
        - request

## Settings

::: bibliofabric.orcid.OrcidSettings
    options:
      heading_level: 3
      show_source: false

## Resource clients

Each resource client inherits the generic operations of `bibliofabric.Resource` where the ORCID routes can serve them. The record-bound clients (`RecordResource`, `PersonResource`, `ActivitiesResource`) support `get()` and `exists()`; their inherited `search()`, `iterate()`, `collect()`, `first()`, and `count()` raise `ConfigurationError`, because every ORCID route is bound to one ORCID iD. The search clients (`ExpandedSearchResource`, `SolrSearchResource`) support `search()`, `iterate()`, `collect()`, `first()`, and `count()`; their `get()` and `exists()` raise `ConfigurationError`. `batch_get()` is disabled on every resource client (`batch_size = 0`), and both search clients require a non-blank `query`. Only the members that ORCID adds are shown here.

::: bibliofabric.orcid._async.resources.RecordResource
    options:
      heading_level: 3
      show_source: false
      members:
        - representation

::: bibliofabric.orcid._async.resources.PersonResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid._async.resources.ActivitiesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid._async.resources.ExpandedSearchResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid._async.resources.SolrSearchResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid._async.resources.OrcidResource
    options:
      heading_level: 3
      show_source: false
      members:
        - _normalize_id
        - _item_path
        - exists

## Record and section models

The record models re-export from the top-level package
(`from bibliofabric.orcid import OrcidRecord, Person, ...`); the ones
below are the entry points callers hold most often.

::: bibliofabric.orcid.models.OrcidRecord
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.Person
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.PersonalDetails
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.History
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.ActivitiesSummary
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.WorksSection
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.Work
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.Funding
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.ExpandedResult
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.SolrResult
    options:
      heading_level: 3
      show_source: false

## Values and helpers

::: bibliofabric.orcid.models.values.TextValue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.values.IntValue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.models.common.FuzzyDate
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.orcid.text
    options:
      heading_level: 3
      show_source: false

## Dialect

::: bibliofabric.orcid.dialect
    options:
      heading_level: 3
      show_source: false
