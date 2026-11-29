---
title: OpenCitations API reference
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public import path; private plumbing stays out of the page.

## Client

::: bibliofabric.opencitations.OpenCitationsClient
    options:
      heading_level: 3
      show_source: false
      members:
        - index
        - meta
        - request

`OpenCitationsSyncClient` is the generated sync twin of `OpenCitationsClient`: same constructor, same `index` and `meta` resources, same method signatures without `async`/`await`. The resource classes below have matching `IndexSyncResource` and `MetaSyncResource` twins.

## Settings

::: bibliofabric.opencitations.OpenCitationsSettings
    options:
      heading_level: 3
      show_source: false

The settings inherit `timeout`, `max_retries`, `max_retry_wait`, `max_requests_per_second`, `max_concurrency`, `user_agent`, and `mailto` from `bibliofabric.config.BaseApiSettings`, and set the documented pace of 3 requests per second with a concurrency of 3. Environment variables use the `OPENCITATIONS_` prefix; the APIs need no credentials.

## Resources

::: bibliofabric.opencitations.IndexResource
    options:
      heading_level: 3
      show_source: false
      members:
        - citations
        - references
        - citation
        - citation_count
        - reference_count
        - venue_citation_count
        - sparql
        - sparql_text

::: bibliofabric.opencitations.MetaResource
    options:
      heading_level: 3
      show_source: false
      members:
        - metadata
        - by_author
        - by_editor
        - sparql
        - sparql_text

## Models

::: bibliofabric.opencitations.Citation
    options:
      heading_level: 3
      show_source: false
      members:
        - citing_identifiers
        - cited_identifiers

::: bibliofabric.opencitations.Count
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.MetadataRecord
    options:
      heading_level: 3
      show_source: false
      members:
        - identifiers
        - authors
        - editors

::: bibliofabric.opencitations.ParsedIdentifier
    options:
      heading_level: 3
      show_source: false

The `sparql()` methods answer with the shared SPARQL models of `bibliofabric.sparql`:

::: bibliofabric.sparql.SparqlResult
    options:
      heading_level: 3
      show_source: false
      members:
        - rows

::: bibliofabric.sparql.SparqlBindingValue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.sparql.SparqlBinding
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.sparql.SparqlHead
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.sparql.SparqlResults
    options:
      heading_level: 3
      show_source: false

## Helpers

::: bibliofabric.opencitations.parse_identifiers
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.normalize_index_id
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.normalize_meta_ids
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.normalize_person_id
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.normalize_issn
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.normalize_oci
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.opencitations.dialect
    options:
      heading_level: 3
      show_source: false
      members:
        - OPENCITATIONS_API_BASE_URL
        - INDEX_API_PATH
        - META_API_PATH
        - INDEX_SPARQL_URL
        - META_SPARQL_URL
        - MULTI_ID_SEPARATOR
        - FORMATS
        - INDEX_ID_SCHEMES
        - META_ID_SCHEMES
        - PERSON_ID_SCHEMES
