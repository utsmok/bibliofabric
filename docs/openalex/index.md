---
title: "OpenAlex"
---

# OpenAlex

The OpenAlex client (`bibliofabric.openalex`) searches and fetches scholarly metadata from the [OpenAlex API](https://docs.openalex.org/): works, authors, sources, institutions, topics, keywords, publishers, funders, awards, the per-copy `locations` index, and the `links` citation graph. Every call returns typed Pydantic models, and the client paces itself to OpenAlex's budget rules. Install bibliofabric first if you have not ([setup](../guide/setup.md)). An async client and a generated sync twin share the same API.

## Credentials

OpenAlex works without a key, but keyless traffic shares a $0.10/day budget per IP address and cannot use cursor paging past the first page. A free key raises the budget to $1/day and allows full cursor paging. Request one at [openalex.org/settings/api](https://openalex.org/settings/api) and set it as the `OPENALEX_API_KEY` environment variable, or put it in your `.env` file:

```bash
export OPENALEX_API_KEY="your-key"
```

The key travels as the `api_key` query parameter by default. Set `OPENALEX_AUTH_SCHEME=bearer` to send it as an `Authorization: Bearer` header instead. The rest of the settings (`OPENALEX_MAX_REQUESTS_PER_SECOND`, `OPENALEX_TIMEOUT`, and friends) are listed in [settings](../guide/settings.md).

## Quick start

```python
import asyncio

from bibliofabric.openalex import OpenAlexClient, WorksFilters


async def main():
    async with OpenAlexClient() as client:
        work = await client.works.get("W2741809807")
        print(work.title, f"({work.publication_year})")

        filters = WorksFilters(publication_year=2024, is_oa=True)
        page = await client.works.search(
            filters, query="photosynthesis", select=["id", "title"], page_size=3
        )
        print(f"{page.total} matches")
        for result in page.results:
            print(result.id, result.title)

        async for author in client.authors.iterate(query="chemistry", limit=3):
            print(author.display_name)


asyncio.run(main())
```

The script fetches one work by its OpenAlex id, runs one filtered search, and iterates over three authors. Run it from the directory that holds your `.env`, and it prints:

```text
The state of OA: a large-scale analysis of the prevalence and impact of Open Access articles (2018)
52625 matches
https://openalex.org/W4404316601 Photosynthesis Responses to the Infection with Plant Pathogens
https://openalex.org/W4400849166 Focus on photosynthesis
https://openalex.org/W4396605179 Perspectives on improving photosynthesis to increase crop yield
George Chappell Schatz
Gábor A. Somorjai
Thomas J. Meyer
```

## Sync quick start

`OpenAlexSyncClient` takes the same arguments and returns the same models; drop the `async` keywords and the event loop:

```python
from bibliofabric.openalex import OpenAlexSyncClient, WorksFilters


def main():
    with OpenAlexSyncClient() as client:
        work = client.works.get("W2741809807")
        print(work.title, f"({work.publication_year})")

        filters = WorksFilters(publication_year=2024, is_oa=True)
        page = client.works.search(
            filters, query="photosynthesis", select=["id", "title"], page_size=3
        )
        print(f"{page.total} matches")
        for result in page.results:
            print(result.id, result.title)


main()
```

The sync script prints the same title, match count, and three results as the async script. The search total changes as OpenAlex reindexes, so your number may differ. When to prefer which client is covered in [async and sync](../guide/async-sync.md).

## Budget and rate limit

`rate_limit()` asks OpenAlex for the state of your daily budget and costs nothing:

```python
import asyncio

from bibliofabric.openalex import OpenAlexClient


async def main():
    async with OpenAlexClient() as client:
        status = await client.rate_limit()
        print(status.summary())
        print(status.remaining_calls("list"), status.can_afford(10))


asyncio.run(main())
```

```text
$0.9963 USD remaining; 9,963 credits remaining; resets in 76754s; 30 req/s
9963 True
```

`summary()` condenses the answer into one line. `remaining_calls(endpoint)` reports the calls the remaining budget can still pay for on one endpoint, and `can_afford(n, endpoint)` checks one call against it. The budget resets 24 hours after your first request of a day, and the numbers move with your traffic; run the call when you need the current state.

## What the client offers

Every resource supports the common operations `get`, `search`, `iterate`, `collect`, `first`, `count`, and `batch_get`, plus OpenAlex's `sample`, `group_by`, and `iterate_group_by`. The `links` resource raises `ConfigurationError` for the operations its route cannot serve.

| Attribute | Returns | Extras on top of the common operations |
|---|---|---|
| `client.works` | `Work` | `search_scoped`, `sample` with corpus controls, `batch_get_by_doi`, `citing`, `referenced`, `oa_pdf_urls`, `paid_pdf_availability`, `buy_content_pdf` |
| `client.authors` | `Author` | `batch_get` |
| `client.sources` | `Source` | lookup by ISSN |
| `client.institutions` | `Institution` | lookup by ROR id |
| `client.topics` | `Topic` | |
| `client.keywords` | `Keyword` | slug ids such as `photosynthesis` |
| `client.publishers` | `Publisher` | lookup by ROR id |
| `client.funders` | `Funder` | lookup by ROR id |
| `client.awards` | `Award` | the widest filter model after works |
| `client.locations` | `LocationRecord` | namespaced ids (`doi:`, `pmh:`, `pmid:`, `mag:`) |
| `client.links` | `Link` | `origin`, `target` |

The client itself adds `autocomplete()` (free prefix search over nine entity types) and `rate_limit()` (your remaining daily budget, free). After each response, the read-only `client.last_rate_limit_headers` property holds the `x-ratelimit-*` headers. `get()` accepts bare OpenAlex ids (`W2741809807`), full URLs, DOIs, ORCIDs, ROR ids, ISSNs, PMIDs, and PMCIDs; the normalizers are described in [identifiers](../guide/identifiers.md).

## Examples

Runnable scripts live in [packages/bibliofabric/examples/openalex](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/openalex):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openalex/quickstart.py): get a work, count a query, one search page, bounded iteration.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openalex/sync_quickstart.py): the same calls with the sync client.
- [`search_and_iterate.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openalex/search_and_iterate.py): typed filters, scoped search, cursor iteration (needs a key).
- [`batch_and_citations.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openalex/batch_and_citations.py): batch DOI lookups and the citation-graph helpers.

Each script states its run command in its docstring.

## Next

- [Works](usage/works.md): the endpoint most people start with.
- [OQL and OQO](usage/oql.md): plain-English queries and their JSON twin.
- [Errors, retries, and rate limits](upstream-quirks.md#errors-retries-and-rate-limits): what a daily budget means for your run.
- [Upstream quirks](upstream-quirks.md): where the live API differs from its documentation.
- [API reference](reference.md): every class and filter model.
