---
title: "arXiv API reference"
---

# API reference

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.arxiv.ArxivClient
    options:
      heading_level: 3
      show_source: false
      members:
        - query
        - oai

The sync client `ArxivSyncClient` and its `QuerySyncResource` mirror the async classes method for method; its `oai` property returns an `OaiPmhSyncResource`.

## OAI-PMH harvester

The resource behind `client.oai` is the shared core harvester; its reference lives on the [core OAI-PMH page](../bibliofabric/oai.md). It runs on the private second-host client `_ArxivOaiClient` for `https://oaipmh.arxiv.org`, which shares the settings and the rate budget of the main client and sends no Atom `Accept` header.

## Query client

::: bibliofabric.arxiv.QueryResource
    options:
      heading_level: 3
      show_source: false

## Query helpers

::: bibliofabric.arxiv.clause
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.arxiv.date_range
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.arxiv.combine
    options:
      heading_level: 3
      show_source: false

## Settings

::: bibliofabric.arxiv.ArxivSettings
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.arxiv.ArxivEntry
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.arxiv.ArxivAuthor
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.arxiv.ArxivLink
    options:
      heading_level: 3
      show_source: false

## Atom parser

::: bibliofabric.arxiv.parse_feed
    options:
      heading_level: 3
      show_source: false

## Constants

| Name | Value | Meaning |
|---|---|---|
| `ARXIV_API_BASE_URL` | `https://export.arxiv.org/api` | Base URL; `/query` below it is the one read route |
| `ARXIV_OAI_BASE_URL` | `https://oaipmh.arxiv.org` | Host of the OAI-PMH service; a different machine from the query API host |
| `ARXIV_OAI_ENDPOINT` | `https://oaipmh.arxiv.org/oai` | The OAI-PMH endpoint behind `client.oai` |
| `ARXIV_DEFAULT_PAGE_SIZE` | 10 | Default `page_size` of `search()`, as on the API |
| `ARXIV_MAX_RESULTS_PER_PAGE` | 2000 | Largest `page_size` one request may ask for |
| `ARXIV_MAX_TOTAL_RESULTS` | 30000 | Reach of one query through `offset` and `max_results` |
| `ARXIV_BATCH_SIZE` | 100 | Ids per `id_list` request in `batch_get()` and `iterate()` |
| `ARXIV_ITERATE_PAGE_SIZE` | 100 | Page size `iterate()` uses when the caller passes none |
