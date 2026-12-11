---
title: "arXiv"
---

# arXiv

The arXiv client (`bibliofabric.arxiv`) searches arXiv and looks up papers by id through the query route of the [arXiv API](https://info.arxiv.org/help/api/). It parses the Atom feeds into Pydantic models, builds `search_query` strings with small helpers, and paces requests at one every three seconds over one connection, as the [arXiv terms of use](https://info.arxiv.org/help/api/tou.html) ask. Install bibliofabric first if you have not ([setup](../guide/setup.md)). An async client and a generated sync twin share the same API.

## Credentials

The API needs no credentials. The client reads only pacing settings from the `ARXIV_` environment prefix; see [settings](../guide/settings.md).

## Quick start

```python
import asyncio

from bibliofabric.arxiv import ArxivClient


async def main():
    async with ArxivClient() as client:
        paper = await client.query.get("1706.03762")
        print(paper.title, f"(v{paper.version_number}, {paper.primary_category})")
        print(paper.pdf_url)

        page = await client.query.search(
            query="au:maldacena AND cat:hep-th", page_size=3
        )
        print(f"{page.total} matches")
        for record in page.results:
            print(record.arxiv_id, record.title)


asyncio.run(main())
```

The script fetches one paper by id, then runs one search in the arXiv query syntax (`au:` author, `cat:` category). Run it and it prints:

```text
Attention Is All You Need (v7, cs.CL)
https://arxiv.org/pdf/1706.03762v7
178 matches
2303.11534 A simple quantum system that describes a black hole
1105.5632 Einstein Gravity from Conformal Gravity
1410.6753 The symmetry and simplicity of the laws of physics and the Higgs boson
```

The search total and hits move as arXiv ingests new papers, so your numbers may differ. `search()` takes one `sort` value such as `"submitted_date:desc"` (`relevance`, `submitted_date`, `updated`, with `:asc`/`:desc`).

## Sync quick start

`ArxivSyncClient` has the same methods without `await`:

```python
from bibliofabric.arxiv import ArxivSyncClient


def main():
    with ArxivSyncClient() as client:
        paper = client.query.get("1706.03762")
        print(paper.title, f"(v{paper.version_number}, {paper.primary_category})")

        total = client.query.count(query="cat:q-bio.PE")
        print(f"{total} q-bio.PE papers")


main()
```

```text
Attention Is All You Need (v7, cs.CL)
13437 q-bio.PE papers
```

The count reflects the live index and moves over time. When to prefer which client is covered in [async and sync](../guide/async-sync.md).

## What the client offers

`ArxivClient` exposes two resources. `client.query` talks to `GET https://export.arxiv.org/api/query`, the one read route of the query API. Every result is one paper version as an `ArxivEntry`.

| Attribute | Returns | Methods |
|---|---|---|
| `client.query` | `ArxivEntry` | `search`, `iterate`, `collect`, `first`, `get`, `exists`, `batch_get`, `count` |
| `client.oai` | OAI-PMH answer models | `identify`, `list_metadata_formats`, `list_sets`, `list_identifiers`, `list_records`, `get_record`, `iterate_pages`, `iterate_records`, `iterate_identifiers` |

There are no server-side filters or `select`, because the API has one query string and an `id_list`. The helpers `clause()`, `date_range()`, and `combine()` build query strings; `parse_feed()` exposes the raw feed for custom parsing. `client.query.get()` accepts new-style ids (`1706.03762`), old-style ids (`hep-th/9711200`), versions (`1706.03762v1`), and the `arXiv:` and `https://arxiv.org/abs/` forms.

## OAI-PMH

arXiv also serves an [OAI-PMH 2.0](https://info.arxiv.org/help/oa/index.html) endpoint on a separate host, `https://oaipmh.arxiv.org/oai`. `client.oai` is the shared [core harvester](../bibliofabric/oai.md) mounted on that endpoint: it answers `Identify`, `ListMetadataFormats`, `ListSets`, `ListIdentifiers`, `ListRecords`, and `GetRecord`, and the iterators follow resumption tokens. Requests carry `metadataPrefix="arXiv"` (the full arXiv metadata; `oai_dc` is also served, and then each record also carries the typed `OaiRecord.dublin_core` parse) and share the rate budget with `client.query`, so the two hosts together still pace at one request every three seconds. The OAI host receives no Atom `Accept` header:

```python
answer = await client.oai.get_record("oai:arXiv.org:1706.03762", "arXiv")
print(answer.record.metadata_prefix)
```

```text
arXiv
```

With `oai_dc` the record also carries the typed `dublin_core` parse:

```python
answer = await client.oai.get_record("oai:arXiv.org:2005.14165v4", "oai_dc")
dc = answer.record.dublin_core
print(dc.title)
print(dc.creator[:3])
```

```text
Language Models are Few-Shot Learners
['Brown, Tom B.', 'Mann, Benjamin', 'Ryder, Nick']
```

## Examples

Runnable scripts live in [packages/bibliofabric/examples/arxiv](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/arxiv):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/arxiv/quickstart.py): get, search, and bounded iterate.
- [`arxiv_sync.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/arxiv/arxiv_sync.py): the sync client and batch lookups by id.
- [`query_builder.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/arxiv/query_builder.py): the clause, date range, and combine helpers.

Each script states its run command in its docstring. Beware the pace: every request waits at least three seconds, so a script with six calls takes about half a minute.

## Next

- [Query](query.md): search syntax, paging, lookups by id, and the query-string helpers.
- [Upstream quirks](upstream-quirks.md): what the live API does differently from its documentation.
- [API reference](reference.md): every class, helper, and constant.
