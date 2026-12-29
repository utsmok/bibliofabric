---
title: "bioRxiv and medRxiv"
---

# bioRxiv and medRxiv

The rxiv client (`bibliofabric.rxiv`) reads metadata from the [bioRxiv and medRxiv API](https://api.biorxiv.org/); one client serves both preprint servers. It fetches every version of a preprint by DOI, lists posts in a date window, follows the links from preprints to the journal articles they became, lists preprints that declare one funder, and reads the monthly and yearly content and usage statistics. Install bibliofabric first if you have not ([setup](../guide/setup.md)). An async client and a generated sync twin share the same API.

## Credentials

The API needs no credentials. The client reads only pacing settings from the `RXIV_` environment prefix; see [settings](../guide/settings.md).

## Quick start

```python
import asyncio

from bibliofabric.rxiv import RxivClient


async def main():
    async with RxivClient() as client:
        versions = await client.details.by_doi("10.1101/339747")
        print([(v.version_number, v.date) for v in versions])

        page = await client.details.search("2026-11-01", "2026-11-01", server="medrxiv")
        print(page.total, "|", page.results[0].title)

        stats = await client.statistics.content("y")
        print("years:", len(stats), "|", stats[-1].year, stats[-1].new_papers)


asyncio.run(main())
```

The script fetches every version of one preprint, one page of a day's medRxiv posts, and the yearly content statistics. Run it and it prints:

```text
[('1', '2018-06-05'), ('2', '2019-02-07'), ('3', '2019-02-07'), ('4', '2019-05-10')]
43 | Which Attention Helps? A Slide-Level Ablation of Attention-Augmented CNNs for Serous Ovarian Carcinoma Grading
years: 14 | 2026 50709
```

The posts of one day keep arriving, so your page total and title will differ.

## Sync quick start

`RxivSyncClient` has the same methods without `await`:

```python
from bibliofabric.rxiv import RxivSyncClient


def main():
    with RxivSyncClient() as client:
        versions = client.details.by_doi("10.1101/339747")
        print([(v.version_number, v.date) for v in versions])

        page = client.published.search("2026-11-01", "2026-11-01")
        print(page.total, "|", page.results[0].published_doi)


main()
```

```text
[('1', '2018-06-05'), ('2', '2019-02-07'), ('3', '2019-02-07'), ('4', '2019-05-10')]
1 | 10.1111/pce.71008
```

When to prefer which client is covered in [async and sync](../guide/async-sync.md).

## What the client offers

These routes page by an offset in the path, so they do not use the generic `search(query=...)` interface; each resource documents its own arguments. `details`, `published`, and `funders` also have `collect()`, which gathers `iterate()` output into a list bounded by `limit`. None of these resources has `batch_get`, because the API has no batch id lookup; `details`, `published`, and `funders` have `first()` and `count()`, and `statistics` returns plain lists.

| Attribute | Returns | Methods |
|---|---|---|
| `client.details` | `Preprint` | `by_doi(doi, server=)`, `search(start, end, server=, cursor=, category=)`, `iterate(...)`, `collect(...)`, `first(...)`, `count(...)`, `recent(server, posts= or days=, category=)`, `download_jats(preprint, server=, version=)` |
| `client.published` | `PublishedArticle` | `by_doi(doi, server=)`, `search(start, end, server=, cursor=)`, `iterate(...)`, `collect(...)`, `first(...)`, `count(...)`, `search_by_publisher(prefix, start, end, cursor=)`, `iterate_by_publisher(...)`, `search_biorxiv(start, end, cursor=)`, `iterate_biorxiv(...)`, `recent(posts= or days=)` |
| `client.funders` | `Preprint` | `search(ror_id, start, end, server=, cursor=, category=)`, `iterate(...)`, `collect(...)`, `first(...)`, `count(...)` |
| `client.statistics` | `ContentStatistic` / `UsageStatistic` | `content(interval)`, `usage(server, interval)` |

`server` is `biorxiv` or `medrxiv` everywhere. Dates are `YYYY-MM-DD` strings or `date` and `datetime` objects. `by_doi()` accepts the preprint DOI and, on `published`, the journal DOI too; the DOI may be pasted as a `doi.org` URL or as the content page URL of bioRxiv or medRxiv (for example `https://www.biorxiv.org/content/10.1101/339747v1.full`), version suffix included. A content URL names its server, so the `server` argument of `by_doi()` may stay unset. Without a named server, both `by_doi()` methods ask bioRxiv first and then medRxiv, because the wrong server answers an empty collection. The helpers `date_range()` and `server_segment()` build path segments if you need them.

## Examples

Runnable scripts live in [packages/bibliofabric/examples/rxiv](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/rxiv):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/rxiv/quickstart.py): versions by DOI, a date window, bounded collect.
- [`rxiv_sync.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/rxiv/rxiv_sync.py): the sync client and published-article links.
- [`published_links.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/rxiv/published_links.py): preprint-to-journal links for bioRxiv and medRxiv.

Each script states its run command in its docstring.

## Next

- [Preprint details](usage/details.md): versions by DOI and posts by date window.
- [JATS XML](usage/jats.md): the article source of one version.
- [Published articles](usage/published.md): the preprint-to-journal links.
- [Funders and statistics](usage/funders.md): funding declarations and the monthly counts.
- [Upstream quirks](upstream-quirks.md): where the live API behaves strangely.
- [API reference](reference.md): every class and model.
