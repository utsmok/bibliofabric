---
title: Europe PMC API reference
---

# Europe PMC API reference

Generated from the source with mkdocstrings. Every name below is importable
from `bibliofabric.europepmc`; nested value models stay importable from
`bibliofabric.europepmc.models`.

## Client

::: bibliofabric.europepmc.EuropePmcClient
    options:
      members:
        - articles
        - annotations
        - grants
        - profiles
        - preprints

## Settings

::: bibliofabric.europepmc.EuropePmcSettings

## Resources

::: bibliofabric.europepmc.ArticlesResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - search_post
        - iterate_post
        - index_terms
        - get
        - exists
        - full_text_xml
        - full_text
        - book_xml
        - supplementary_files
        - references
        - citations
        - database_links
        - data_links
        - labs_links
        - status_updates
        - evaluations

::: bibliofabric.europepmc.PreprintsResource
    options:
      members:
        - search
        - iterate
        - count
        - search_post
        - iterate_post
        - get
        - exists

::: bibliofabric.europepmc.AnnotationsResource
    options:
      members:
        - by_article_ids
        - by_entity
        - by_provider
        - by_relationship
        - by_section

::: bibliofabric.europepmc.GrantsResource
    options:
      members:
        - search
        - iterate

::: bibliofabric.europepmc.ProfilesResource
    options:
      members:
        - profile
        - fields

## Sync twins

`EuropePmcSyncClient`, `ArticlesSyncResource`, `PreprintsSyncResource`,
`AnnotationsSyncResource`, `GrantsSyncResource`, and `ProfilesSyncResource`
are the generated sync twins of the classes above, with the same methods
without `async` and `await`. See
[Async and sync clients](../guide/async-sync.md).

## Models

::: bibliofabric.europepmc.Article

::: bibliofabric.europepmc.ArticleAnnotations

::: bibliofabric.europepmc.Citation

::: bibliofabric.europepmc.DatabaseLink

::: bibliofabric.europepmc.DataLinksResponse

::: bibliofabric.europepmc.EvaluationsResponse

::: bibliofabric.europepmc.FieldsResponse

::: bibliofabric.europepmc.GrantRecord

::: bibliofabric.europepmc.LabsLinksResponse

::: bibliofabric.europepmc.ProfileResponse

::: bibliofabric.europepmc.StatusUpdateResponse

::: bibliofabric.europepmc.XmlDocument

## Helpers

::: bibliofabric.europepmc.split_article_id

::: bibliofabric.europepmc.ResultType

::: bibliofabric.europepmc.PPR_SOURCE
