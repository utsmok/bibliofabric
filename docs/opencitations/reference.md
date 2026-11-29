# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.opencitations.OpenCitationsClient
    options:
      heading_level: 3
      show_source: false
      members:
        - index
        - meta
        - request

## Sync client

::: bibliofabric.opencitations.OpenCitationsSyncClient
    options:
      heading_level: 3
      show_source: false
      members:
        - index
        - meta
        - request

## Settings

::: bibliofabric.opencitations.OpenCitationsSettings
    options:
      heading_level: 3
      show_source: false

## Resource clients

::: bibliofabric.opencitations._async.resources.IndexResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations._async.resources.MetaResource
    options:
      heading_level: 3
      show_source: false

## Dialect and helpers

::: bibliofabric.opencitations.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - OPENCITATIONS_API_BASE_URL
        - INDEX_API_PATH
        - INDEX_SPARQL_URL
        - META_API_PATH
        - META_SPARQL_URL
        - MULTI_ID_SEPARATOR
        - FORMATS
        - INDEX_ID_SCHEMES
        - META_ID_SCHEMES
        - PERSON_ID_SCHEMES

::: bibliofabric.opencitations.ids.parse_identifiers
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.ids.ParsedIdentifier
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.ids.normalize_index_id
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.ids.normalize_issn
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.ids.normalize_meta_ids
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.ids.normalize_person_id
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.ids.normalize_oci
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.csvparse.parse_csv_rows
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.unwrapper.OpenCitationsUnwrapper
    options:
      heading_level: 3
      show_source: false

## Models

The models live in `bibliofabric.opencitations.models` and are re-exported from the top-level package. They are plain Pydantic models with `extra="allow"`.

::: bibliofabric.opencitations.models.Citation
    options:
      heading_level: 3
      show_source: false
      members:
        - citing_identifiers
        - cited_identifiers

::: bibliofabric.opencitations.models.Count
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.models.MetadataRecord
    options:
      heading_level: 3
      show_source: false
      members:
        - identifiers
        - authors
        - editors

::: bibliofabric.opencitations.models.SparqlResult
    options:
      heading_level: 3
      show_source: false
      members:
        - rows

::: bibliofabric.opencitations.models.SparqlTerm
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.models.SparqlHead
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.models.SparqlResults
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.models.SparqlBinding
    options:
      heading_level: 3
      show_source: false
