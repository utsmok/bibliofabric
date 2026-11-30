---
title: Open Policy Finder API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.openpolicyfinder.OpenPolicyFinderClient
    options:
      members:
        - funders
        - funder_groups
        - publishers
        - policies
        - journals
        - repositories
        - object_ids
        - request

The sync twin `OpenPolicyFinderSyncClient` mirrors the client method for
method and exports from the same module:
`from bibliofabric.openpolicyfinder import OpenPolicyFinderSyncClient`.

## Settings

::: bibliofabric.openpolicyfinder.OpenPolicyFinderSettings
    options:
      members: []

## Resources

Each item-type resource inherits the generic operations from
`bibliofabric.Resource` (`get`, `exists`, `search`, `iterate`, `collect`,
`first`, `count`). The shared base maps `get` and `exists` onto
`/retrieve_by_id` and injects each resource's `item-type`; it stays
private, like every client-scoped resource base.

::: bibliofabric.openpolicyfinder.FundersResource
    options:
      members: []

::: bibliofabric.openpolicyfinder.FunderGroupsResource
    options:
      members: []

::: bibliofabric.openpolicyfinder.PublishersResource
    options:
      members: []

::: bibliofabric.openpolicyfinder.PoliciesResource
    options:
      members: []

::: bibliofabric.openpolicyfinder.JournalsResource
    options:
      members: []

::: bibliofabric.openpolicyfinder.RepositoriesResource
    options:
      members: []

::: bibliofabric.openpolicyfinder.ObjectIdsResource
    options:
      members:
        - entries
        - iterate

## Filter models

::: bibliofabric.openpolicyfinder.FunderFilters
::: bibliofabric.openpolicyfinder.PublisherFilters
::: bibliofabric.openpolicyfinder.PublisherPolicyFilters
::: bibliofabric.openpolicyfinder.PublicationFilters
::: bibliofabric.openpolicyfinder.RepositoryFilters

## Record models

The records a user receives; nested pieces live in
`bibliofabric.openpolicyfinder.models`.

::: bibliofabric.openpolicyfinder.Funder
::: bibliofabric.openpolicyfinder.FunderGroup
::: bibliofabric.openpolicyfinder.Publisher
::: bibliofabric.openpolicyfinder.PublisherPolicy
::: bibliofabric.openpolicyfinder.Publication
::: bibliofabric.openpolicyfinder.Repository
::: bibliofabric.openpolicyfinder.ObjectIdEntry
