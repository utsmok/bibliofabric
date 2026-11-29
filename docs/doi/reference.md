# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.doi.DoiClient
    options:
      heading_level: 3
      show_source: false
      members:
        - agencies
        - agency
        - handle
        - landing_url
        - resolve
        - locations
        - content
        - csl
        - datacite
        - schema_org
        - text
        - raw

## Sync client

::: bibliofabric.doi.DoiSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - agencies
        - agency
        - handle
        - landing_url
        - resolve
        - locations
        - content
        - csl
        - datacite
        - schema_org
        - text
        - raw

## Settings

::: bibliofabric.doi.DoiSettings
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.config
    options:
      heading_level: 3
      show_source: false
      members:
        - DEFAULT_MAX_CONCURRENCY
        - DEFAULT_MAX_REQUESTS_PER_SECOND
        - DEFAULT_TIMEOUT
        - get_settings

## Models

::: bibliofabric.doi.models.AgencyAnswer
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.models.HandleRecord
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.models.HandleValue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.models.HandleValueData
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.models.HandleAdminValue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.models.CslItem
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.models.DataciteRecord
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.models.SchemaOrgThing
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.models.RedirectLocation
    options:
      heading_level: 3
      show_source: false

## Media types

::: bibliofabric.doi.media_types
    options:
      heading_level: 3
      show_source: false
      members:
        - CSL_JSON
        - DATACITE_JSON
        - DATACITE_XML
        - SCHEMAORG_JSONLD
        - UNIXREF_XML
        - UNIXSD_XML
        - ONIX_DOI_XML
        - BIBTEX
        - RIS
        - BIBLIOGRAPHY
        - RDF_XML
        - TURTLE
        - JSON_MEDIA_TYPES
        - AGENCY_SUPPORT
        - MEDIA_TYPES

## Dialect and helpers

::: bibliofabric.doi.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - DOI_BASE_URL
        - RA_BATCH_SIZE
        - RA_MAX_PATH_CHARS

::: bibliofabric.doi.normalize_doi
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.doi_path
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.ra_chunks
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.strip_doi_form
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.doi.parse_locations
    options:
      heading_level: 3
      show_source: false

## Exceptions

Exceptions are re-exported from bibliofabric; see its documentation for
details. `bibliofabric.doi` exports `APIError`, `AuthError`,
`BibliofabricError`, `ConfigurationError`, `NetworkError`, `NotFoundError`,
`RateLimitError`, `TimeoutError`, and `ValidationError`.
