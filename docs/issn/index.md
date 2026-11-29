# ISSN Portal

The ISSN client (`bibliofabric.issn`) reads records from the [ISSN Portal](https://portal.issn.org/): individual ISSN and ISSN-L records as JSON-LD, the free title search over the Portal's HTML result page, and the list of Title Word Abbreviations (LTWA). Every call returns typed Pydantic models, and every async class has a sync twin.

## Credentials

The Portal needs no credentials. Every wrapped route is free; the client paces itself at one request per second out of courtesy. The SRU Search API and OAI-PMH need a paid subscription and are not wrapped. The `IssnSettings` class reads tunables from `ISSN_`-prefixed environment variables; see [Settings](../guide/settings.md).

## Quick start

```python
import asyncio

from bibliofabric.issn import IssnClient


async def main() -> None:
    async with IssnClient() as client:
        record = await client.records.get("0028-0836")
        print(record.title, "-", record.format)

        cluster = await client.issn_l.get("1476-4687")
        print([(p.identifier, p.format) for p in cluster.has_part])

        page = await client.search.page("0028-0836")
        print(page.total, [(h.issn, h.title) for h in page.hits])

        table = await client.ltwa.page(search="journal", languages=["eng"])
        print(table.entries[0])


asyncio.run(main())
```

```text
Nature. - medium:Print
[('1476-4687', 'medium:Online'), ('0028-0836', 'medium:Print')]
6 [('0028-0836', 'Nature (London)'), ('1476-4687', 'Nature (Basingstoke. Online)'), ('0090-0028', 'Nature. New biology (London)'), ('0300-8746', 'Nature. Physical science (London)'), ('1746-4366', 'Nurture (London)'), ('0266-6561', 'Nature. Directory of biologicals')]
word='journal' abbreviation='J.' language='English'
```

The client sends `Accept: application/ld+json` on every request. Record models keep unknown keys, and `record.raw` holds the untouched JSON-LD node for fields the model does not carry yet. Totals change as the Portal re-indexes, so your search total may differ.

## Sync quick start

The generated twin `IssnSyncClient` has the same API and works in plain scripts, in Jupyter, and inside a running event loop. See [Async and sync clients](../guide/async-sync.md) for when to pick which.

```python
from bibliofabric.issn import IssnSyncClient

with IssnSyncClient() as client:
    record = client.records.get("0028-0836")
    print(record.title, "-", record.format)

    for hit in client.search.iterate("open access", limit=3):
        print(hit.issn, "-", hit.title)
```

```text
Nature. - medium:Print
2771-0580 - ENT (Manchester, Conn.)
2053-079X - OA epidemiology
2771-0610 - Urology (Manchester, Conn.)
```

## What the client offers

| Attribute | Returns | Methods |
|---|---|---|
| `client.records` | `IssnRecord` | `get`, `raw`, `exists`; the inherited `search`, `iterate`, `collect`, `first`, and `count` raise `ConfigurationError` naming the `client.search` method to use instead, and `batch_get` raises `ConfigurationError` because the Portal has no list route |
| `client.issn_l` | `IssnLRecord` | `get`, `raw`, `exists` (accept any member ISSN of a cluster), plus `download_table()` |
| `client.search` | `SearchPage` of `SearchHit` | `page`, `iterate`, `count`; a scrape of the Portal's HTML result page |
| `client.ltwa` | `LtwaPage` of `LtwaEntry` | `page`, `iterate`; a scrape of the abbreviation table |

Top-level helpers: `is_valid_issn(value)` checks the check digit, `require_issn(value)` normalizes any identifier spelling or raises `ConfigurationError`, and `iter_issn_to_issn_l(path)` and `iter_issn_l_clusters(path)` stream the downloaded ISSN-L table.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/issn](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/issn):

- `quickstart.py`: record, cluster resolution, search, iterate.
- `issn_l_resolution.py`: resolve clusters online, or offline from the downloaded table.
- `ltwa_abbreviations.py`: look up abbreviations for a word list.
- `sync_quickstart.py`: the same workflow with `IssnSyncClient`.

## Next

- [ISSN and ISSN-L records](records.md).
- [Free search](search.md).
- [Title Word Abbreviations](ltwa.md).
- [Upstream quirks](upstream-quirks.md) and the [API reference](reference.md).
