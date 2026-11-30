---
title: Zenodo API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.zenodo.ZenodoClient
    options:
      members:
        - records
        - communities
        - vocabularies
        - oai
        - request

The sync twin `ZenodoSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.zenodo import
ZenodoSyncClient`.

## Settings

::: bibliofabric.zenodo.ZenodoSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`, `count`). Only the members
that Zenodo changes or adds are shown here.

::: bibliofabric.zenodo.RecordsResource
    options:
      members:
        - get
        - search
        - iterate
        - collect
        - first
        - count
        - versions
        - latest
        - files
        - download_file
        - communities
        - export

::: bibliofabric.zenodo.CommunitiesResource
    options:
      members:
        - records
        - subcommunities

::: bibliofabric.zenodo.VocabulariesResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get

The OAI-PMH resource of `client.oai` is the shared harvester
`OaiPmhResource`; its reference and the `Oai*` answer models live on the
[core OAI-PMH page](../bibliofabric/oai.md).

## Models

Entity models live in `bibliofabric.zenodo.models` and re-export from the
top-level package (`from bibliofabric.zenodo import ZenodoRecord, ...`).
They are plain Pydantic models with `extra="allow"`; nested value models
stay importable from `bibliofabric.zenodo.models`.

::: bibliofabric.zenodo.models.ZenodoRecord
    options:
      members:
        - concept_id

::: bibliofabric.zenodo.models.ZenodoFiles
    options:
      members:
        - filenames

::: bibliofabric.zenodo.models.ZenodoCommunity
    options:
      members: []

::: bibliofabric.zenodo.models.ZenodoVocabulary
    options:
      members: []

## Filters

The query-string helpers build clauses for the Elasticsearch `q` parameter.

::: bibliofabric.zenodo.term
    options:
      members: []

::: bibliofabric.zenodo.phrase
    options:
      members: []

::: bibliofabric.zenodo.community
    options:
      members: []

::: bibliofabric.zenodo.resource_type
    options:
      members: []

::: bibliofabric.zenodo.any_of
    options:
      members: []

::: bibliofabric.zenodo.all_of
    options:
      members: []

## Helpers

The module constants `ZENODO_API_BASE_URL`, `ZENODO_OAI_BASE_URL`,
`ZENODO_OAI_PATH`, `ZENODO_OAI_ERROR_STATUS`, `ZENODO_MAX_PAGE_SIZE`,
`ZENODO_DEFAULT_PAGE_SIZE`, `ZENODO_MAX_RESULT_WINDOW`,
`RECORD_SORT_OPTIONS`, `RECORD_EXPORT_FORMATS`, and
`TOP_LEVEL_VOCABULARIES` all export from `bibliofabric.zenodo`.

::: bibliofabric.zenodo.normalize_record_id
    options:
      members: []

::: bibliofabric.zenodo.normalize_community_slug
    options:
      members: []
