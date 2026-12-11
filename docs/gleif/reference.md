---
title: GLEIF API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.gleif.GleifClient
    options:
      members:
        - lei_records
        - autocompletions
        - fuzzy_completions
        - fields
        - lei_issuers
        - vlei_issuers
        - countries
        - regions
        - jurisdictions
        - entity_legal_forms
        - official_organizational_roles
        - registration_authorities
        - registration_agents
        - export_lei_records
        - request

The sync twin `GleifSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.gleif import GleifSyncClient`.

## Settings

::: bibliofabric.gleif.GleifSettings
    options:
      members: []

## LEI records

::: bibliofabric.gleif.LeiRecordsResource
    options:
      members:
        - direct_parent
        - ultimate_parent
        - direct_children
        - ultimate_children
        - direct_parent_relationship
        - ultimate_parent_relationship
        - direct_child_relationships
        - ultimate_child_relationships
        - direct_parent_reporting_exception
        - ultimate_parent_reporting_exception
        - lei_issuer
        - managing_lou
        - associated_entity
        - successor_entity
        - isins
        - field_modifications

## Filters

::: bibliofabric.gleif.LeiRecordFilters
    options:
      members: []

::: bibliofabric.gleif.FieldModificationFilters
    options:
      members: []

::: bibliofabric.gleif.CompletionFilters
    options:
      members: []

## Registry resources

Each resource below inherits the generic operations of `bibliofabric.Resource`;
the list under each name shows the operations it supports on this API, and
`LeiIssuersResource` adds `jurisdictions()`.

::: bibliofabric.gleif.FieldsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count

::: bibliofabric.gleif.LeiIssuersResource
    options:
      members:
        - search
        - jurisdictions

::: bibliofabric.gleif.VleiIssuersResource
    options:
      members:
        - search

::: bibliofabric.gleif.CountriesResource
    options:
      members:
        - search

::: bibliofabric.gleif.RegionsResource
    options:
      members:
        - search

::: bibliofabric.gleif.JurisdictionsResource
    options:
      members:
        - search

::: bibliofabric.gleif.EntityLegalFormsResource
    options:
      members:
        - search

::: bibliofabric.gleif.OfficialOrganizationalRolesResource
    options:
      members:
        - search

::: bibliofabric.gleif.RegistrationAuthoritiesResource
    options:
      members:
        - search

::: bibliofabric.gleif.RegistrationAgentsResource
    options:
      members:
        - search
