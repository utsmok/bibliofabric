---
title: "Crossref"
---

# Crossref

The Crossref client (`bibliofabric.crossref`) covers the [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/): works, journals, funders, members, types, prefixes, and licenses, plus the beta [data citations](usage/data-citations.md) route. Every call returns typed Pydantic models, and every async class has a sync twin.

## Credentials

The API works without credentials. Two optional credentials raise your rate limits:

| Credential | How to set it | What it does |
|---|---|---|
| Polite pool email | `CrossrefClient(mailto=...)` or `CROSSREF_MAILTO` | Sent as a `mailto` query parameter; Crossref asks for a contact email |
| Metadata Plus key | `CrossrefClient(plus_token=...)` or `CROSSREF_PLUS_TOKEN` | Sent as a `crossref-api-key` header; the highest rate limits |

A `plus_token` replaces `mailto` when both are set. Without credentials the client runs in the public pool at 1 request per second for list routes. The settings class `CrossrefSettings` reads both from the environment; see [Settings](../guide/settings.md). The constructor also takes `http_client=` for a caller-owned `httpx.AsyncClient`; the caller keeps ownership and closes it.

## Quick start

```python
import asyncio

from bibliofabric.crossref import CrossrefClient, WorksFilters


async def main() -> None:
    async with CrossrefClient() as client:
        work = await client.works.get("10.1038/nature12373")
        print(work.doi, "-", work.primary_title)
        print("cited by", work.is_referenced_by_count)

        page = await client.works.search(
            WorksFilters(type="journal-article", has_abstract=True),
            query="proteomics",
            sort="is-referenced-by-count:desc",
            select=["DOI", "title", "is-referenced-by-count"],
            page_size=5,
        )
        print("total:", page.total)
        for w in page.results:
            print(" ", w.doi, w.is_referenced_by_count, w.primary_title)


asyncio.run(main())
```

The script reads `CROSSREF_MAILTO` from the environment (or a `.env` file in the working directory) on its own, so a client created with no arguments lands in the polite pool when that variable is set. `search()` returns a `Page` with `.results` (typed models), `.total`, `.next_cursor`, and `.meta` (the response envelope minus the results).

```text
10.1038/nature12373 - Nanometre-scale thermometry in a living cell
cited by 1879
total: 20629
  10.1093/nar/gkab1038 6453 The PRIDE database resources in 2022: a hub for mass spectrometry-based proteomics evidences
  10.1093/bioinformatics/btq054 4736 Skyline: an open source document editor for creating and analyzing targeted proteomics experiments
  10.1016/j.gpb.2015.08.002 2143 PacBio Sequencing and its Applications
  10.1093/bioinformatics/btn323 2002 ProteoWizard: open source software for rapid proteomics tools development
  10.1016/s1672-0229(10)60008-3 1962 KaKs_Calculator 2.0: A Toolkit Incorporating Gamma-Series Methods and Sliding Window Strategies
```

Totals and citation counts move as Crossref re-indexes, so your numbers will differ a little.

## Sync quick start

The generated twin `CrossrefSyncClient` has the same resources and methods and works in plain scripts, in Jupyter, and inside a running event loop. See [Async and sync clients](../guide/async-sync.md) for when to pick which.

```python
from bibliofabric.crossref import CrossrefSyncClient, WorksFilters

with CrossrefSyncClient() as client:
    work = client.works.get("10.1038/nature12373")
    print(work.doi, "-", work.primary_title)

    page = client.works.search(
        WorksFilters(type="journal-article", has_abstract=True),
        query="proteomics",
        sort="is-referenced-by-count:desc",
        select=["DOI", "title", "is-referenced-by-count"],
        page_size=5,
    )
    for w in page.results:
        print(" ", w.doi, w.primary_title)
```

The output is the same as the async script's.

## What the client offers

| Attribute | Returns | Common methods | Extra helpers |
|---|---|---|---|
| `client.works` | `Work` | `get`, `search`, `iterate`, `collect`, `first`, `count`, `batch_get` | `exists`, `agency`, `latest_version`, `batch_get_by_doi`, `facets`, `sample`; `Work.retractions`, `Work.is_retracted`, `Work.tdm_links`, `Work.elsevier_pii`, `Work.preprint_dois` |
| `client.journals` | `Journal` | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count` | `dois_by_year`, `works(issn)` |
| `client.funders` | `Funder` | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count` | `descendants`, `works(funder_id, include_descendants=)` |
| `client.members` | `Member` | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count` | `works(id)` |
| `client.types` | `CrossrefType` | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count` (one unpaged fetch) | `works(type_id)` |
| `client.prefixes` | `Prefix` | `get`, `exists` only; `search`, `count`, `iterate` raise `ConfigurationError` | `works(prefix)` |
| `client.licenses` | `License` | `search`, `iterate`, `collect`, `first`, `count`; `get`, `exists` raise `ConfigurationError` | none |
| `client.data_citations` | `DataCitation` (beta) | `search`, `iterate`, `collect`, `first`, `count` | 0-based page numbers; see [data citations](usage/data-citations.md) |
| `client.retraction_watch` | `RetractionWatchRecord` | `download`, `iter_rows` | Retraction Watch CSV; see [retraction watch data](retraction-watch.md) |

`batch_get` works on `client.works` and on the scoped works resources such
as `client.journals.works(issn)`. Crossref has no `id` filter on the other
routes, so `batch_get` there raises `ConfigurationError` before any request
goes out. See [works](usage/works.md) for the shared list methods and
[paging](../guide/paging.md) for how `iterate`, `collect`, `first`, and
`count` behave.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/crossref](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/crossref):

- `quickstart.py`: get, search with filters and sort, cursor iteration.
- `batch_and_scopes.py`: batch DOI lookup, facets, scoped works, error handling.

## Next

- [Works](usage/works.md): search, filters, paging, batch lookup, retractions, facets, scoped routes.
- [Retraction Watch data](retraction-watch.md): the daily CSV with retraction reasons and notice natures.
- [Errors, retries, rate limits](upstream-quirks.md#exceptions).
- [Crossref quirks](upstream-quirks.md): live API behavior the client defends against.
- [API reference](reference.md).
