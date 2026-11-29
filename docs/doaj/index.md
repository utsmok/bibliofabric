---
title: "DOAJ"
---

# DOAJ

The Doaj client (`bibliofabric.doaj`) reads the [DOAJ API v4](https://doaj.org/api/docs):
the directory's journal and article search routes. It resolves journals by
ISSN and articles by DOI, returns typed Pydantic models, and enforces the
paging limits of the API. An async client and a generated sync twin expose
the same calls.

## Credentials

The API needs no credentials. The client paces itself to one request per
second (DOAJ documents two per second with bursts of five); tune it with
`DOAJ_MAX_REQUESTS_PER_SECOND` and `DOAJ_MAX_CONCURRENCY`, as the
[settings guide](../guide/settings.md) describes.

## Quick start

```python
import asyncio

from bibliofabric.doaj import DoajClient


async def main() -> None:
    async with DoajClient() as client:
        journal = await client.journals.get("1932-6203")
        print(journal.title, "-", journal.publisher_name)

        article = await client.articles.get("10.3389/fpubh.2020.00115")
        print(article.title, f"({article.bibjson.year})")

        page = await client.journals.search(query="title:climate", page_size=3)
        print(page.total, "journals match title:climate")
        for row in page.results:
            print(" ", row.issns, row.title)


asyncio.run(main())
```

```text
PLoS ONE - Public Library of Science (PLoS)
Hunger in Vulnerable Families in Southeastern Europe: Associations With Mental Health and Violence (2020)
28 journals match title:climate
  ['2624-9553'] Frontiers in Climate
  ['2752-5295'] Environmental Research: Climate
  ['1674-9278'] Advances in Climate Change Research
```

## Sync quick start

```python
from bibliofabric.doaj import DoajSyncClient

with DoajSyncClient() as client:
    journal = client.journals.get("1932-6203")
    print(journal.title, "-", journal.publisher_name)

    page = client.journals.search(query="title:climate", page_size=3)
    print(page.total, "journals match title:climate")
```

The first two output lines match the async script above. The sync client
uses plain `httpx.Client` and never starts or touches an event loop, so it
fits scripts, notebooks, and threads; see
[async and sync clients](../guide/async-sync.md).

## What the client offers

| Attribute | Returns | Methods | `get()` accepts |
|---|---|---|---|
| `client.journals` | `Journal` records | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`, `download_csv` | ISSN (grouped, compact, `ISSN 1234-5678`, Portal URL, or `doaj.org/toc/` URL), or a record id and `doaj.org/journal/` URL |
| `client.articles` | `Article` records | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count` | DOI (bare or URL), or a record id and `doaj.org/article/` URL |

DOAJ carries the query in the path and has no listing route, so every read
goes through a search. `batch_get` raises `ConfigurationError` on both
resources because the API has no multi-id route; call `get()` per id. One
query reaches at most
1,000 records; for the whole journal registry use `download_csv()`, which
streams the public CSV export of every journal. `select=` raises
`ConfigurationError` on both resources because DOAJ has no field selection.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/doaj](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/doaj):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/doaj/quickstart.py): journal by ISSN, article by DOI, search, and a bounded iterate.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/doaj/sync_quickstart.py): the same calls with the sync client.
- [`journal_check.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/doaj/journal_check.py): check a list of ISSNs against DOAJ and count each journal's articles.
- [`download_journal_csv.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/doaj/download_journal_csv.py): stream the journal CSV export behind an explicit flag.

## Next

- [Journals](journals.md): the record model, search, sorting, and the CSV export.
- [Articles](articles.md): the record model and the DOI lookup.
- [Upstream quirks](upstream-quirks.md): what the live API does differently from its documentation.
- [API reference](reference.md): every public class generated from the source.
