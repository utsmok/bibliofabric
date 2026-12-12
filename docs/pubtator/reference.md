---
title: "PubTator 3 API reference"
---

# PubTator 3 API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.pubtator.PubtatorClient
    options:
      members:
        - documents
        - export
        - entities
        - relations

The sync twin `PubtatorSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.pubtator import PubtatorSyncClient`.

## Settings

::: bibliofabric.pubtator.PubtatorSettings
    options:
      members: []

## Resources

`DocumentsResource` inherits the list operations from
`bibliofabric.Resource` (`search`, `iterate`, `collect`, `first`,
`count`); `get` and `exists` raise `ConfigurationError` because PubTator 3
has no record route for search hits.

::: bibliofabric.pubtator.DocumentsResource
    options:
      members: []

::: bibliofabric.pubtator.ExportResource
    options:
      members:
        - get
        - by_ids
        - raw

::: bibliofabric.pubtator.EntitiesResource
    options:
      members:
        - autocomplete

::: bibliofabric.pubtator.RelationsResource
    options:
      members:
        - related

## Models

The models live in `bibliofabric.pubtator.models` and are re-exported from
the top-level package. They are plain Pydantic models with
`extra="allow"`; fields the source omits stay `None`.

::: bibliofabric.pubtator.models.BiocDocument
    options:
      members: []

::: bibliofabric.pubtator.models.BiocPassage
    options:
      members: []

::: bibliofabric.pubtator.models.BiocAnnotation
    options:
      members: []

::: bibliofabric.pubtator.models.BiocEntity
    options:
      members: []

::: bibliofabric.pubtator.models.BiocLocation
    options:
      members: []

::: bibliofabric.pubtator.models.BiocRelation
    options:
      members: []

::: bibliofabric.pubtator.models.BiocRelationInfons
    options:
      members: []

::: bibliofabric.pubtator.models.BiocRelationDisplay
    options:
      members: []

::: bibliofabric.pubtator.models.BiocExport
    options:
      members: []

::: bibliofabric.pubtator.models.SearchDocument
    options:
      members: []

::: bibliofabric.pubtator.models.SearchCitations
    options:
      members: []

::: bibliofabric.pubtator.models.EntityMatch
    options:
      members: []

::: bibliofabric.pubtator.models.EntityRelation
    options:
      members: []
