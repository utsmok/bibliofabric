# API reference

Generated from the source with mkdocstrings.

## Client

::: archeion.ArcheionClient
    options:
      heading_level: 3
      show_source: false
      members:
        - query
        - default_headers

The sync client `ArcheionSyncClient` and its `QuerySyncClient` mirror the async classes method for method.

## Query client

::: archeion.QueryClient
    options:
      heading_level: 3
      show_source: false

## Query helpers

::: archeion.clause
    options:
      heading_level: 3
      show_source: false

::: archeion.date_range
    options:
      heading_level: 3
      show_source: false

::: archeion.combine
    options:
      heading_level: 3
      show_source: false

## Unwrapper

::: archeion.ArcheionUnwrapper
    options:
      heading_level: 3
      show_source: false

## Settings

::: archeion.ArcheionSettings
    options:
      heading_level: 3
      show_source: false

::: archeion.get_settings
    options:
      heading_level: 3
      show_source: false

## Models

::: archeion.ArxivEntry
    options:
      heading_level: 3
      show_source: false

::: archeion.ArxivAuthor
    options:
      heading_level: 3
      show_source: false

::: archeion.ArxivLink
    options:
      heading_level: 3
      show_source: false

## Atom parser

::: archeion.parse_feed
    options:
      heading_level: 3
      show_source: false

## Constants

| Name | Value | Meaning |
|---|---|---|
| `ARXIV_API_BASE_URL` | `https://export.arxiv.org/api` | Base URL; `/query` below it is the one read route |
| `DEFAULT_PAGE_SIZE` | 10 | Default `page_size` of `search()`, as on the API |
| `MAX_RESULTS_PER_PAGE` | 2000 | Largest `page_size` one request may ask for |
| `MAX_TOTAL_RESULTS` | 30000 | Reach of one query through `start` and `max_results` |
| `SORT_BY` | `relevance`, `lastUpdatedDate`, `submittedDate` | Values of the `sortBy` parameter |
| `SORT_ORDER` | `ascending`, `descending` | Values of the `sortOrder` parameter |
| `BATCH_SIZE` | 100 | Ids per `id_list` request in `batch_get()` and `iterate()` |
| `ERROR_ID_PREFIXES` | `http://arxiv.org/api/errors`, `https://arxiv.org/api/errors` | Entry `id` prefixes that mark an error feed |
