---
title: "Wanfang"
---

# Wanfang

The Wanfang client (`bibliofabric.wanfang`) reads the open search API of
Wanfang Data (万方数据, `api.wfdata.com`), one of the two large Chinese
scholarly databases. It covers Chinese journal articles, theses, and
conference papers by default, with titles, authors, abstracts, keywords,
DOIs, volume, issue, and pages, plus citation counts and funding. Calls
return typed Pydantic models through an async client and a generated sync
twin.

The client speaks the published API of the Wanfang open platform. No key
was available while the client was written, so everything beyond the
keyless 401 answer is built from the platform's API reference and from
PaperSeek's adapter against the same routes; the upstream quirks page says
what is verified live and what is not. Mark your first runs against a real
key accordingly.

## Credentials

Every request needs an AppKey from a subscription on the open platform:

1. Log in at `https://ai.wfdata.com` (the successor of `open.wf.pub`).
2. Subscribe to the literature search API; institutions get keys through
   their account managers.
3. Read the key under "我的订阅".
4. Export `WANFANG_API_KEY` or pass `api_key=` to the client.

The client sends the key as the `X-App-Key` header and refuses to start
without one, because the API answers 401 for every keyless call.

```python
from bibliofabric.wanfang import WanfangClient

client = WanfangClient(api_key="your-key")  # or WANFANG_API_KEY in the environment
```

## Quick start

```python
import asyncio

from bibliofabric.wanfang import WanfangClient


async def main() -> None:
    async with WanfangClient(api_key="your-key") as client:
        page = await client.works.search(
            query="(数字治理 OR 智慧治理) AND 乡村振兴", page_size=10
        )
        print(page.total, "records")
        for work in page.results:
            print(work.year, work.title, f"[{work.venue}]")

        work = await client.works.get("dbch202004054")
        print(work.venue, work.doi, work.url)


asyncio.run(main())
```

The `query` is a Wanfang PQ expression. Field names accept Chinese
aliases: `标题:数字治理` searches titles, `年份:[2020 TO 2024]` bounds the
publication year, `被引频次:[100 TO *]` asks for cited works, and bare
words search the default fields. Combine with `AND`, `OR`, `NOT`, and
parentheses.

## Sync quick start

```python
from bibliofabric.wanfang import WanfangSyncClient

with WanfangSyncClient(api_key="your-key") as client:
    page = client.works.search(query="乡村振兴 AND 数字治理", page_size=5)
    print(page.total)
```

## What the client covers

| Route | Resource | Methods |
|---|---|---|
|`POST /openwanfang/getQuery`|`client.works`|`search()`, `first()`, `count()`, `iterate()`, `collect()`, `batch_get()`|
|`POST /openwanfang/getDoc`|`client.works`|`get(id, collection=...)`|

The vector-search route (`/vectorsearch/query`) of the platform is not
wrapped; it returns full-text sentence fragments, not records, and is on
the deferred list. `batch_get` joins ids into one `Id:(a OR b)` PQ
expression per chunk of 50; that syntax follows the published filter
examples and has not been run against a live key.

Deep paging stops at 5000 records per query: a window past that boundary
raises `ConfigurationError` instead of silently returning nothing.
`filters=` takes a mapping (`{"Type": "(Periodical OR Thesis)"}`) or a
`WanfangFilters` model, and becomes the API's `filters` array.
`select=` becomes the `returned_fields` array. `sort=` takes
`"field"` or `"field:asc|desc"` values and becomes the nested `sort`
object. The collections default to `OpenPeriodicalChi`, `OpenThesis`, and
`OpenConference`; `params={"collections": [...]}` searches others (the
platform also serves patents, standards, laws, and more).

## Fields

`WanfangWork` keeps the fields that carry data: `resource_type`
(`Periodical`, `Thesis`, `Conference`), `id`, `title`, `creator` (Chinese
names with pinyin duplicates dropped), `year`, `venue` (journal title,
meeting title, or degree-granting organization and degree), `volume`,
`issue`, `pages`, `doi`, `issn`, `keywords`, `abstract`,
`cited_by_count`, `language`, `is_oa`, `core_journal`, and `fund`. The
full field map of the API, unwrapped, stays in `fields`; everything the
typed fields do not cover (publish dates, organizations, degrees) also
stays in `model_extra`.
