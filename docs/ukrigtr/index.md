---
title: "UKRI Gateway to Research"
---

# UKRI Gateway to Research

`bibliofabric.ukrigtr` is a Python client for the UKRI Gateway to Research. It wraps the GTR-3 service (`https://gtr.ukri.org/api/v3`) under `client.v3` with award, person, organisation, and outcome search and records, and the dataset metadata route, and it still carries the retired GTR-2 resources. Every call returns typed Pydantic models, and each client ships as an async class plus a generated sync twin.

The GTR-2 API (`https://gtr.ukri.org/gtr/api/`) was retired by UKRI in December 2026: every request to it answers HTTP 410 with a JSON body naming the replacement. A GTR-2 call therefore raises `RetiredApiError`, whose message names `client.v3` as the replacement; it never falls back to a generic error. The GTR-2 resources stay on the client until their removal is decided, and [Upstream quirks](upstream-quirks.md) keeps their documented behavior for reference.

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

Every attribute in this table targets the retired GTR-2 API and raises `RetiredApiError` when called. [The GTR-3 API](v3.md) documents `client.v3`, the working surface.

| Attribute | Resource | Common methods | Client-specific methods |
|---|---|---|---|
| `client.projects` | `/projects`, `/projects/{id}`, and the per-project sub-routes | `search`, `iterate`, `collect`, `first`, `count`, `get`, `exists` | `funds`, `persons`, `organisations`, `outcomes` |
| `client.persons` | `/persons`, `/persons/{id}`, and the per-person sub-routes | the common methods | `projects`, `organisations` |
| `client.organisations` | `/organisations`, `/organisations/{id}`, and the per-organisation sub-routes | the common methods | `funds`, `persons`, `projects` |
| `client.funds` | `/funds`, `/funds/{id}` | the common methods | none |
| `client.outcomes` | `/outcomes` (all types merged) | `search`, `first`, `count`; `iterate` and `collect` raise `ConfigurationError` | 13 typed resources; see below |
| `client.configs` | `/configs/{resource}` and `/examples` | `get` | `examples` |

The typed resources on `client.outcomes` offer `search`, `iterate`, `collect`, `first`, `count`, `get`, and `exists` against one outcome type each, plus `for_project(id)` for the project-scoped route: `key_findings`, `impact_summaries`, `publications`, `collaborations`, `intellectual_properties`, `policy_influences`, `products`, `research_materials`, `spin_outs`, `further_fundings`, `disseminations`, `artistic_products`, and `software_products`. Upstream serves no per-type route for exploitation, other research item, or research database and model outcomes; accessing those attributes raises `ConfigurationError`, and the records still appear in the merged `/outcomes` stream.

Search takes `query` (the `q` parameter) and `sort` (a field code with an optional `asc` or `desc`, for example `"pro.sd desc"`); `client.configs.get("projects")` lists the field codes. The shared behavior of `search`, `iterate`, `collect`, `first`, and `count` is described in [Paging](../guide/paging.md), and `query` strings in [Search](../guide/search.md).

## The GTR-3 API

The working Gateway to Research service is the GTR-3 API at `https://gtr.ukri.org/api/v3`, mounted on this client as `client.v3` with `awards`, `persons`, `organisations`, `outcomes`, and `metadata()`. It uses the same dataset with different routes and records; [The GTR-3 API](v3.md) is the how-to page for it.

## Examples

Runnable scripts live in [`packages/bibliofabric/examples/ukrigtr/`](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/ukrigtr):

- [`v3_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/ukrigtr/v3_quickstart.py) searches awards, reads one award detail, and the outcomes and metadata routes of the GTR-3 API. This is the script to run.
- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/ukrigtr/quickstart.py) and [`project_outcomes.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/ukrigtr/project_outcomes.py) call the retired GTR-2 API and now answer with `RetiredApiError`; they document the resource shape until the GTR-2 removal is decided.

## Next

- [Upstream quirks](upstream-quirks.md) lists where the live API differs from its documentation.
- The [API reference](reference.md) is generated from the source.
