---
title: OpenAIRE API reference
---

Generated from the docstrings with mkdocstrings.

## Client

::: bibliofabric.openaire.OpenAireClient
    options:
      members:
        - request
        - aclose

## Settings

::: bibliofabric.openaire.OpenAireSettings
    options:
      members: false

## Resources

`research_products`, `projects`, `organizations`, `data_sources`, and
`persons` support the shared `Resource` verbs (`get`, `exists`, `search`,
`iterate`, `collect`, `first`, `count`, `batch_get`) plus `facets()`.
`iterate()` yields entity records (`ResearchProduct`, `Project`, and so on);
the `Page` object that `search()` returns is documented in the
[bibliofabric paging reference](../bibliofabric/paging.md).

::: bibliofabric.openaire.ResearchProductsResource
    options:
      members:
        - get
        - batch_get_by_doi
        - by_orcid
        - relations
        - iterate_relations
        - relation_types
::: bibliofabric.openaire.ProjectsResource
    options:
      members: false
::: bibliofabric.openaire.OrganizationsResource
    options:
      members:
        - find_variants
::: bibliofabric.openaire.DataSourcesResource
    options:
      members: false
::: bibliofabric.openaire.PersonsResource
    options:
      members:
        - get
        - batch_get_by_orcid
::: bibliofabric.openaire.LinksResource
    options:
      members:
        - relation_types
::: bibliofabric.openaire.ScholixResource
    options:
      members:
        - search
        - iterate
        - list_link_providers
        - list_link_publishers
        - kpi

`LinksResource` serves list reads only: `get`, `exists`, and `batch_get`
raise `ConfigurationError` because relation records carry no id and the route
has no by-id form.

## Models

::: bibliofabric.openaire.ResearchProduct
    options:
      members: false
::: bibliofabric.openaire.Project
    options:
      members: false
::: bibliofabric.openaire.Organization
    options:
      members: false
::: bibliofabric.openaire.DataSource
    options:
      members: false
::: bibliofabric.openaire.Person
    options:
      members: false
::: bibliofabric.openaire.Relation
    options:
      members: false
::: bibliofabric.openaire.RelationInfo
    options:
      members: false
::: bibliofabric.openaire.ScholixRelationship
    options:
      members: false
::: bibliofabric.openaire.ScholixLinkProvider
    options:
      members: false
::: bibliofabric.openaire.ScholixPublisher
    options:
      members: false

Nested value models (`Pid`, `Instance`, `Container`, and the rest) stay
importable from `bibliofabric.openaire.models`.

## Filters

::: bibliofabric.openaire.ResearchProductsFilters
    options:
      members:
        - to_expression
::: bibliofabric.openaire.ProjectsFilters
    options:
      members: false
::: bibliofabric.openaire.OrganizationsFilters
    options:
      members: false
::: bibliofabric.openaire.DataSourcesFilters
    options:
      members: false
::: bibliofabric.openaire.PersonsFilters
    options:
      members: false
::: bibliofabric.openaire.LinksFilters
    options:
      members: false
::: bibliofabric.openaire.ScholixFilters
    options:
      members: false

## Helpers

::: bibliofabric.openaire.relation_inverse
::: bibliofabric.openaire.RelationName
::: bibliofabric.openaire.RELATION_INVERSES

## Sync twins

The sync twins (`OpenAireSyncClient` and the `*SyncResource` classes) mirror
the async classes above; they take the same parameters and raise the same
errors. See [Sync quick start](index.md#sync-quick-start).
