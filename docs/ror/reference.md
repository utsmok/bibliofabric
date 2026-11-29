# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.ror.RorClient
    options:
      heading_level: 3
      show_source: false
      members:
        - organizations
        - dumps
        - request
        - heartbeat
        - rate_class

## Sync client

::: bibliofabric.ror.RorSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - organizations
        - dumps
        - request
        - heartbeat
        - rate_class

## Settings

::: bibliofabric.ror.RorSettings
    options:
      heading_level: 3
      show_source: false

## Resource clients

Each resource client inherits the generic operations from `bibliofabric.ResourceClient` (`get`, `search`, `iterate`, `collect`, `first`, `count`) through `bibliofabric.ror._async.dialect.RorResourceClient`. Only the members that ROR changes or adds are shown here.

::: bibliofabric.ror._async.organizations.OrganizationsClient
    options:
      heading_level: 3
      show_source: false
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - match_affiliation
        - find_by_external_id
        - find_by_funder_doi

::: bibliofabric.ror._async.dialect.RorResourceClient
    options:
      heading_level: 3
      show_source: false
      members:
        - build_filter_params
        - normalize_id
        - exists
        - with_query_options

::: bibliofabric.ror._async.dumps.DumpsClient
    options:
      heading_level: 3
      show_source: false

## Filters

::: bibliofabric.ror.OrganizationFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.filters.external_id_query
    options:
      heading_level: 3
      show_source: false

## Dialect and helpers

::: bibliofabric.ror.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - ROR_API_BASE_URL
        - ROR_HEARTBEAT_PATH
        - ROR_ZENODO_API_BASE_URL
        - ROR_ZENODO_HOST
        - ROR_ZENODO_COMMUNITY
        - ROR_ZENODO_CONCEPT_RECORD_ID
        - ZENODO_SEARCH_PAGE_SIZE
        - ZENODO_SEARCH_REQUESTS_PER_SECOND
        - ROR_PAGE_SIZE
        - ROR_MAX_PAGE
        - ORGANIZATION_TYPES
        - RECORD_STATUSES
        - ROR_FILTER_KEYS

::: bibliofabric.ror.unwrapper.RorUnwrapper
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.dump.iter_dump_records
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.dump.index_external_ids
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.dump.compact_external_id
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.crosswalk.fundref_id_from_doi
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.crosswalk.fundref_doi_from_id
    options:
      heading_level: 3
      show_source: false

## Models

The models live in `bibliofabric.ror.models` and are re-exported from the top-level package. They are plain Pydantic models with `extra="allow"`.

::: bibliofabric.ror.models.Organization
    options:
      heading_level: 3
      show_source: false
      members:
        - display_name
        - external_ids_of_type

::: bibliofabric.ror.models.Name
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.ExternalId
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.Location
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.GeonamesDetails
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.Relationship
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.Link
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.Admin
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.AdminDate
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.AffiliationMatch
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.RorDump
    options:
      heading_level: 3
      show_source: false
      members:
        - record_id
        - concept_id
        - doi
        - title
        - publication_date
        - version
        - zip_file
        - zip_url

::: bibliofabric.ror.models.DumpFile
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.DumpFileLinks
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.DumpMetadata
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.ror.models.DumpLinks
    options:
      heading_level: 3
      show_source: false
