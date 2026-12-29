---
title: PANGAEA API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.pangaea.PangaeaClient
    options:
      members:
        - datasets
        - metadata
        - oai
        - search_url
        - oai_endpoint
        - request

The sync twin `PangaeaSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.pangaea import PangaeaSyncClient`.

## Settings

::: bibliofabric.pangaea.PangaeaSettings
    options:
      members: []

## Resources

`DatasetsResource` inherits `exists` from `bibliofabric.Resource`, changes
`get`, adds `citation` and `download`, and raises `ConfigurationError` from
`search`, `iterate`, `collect`, `first`, `count`, and `batch_get`.

::: bibliofabric.pangaea.DatasetsResource
    options:
      members:
        - get
        - exists
        - citation
        - download

`MetadataResource` is a `Resource` over the search index: `search`,
`iterate`, `collect`, `first`, and `count` come from `bibliofabric.Resource`
with the `from`/`size` window; `get`, `exists`, and `batch_get` raise.

::: bibliofabric.pangaea.MetadataResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count

`client.oai` is the shared `OaiPmhResource` of `bibliofabric`; its module
docstring documents the verbs.

## Models

The models live in `bibliofabric.pangaea.models` and are re-exported from
the top-level package. They are plain Pydantic models with `extra="allow"`;
the JSON-LD models map snake_case fields to the camelCase wire names.

::: bibliofabric.pangaea.models.PangaeaDataset
    options:
      members:
        - doi
        - number
        - publication_year
        - is_series
        - keyword_list
        - parent_doi
        - temporal_range

::: bibliofabric.pangaea.models.PangaeaDistribution
    options:
      members:
        - is_html_view
        - file_name

::: bibliofabric.pangaea.models.PangaeaAgent
    options:
      members:
        - is_person
        - orcid

::: bibliofabric.pangaea.models.PangaeaCreativeWork
    options:
      members:
        - doi

::: bibliofabric.pangaea.models.PangaeaPlace
    options:
      members: []

::: bibliofabric.pangaea.models.PangaeaGeo
    options:
      members:
        - bounds

::: bibliofabric.pangaea.models.PangaeaSize
    options:
      members: []

::: bibliofabric.pangaea.models.PangaeaVariable
    options:
      members: []

::: bibliofabric.pangaea.models.PangaeaDefinedTermSet
    options:
      members: []

::: bibliofabric.pangaea.models.PangaeaDefinedTerm
    options:
      members: []

::: bibliofabric.pangaea.models.PangaeaFunding
    options:
      members: []

::: bibliofabric.pangaea.models.PangaeaSearchHit
    options:
      members:
        - doi
        - is_published
        - is_series
        - is_restricted

## Helpers

::: bibliofabric.pangaea.downloadable_renditions
    options:
      members: []

::: bibliofabric.pangaea.pangaea_number
    options:
      members: []

::: bibliofabric.pangaea.pangaea_doi
    options:
      members: []

::: bibliofabric.pangaea.oai_identifier
    options:
      members: []

The module constants `PANGAEA_API_BASE_URL`, `PANGAEA_SEARCH_URL`,
`PANGAEA_OAI_ENDPOINT`, `JSONLD_ACCEPT`, `PANGAEA_SEARCH_MAX_PAGE_SIZE`,
`PANGAEA_SEARCH_WINDOW`, `SEARCH_DIALECT`, `DATASET_DIALECT`,
`CITATION_FORMATS`, and `CITATION_ACCEPT` live in `bibliofabric.pangaea.dialect`;
`PANGAEA_DOI_PREFIX` and `OAI_IDENTIFIER_FORMAT` in `bibliofabric.pangaea.ids`.
`PANGAEA_DOI_PREFIX` and `CitationFormat` are exported from the top-level
package.
