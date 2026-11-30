---
title: Identifiers.org API reference
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public import path; private plumbing stays out of the pages. The sync twins mirror every async resource under the suffixed name (`NamespacesSyncResource`, `ResourcesSyncResource`, `InstitutionsSyncResource`, `LocationsSyncResource`); their pages are identical, so they are not listed again here.

## Client

::: bibliofabric.identifiersdotorg.IdentifiersDotOrgClient
    options:
      heading_level: 3
      show_source: false
      members:
        - resolve
        - reverse
        - similar
        - namespaces
        - resources
        - institutions
        - locations
        - namespace_usage
        - download_resolver_dataset
        - request

## Settings

::: bibliofabric.identifiersdotorg.IdentifiersDotOrgSettings
    options:
      heading_level: 3
      show_source: false
      members:
        - max_requests_per_second
        - max_concurrency

## Resources

::: bibliofabric.identifiersdotorg.NamespacesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.identifiersdotorg.ResourcesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.identifiersdotorg.InstitutionsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.identifiersdotorg.LocationsResource
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.identifiersdotorg.Namespace
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.identifiersdotorg.RegistryResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.identifiersdotorg.Institution
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.identifiersdotorg.Location
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.identifiersdotorg.ResolvedResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.identifiersdotorg.ReverseMatch
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.identifiersdotorg.NamespaceUsage
    options:
      heading_level: 3
      show_source: false

## Resolver dataset

::: bibliofabric.identifiersdotorg.iter_resolver_dataset
    options:
      heading_level: 3
      show_source: false
