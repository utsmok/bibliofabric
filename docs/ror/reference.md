---
title: ROR API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.ror.RorClient
    options:
      members:
        - organizations
        - dumps
        - request
        - heartbeat

The sync twin `RorSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.ror import RorSyncClient`.

## Settings

::: bibliofabric.ror.RorSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`, `count`). Only the members
that ROR changes or adds are shown here.

::: bibliofabric.ror.OrganizationsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - match_affiliation
        - by_external_id
        - by_funder_doi

::: bibliofabric.ror.DumpsResource
    options:
      members:
        - releases
        - latest
        - download

## Models

The models live in `bibliofabric.ror.models` and are re-exported from the
top-level package. They are plain Pydantic models with `extra="allow"`.

::: bibliofabric.ror.models.Organization
    options:
      members:
        - display_name
        - external_ids_of_type

::: bibliofabric.ror.models.AffiliationMatch
    options:
      members: []

::: bibliofabric.ror.models.RorDump
    options:
      members:
        - record_id
        - concept_id
        - doi
        - title
        - publication_date
        - version
        - zip_file
        - zip_url

## Filters

::: bibliofabric.ror.OrganizationFilters
    options:
      members: []

::: bibliofabric.ror.external_id_query
    options:
      members: []

## Helpers

The module constants `ROR_API_BASE_URL`, `ROR_HEARTBEAT_PATH`,
`ROR_PAGE_SIZE`, `ROR_MAX_PAGE`, `ORGANIZATION_TYPES`, `RECORD_STATUSES`,
`ROR_FILTER_KEYS`, and the Zenodo host constants of the data dump helper
all live in `bibliofabric.ror.dialect`.

::: bibliofabric.ror.iter_dump_records
    options:
      members: []

::: bibliofabric.ror.index_external_ids
    options:
      members: []

::: bibliofabric.ror.compact_external_id
    options:
      members: []

::: bibliofabric.ror.fundref_id_from_doi
    options:
      members: []

::: bibliofabric.ror.fundref_doi_from_id
    options:
      members: []
