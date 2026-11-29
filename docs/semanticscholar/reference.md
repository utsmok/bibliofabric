---
title: Semantic Scholar API reference
---

# Semantic Scholar API reference

Generated from the source with mkdocstrings. Import everything from the top-level package (`from bibliofabric.semanticscholar import SemanticScholarClient, PapersResource, Paper, ...`).

## Client

::: bibliofabric.semanticscholar.SemanticScholarClient
    options:
      heading_level: 3
      show_source: false
      members:
        - papers
        - authors
        - recommendations
        - datasets
        - snippets
        - patents
        - request

## Settings

::: bibliofabric.semanticscholar.SemanticScholarSettings
    options:
      heading_level: 3
      show_source: false

## Resource clients

Each resource inherits the generic operations (`get`, `search`, `iterate`, `collect`, `first`, `count`, `exists`, `batch_get`) through `bibliofabric.semanticscholar._async.resources.SemanticScholarResource`. Only the members that Semantic Scholar changes or adds are shown here.

::: bibliofabric.semanticscholar.PapersResource
    options:
      heading_level: 3
      show_source: false
      members:
        - get
        - search
        - bulk_search
        - bulk_iterate
        - iterate
        - collect
        - first
        - batch_get
        - citations
        - references
        - authors
        - autocomplete
        - search_match

::: bibliofabric.semanticscholar.AuthorsResource
    options:
      heading_level: 3
      show_source: false
      members:
        - get
        - search
        - papers
        - batch_get

::: bibliofabric.semanticscholar.RecommendationsResource
    options:
      heading_level: 3
      show_source: false
      members:
        - for_paper
        - for_list

::: bibliofabric.semanticscholar.DatasetsResource
    options:
      heading_level: 3
      show_source: false
      members:
        - releases
        - release
        - dataset
        - diffs

::: bibliofabric.semanticscholar.SnippetsResource
    options:
      heading_level: 3
      show_source: false
      members:
        - search

::: bibliofabric.semanticscholar.PatentsResource
    options:
      heading_level: 3
      show_source: false
      members:
        - get
        - search
        - outbound_citations

### Sync twins

`SemanticScholarSyncClient`, `PapersSyncResource`, `AuthorsSyncResource`, `RecommendationsSyncResource`, `DatasetsSyncResource`, `SnippetsSyncResource`, and `PatentsSyncResource` are generated from the async source and expose the same members without `async`. They are not documented separately.

## Models

::: bibliofabric.semanticscholar.models.Paper
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.Author
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.ExternalIds
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.Citation
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.Reference
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.PaperMatch
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.AutocompletePaper
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.SnippetSearchResult
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.SnippetMatch
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.Patent
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.Release
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.DatasetMetadata
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar.models.DatasetDiffList
    options:
      heading_level: 3
      show_source: false

## Filters

::: bibliofabric.semanticscholar.PaperSearchFilters
    options:
      heading_level: 3
      show_source: false

## Helpers

::: bibliofabric.semanticscholar.unwrapper.SemanticScholarUnwrapper
    options:
      heading_level: 3
      show_source: false
