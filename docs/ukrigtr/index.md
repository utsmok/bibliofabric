---
title: "UKRI Gateway to Research"
---

# UKRI Gateway to Research

`bibliofabric.ukrigtr` is a Python client for the UKRI Gateway to Research GTR-3 API (`https://gtr.ukri.org/api/v3`). It exposes award, person, organisation, and outcome search and records, plus dataset metadata, under `client.v3`. Every call returns typed Pydantic models, and each client ships as an async class plus a generated sync twin.

The retired GTR-2 API (`https://gtr.ukri.org/gtr/api/`) and its resource modules were removed in `0.24.0` after UKRI retired GTR-2 in December 2026 (every request answered HTTP 410). `client.v3` is the sole UKRI surface; [Upstream quirks](upstream-quirks.md) keeps notes on GTR-3 behavior and historical GTR-2 behavior for reference.

The API needs no credentials. Gateway to Research publishes no numeric rate limit and asks clients to pace themselves; the client defaults to 2 requests per second. GtR is open and free to use under the Open Government Licence; the [terms of use](https://gtr.ukri.org/terms-of-use-for-gtr) govern API use.

The v3 API rejects page sizes under 20 and over 100 with HTTP 400, so the dialect clamps requested page sizes into that window (`min_page_size` 20, `max_page_size` 100). `batch_get` is disabled on every resource: upstream has no query that returns many records by id, so calling it raises `ConfigurationError` and you call `get()` per id.

## Quick start

```python
import asyncio

from bibliofabric.ukrigtr import UkriGtrClient


async def main() -> None:
    async with UkriGtrClient() as client:
        # A small award search.
        page = await client.v3.awards.search(query="graphene", page_size=20)
        print("awards mentioning graphene:", page.total)
        award = page.results[0]
        print(
            award.project_title, f"({award.grant_ref_number}, {award.project_status})"
        )

        # The award detail carries the funding value, abstract, and participants.
        detail = await client.v3.awards.get(award.id)
        print("funding:", detail.total_grant_value)
        for link in detail.links:
            organisation = link.organisation
            if organisation is not None and organisation.name:
                print("organisation:", organisation.name)


asyncio.run(main())
```

```text
awards mentioning graphene: 1017
```

## Sync quick start

`UkriGtrSyncClient` is generated from the async source and offers the same methods without `async` and `await`. The page [Async and sync clients](../guide/async-sync.md) explains when to use which.

```python
from bibliofabric.ukrigtr import UkriGtrSyncClient

with UkriGtrSyncClient() as client:
    page = client.v3.awards.search(query="graphene", page_size=20)
    print("awards:", page.total)
    detail = client.v3.awards.get(page.results[0].id)
    print(detail.project_title, detail.total_grant_value)
```

## What the client offers

All resources live under `client.v3`. See [The GTR-3 API](v3.md) for filters, sorting, `idtype`, and detailed usage.

| Attribute | Resource | Common methods | Client-specific methods |
|---|---|---|---|
| `client.v3.awards` | `/api/v3/awards`, `/api/v3/awards/{id}` | `search`, `iterate`, `collect`, `first`, `count`, `get`, `exists` | `outcomes` |
| `client.v3.persons` | `/api/v3/persons`, `/api/v3/persons/{id}` | the common methods | none |
| `client.v3.organisations` | `/api/v3/organisations`, `/api/v3/organisations/{id}` | the common methods | none |
| `client.v3.outcomes` | `/api/v3/outcomes`, `/api/v3/outcomes/{id}` | the common methods | none |
| `client.v3.metadata()` | `/api/v3/gtrmetadata` | none | dataset metadata |

## Examples

Runnable scripts live in [`packages/bibliofabric/examples/ukrigtr/`](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/ukrigtr):

- [`v3_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/ukrigtr/v3_quickstart.py) searches awards and reads one award detail, plus the outcomes and metadata routes of the GTR-3 API.

## Next

- [The GTR-3 API](v3.md) documents filters, sorting, and `idtype` lookups.
- [Upstream quirks](upstream-quirks.md) lists where the live API differs from its documentation.
- The [API reference](reference.md) is generated from the source.
