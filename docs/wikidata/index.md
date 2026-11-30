---
title: "Wikidata"
---

# Wikidata

`bibliofabric.wikidata` is a Python client for Wikidata's three read interfaces: the MediaWiki Action API (`wbgetentities`, `wbsearchentities`, `wbgetclaims`), the Wikibase REST API (items, properties, statements, lexemes), and the SPARQL query service. Every call returns typed Pydantic models, id batches are chunked at the API's 50-id limit, and each client ships as an async class plus a generated sync twin.

The APIs need no credentials, but Wikidata asks every client for a descriptive `User-Agent` with contact information; `WikidataSettings` builds it, and `WIKIDATA_USER_AGENT` and `WIKIDATA_MAILTO` override its parts.

## Quick start

```python
import asyncio

from bibliofabric.wikidata import WikidataClient


async def main() -> None:
    async with WikidataClient() as client:
        entity = await client.entities.get(
            "Q42", select=["labels", "descriptions", "sitelinks"]
        )
        print(entity.id, "-", entity.description())
        print("enwiki:", entity.sitelinks["enwiki"].title)

        page = await client.entities.search(
            query="ada lovelace", entity_type="item", page_size=3
        )
        print("hits:", [(hit.id, hit.label) for hit in page.results])

        result = await client.sparql.query("ASK { wd:Q42 wdt:P31 wd:Q5 . }")
        print("Douglas Adams is a human:", result.boolean)


asyncio.run(main())
```

```text
Q42 - British science fiction writer and humorist (1952
enwiki: Douglas Adams
hits: [('Q7259', 'Ada Lovelace'), ('Q114068528', 'Ada Lovelace'), ('Q87282992', 'Ada Lovelace')]
Douglas Adams is a human: True
```

The output above trims the description, which ends with the years Douglas Adams lived. Upstream quirk: Q42 currently answers no English label, so `entity.label()` returns `None`; the description answers normally. The [upstream quirks](upstream-quirks.md) page has the details.

## Sync quick start

`WikidataSyncClient` is generated from the async source and offers the same methods without `async` and `await`. It never touches an event loop, so it works in scripts, in threads, and inside a running loop. The page [Async and sync clients](../guide/async-sync.md) explains when to use which.

```python
from bibliofabric.wikidata import WikidataSyncClient

with WikidataSyncClient() as client:
    batch = client.entities.batch_get(["Q42", "P31", "L1"], select=["labels"])
    for entity_id, item in sorted(batch.items()):
        print("batch", entity_id, item.label() or "(no en label)")

    result = client.sparql.query("ASK { wd:Q42 wdt:P31 wd:Q5 . }")
    print("Douglas Adams is a human:", result.boolean)
```

```text
batch L1 (no en label)
batch P31 instance of
batch Q42 (no en label)
Douglas Adams is a human: True
```

## What the client offers

| Attribute | Resource | Common methods | Client-specific methods |
|---|---|---|---|
| `client.entities` | `wbgetentities` and `wbsearchentities` | `get`, `exists`, `batch_get` (chunks at 50 ids), `search`, `iterate`, `collect`, `first`; `count` raises `ConfigurationError` | `iterate_ids` |
| `client.claims` | `wbgetclaims` | none of the common methods | `get` |
| `client.sitelinks` | `wbgetentities` site links | none of the common methods | `get` |
| `client.items` | REST item routes | `get`, `search`, `suggest` | `label`, `label_with_fallback`, `description`, `description_with_fallback`, `sitelink` |
| `client.properties` | REST property routes | `get`, `search`, `suggest` | `datatypes` |
| `client.statements` | REST statement routes | none of the common methods | `for_entity`, `get` |
| `client.entity_data` | `Special:EntityData` | `get` | `negotiate` |
| `client.lexemes` | WikibaseLexeme REST routes | `get` | none |
| `client.utilities` | Action API utility modules | none of the common methods | `available_badges`, `format_entities`, `format_value`, `parse_value`, `suggestions`, `check_constraints` |
| `client.sparql` | SPARQL query service | none of the common methods | `query`, `query_post`, `query_text` |

The table lists what each resource defines. Calling a method the resource does not define raises `AttributeError`; a method that exists but does not apply, such as `entities.count()`, raises `ConfigurationError` before any request. The shared behavior of the common methods is described in [Paging](../guide/paging.md) and [Search](../guide/search.md).

## Examples

Runnable scripts live in [`packages/bibliofabric/examples/wikidata/`](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/wikidata):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/wikidata/quickstart.py) gets an entity, searches, iterates a few hits, and runs one SPARQL query.
- [`external_ids.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/wikidata/external_ids.py) finds the Wikidata item behind a DOI or an ORCID iD.
- [`entity_sync.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/wikidata/entity_sync.py) uses the sync client for entity lookup, batching, and one ASK query.

## Next

- [Entities](usage/entities.md) covers `wbgetentities`, batching, and id iteration.
- [SPARQL](usage/sparql.md) covers the query service and how the two hosts share one rate limit.
- [Upstream quirks](upstream-quirks.md) lists where the live services differ from their documentation.
- The [API reference](reference.md) is generated from the source.
