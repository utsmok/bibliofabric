---
title: "DBLP"
---

# DBLP

The DBLP client (`bibliofabric.dblp`) reads the [DBLP search API](https://dblp.org/faq/How+to+use+the+dblp+search+API.html):
publication, person, and venue search plus the per-record XML pages. It
returns typed Pydantic models and enforces the paging limits and the one
request per second pace that DBLP asks API consumers to keep. An async
client and a generated sync twin expose the same calls.

## Credentials

Every DBLP route is public, so there are no credentials and no key
settings. The client defaults to one request per second on one connection;
tune it with `DBLP_MAX_REQUESTS_PER_SECOND` and `DBLP_MAX_CONCURRENCY`, as
the [settings guide](../guide/settings.md) describes.

## Quick start

```python
import asyncio

from bibliofabric.dblp import DblpClient


async def main() -> None:
    async with DblpClient() as client:
        page = await client.publications.search(query="database", page_size=3)
        print(f"{page.total} publications match 'database'; first:")
        for row in page.results:
            print(" ", row.key, "-", row.title)

        page = await client.authors.search(query="gerhard weikum")
        author = page.results[0]
        print("author:", author.name, f"({author.pid})")

        page = await client.venues.search(query="sigmod")
        print(f"{page.total} venues match 'sigmod'; first:", page.results[0].name)

        record = await client.records.get("journals/biodb/JoshiMKJIS25")
        print("record:", record.pubtype, record.key)


asyncio.run(main())
```

```text
64983 publications match 'database'; first:
  journals/biodb/JoshiMKJIS25 - GenDiS3 database: census on the prevalence of protein domain superfamilies of known structure in the entire sequence database.
author: Gerhard Weikum (w/GerhardWeikum)
6 venues match 'sigmod'; first: ACM SIGACT-SIGMOD-SIGART Symposium on Principles of Database Systems (PODS)
record: article journals/biodb/JoshiMKJIS25
```

## Sync quick start

```python
from bibliofabric.dblp import DblpSyncClient

with DblpSyncClient() as client:
    page = client.publications.search(query="database", page_size=3)
    print(page.total, "publications match")
    record = client.records.get("journals/biodb/JoshiMKJIS25")
    print(record.pubtype, record.key)
```

The first lines match the async script above. The sync client uses plain
`httpx.Client` and never starts or touches an event loop, so it fits
scripts, notebooks, and threads; see
[async and sync clients](../guide/async-sync.md).

## What the client offers

| Attribute | Returns | Methods |
|---|---|---|
| `client.publications` | `Publication` records | `search`, `iterate`, `collect`, `first`, `count` |
| `client.authors` | `Author` records | `search`, `iterate`, `collect`, `first`, `count` |
| `client.venues` | `Venue` records | `search`, `iterate`, `collect`, `first`, `count` |
| `client.records` | `PublicationRecord` records | `get`, `exists` |

DBLP has no single-record JSON route for search hits and no batch route,
so `get`, `exists`, and `batch_get` raise `ConfigurationError` on the three
search resources; the record pages are their own resource, `client.records`,
whose `get()` accepts the bare DBLP key and the `dblp.org/rec/` URL in its
spellings. `select=` raises `ConfigurationError` everywhere because DBLP
has no field selection. The query terms a caller sends are prefix-matched:
DBLP searches `database*` for the query `database`, and `Page.meta`
carries the prefix completions with their hit counts.

## Identification

The client targets api.dblp.org version 1 and names itself in every request with an `app=` query parameter, which DBLP uses to attribute API traffic. The default value is `bibliofabric_<version>`. Set the `DBLP_APP` environment variable or pass `app=` to the constructor to send your own name, and pass `app=""` to send none.

## The bot challenge

DBLP fronts every host with [Anubis](https://anubis.techaro.lol). A client
without the challenge cookie receives an HTML proof-of-work page (HTTP 202)
instead of JSON on first contact. A browser visit to https://dblp.org once
issues the cookie, which then works for the API; pass it through a
pre-warmed `http_client=`, as the example scripts do. See
[upstream quirks](upstream-quirks.md).

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/dblp](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/dblp):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/dblp/quickstart.py): publication, person, and venue search plus one record page.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/dblp/sync_quickstart.py): the same calls with the sync client.

## Next

- [Publications](publications.md): the publication search and the record pages.
- [Authors](authors.md): the person search and person ids.
- [Venues](venues.md): the venue search.
- [Upstream quirks](upstream-quirks.md): what the live API does differently from its FAQ.
- [API reference](reference.md): every public class generated from the source.
