# API reference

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

::: bibliofabric.openaire.ResearchProductsResource
::: bibliofabric.openaire.ProjectsResource
::: bibliofabric.openaire.OrganizationsResource
::: bibliofabric.openaire.DataSourcesResource
::: bibliofabric.openaire.PersonsResource
::: bibliofabric.openaire.LinksResource
::: bibliofabric.openaire.ScholixResource

## Sync client

The sync twins mirror the async classes above; they take the same parameters
and raise the same errors. See [Sync usage](index.md#sync-usage).

::: bibliofabric.openaire.OpenAireSyncClient
    options:
      members:
        - request
        - close

## Filter models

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

## Paging

`iterate()` yields entity records (`ResearchProduct`, `Project`, and so on), one per result. The `Page` object that `search()` returns is documented in the [bibliofabric paging reference](../bibliofabric/paging.md).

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
::: bibliofabric.openaire.ScholixRelationship
    options:
      members: false
