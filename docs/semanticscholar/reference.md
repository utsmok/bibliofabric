# API reference

Generated from the source with mkdocstrings.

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

## Sync client

::: bibliofabric.semanticscholar.SemanticScholarSyncClient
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

Each resource client inherits the generic operations from
`bibliofabric.ResourceClient` (`get`, `search`, `iterate`, `collect`,
`first`, `count`) through
`bibliofabric.semanticscholar._async.resources.SemanticScholarResourceClient`.
Only the members that Semantic Scholar changes or adds are shown here.

::: bibliofabric.semanticscholar._async.papers.PapersClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar._async.authors.AuthorsClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar._async.recommendations.RecommendationsClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar._async.datasets.DatasetsClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar._async.snippets.SnippetsClient
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.semanticscholar._async.patents.PatentsClient
    options:
      heading_level: 3
      show_source: false

## Models

`PaperSearchFilters` lives in `bibliofabric.semanticscholar.filters` and is re-exported from the top-level package; it is covered in [papers](papers.md#search-papers).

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

## Unwrapper

::: bibliofabric.semanticscholar.SemanticScholarUnwrapper
    options:
      heading_level: 3
      show_source: false
