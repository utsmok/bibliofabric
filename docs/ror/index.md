---
title: "ROR"
---

# ROR

The Ror client (`bibliofabric.ror`) reads the [ROR API v2](https://ror.readme.io/docs/rest-api):
research organizations, their names, locations, external ids, and
relationships. It also lists and downloads the registry data dumps that ROR
publishes on Zenodo, and it matches free-text affiliation strings to
organization records. Calls return typed Pydantic models through an async
client and a generated sync twin.

## Credentials

The API needs no credentials. Without a `Client-Id`, the client defaults to
0.15 requests per second (concurrency 1) to stay under ROR's documented 50
requests per 5 minutes anonymous cap. When `ROR_CLIENT_ID` (or `client_id=`
on `RorClient`) is set, the client sends `Client-Id` to the ROR API host only
and raises its default pace to 6 requests per second with 5 concurrent requests
(under the 2,000 requests per 5 minutes tier). Zenodo requests always run at
one every 2 seconds because the anonymous Zenodo search accepts 30 per minute.
Tune both with `ROR_MAX_REQUESTS_PER_SECOND`, `ROR_MAX_CONCURRENCY`, and
`ROR_RATE_LIMITS`; see the [settings guide](../guide/settings.md). The
constructor also takes a keyword-only `mailto=` contact address; it
overrides `ROR_MAILTO` and appears in the `User-Agent` the client sends.

## Quick start

```python
import asyncio

from bibliofabric.ror import RorClient


async def main() -> None:
    async with RorClient() as client:
        org = await client.organizations.get("006hf6230")
        print(org.id, org.display_name, org.types)

        page = await client.organizations.search(query="university of twente")
        print(page.total, "matches")
        for org in page.results[:3]:
            print(" ", org.id, org.display_name)

        matches = await client.organizations.match_affiliation(
            "Univ. of Twente, Enschede, Netherlands"
        )
        chosen = next(m for m in matches if m.chosen)
        print("chosen:", chosen.organization.display_name, chosen.score)


asyncio.run(main())
```

```text
https://ror.org/006hf6230 University of Twente ['education', 'funder']
37727 matches
  https://ror.org/006hf6230 University of Twente
  https://ror.org/03aw6s792 GGD Twente
  https://ror.org/04gpf9b23 Kennispunt Twente
```

## Sync quick start

```python
from bibliofabric.ror import RorSyncClient

with RorSyncClient() as client:
    org = client.organizations.get("https://ror.org/006hf6230")
    print(org.display_name, org.established)

    for org in client.organizations.iterate(
        {"types": ["education", "nonprofit"], "country.country_code": "NL"}, limit=3
    ):
        print(org.id, org.display_name)
```

```text
University of Twente 1961
https://ror.org/02ahxbh87 Biomedical Primate Research Centre
https://ror.org/05dyc0249 Papageno Foundation
https://ror.org/00m3dfd98 VitaValley Foundation
```

Use the sync client in scripts, notebooks, or threads; it never starts or
touches an event loop. See
[async and sync clients](../guide/async-sync.md) for when each fits.
Both variants take the same parameters and raise the same errors.

## What the client offers

| Attribute | Returns | Methods | `get()` accepts |
|---|---|---|---|
| `client.organizations` | `Organization` records | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`, plus `match_affiliation`, `by_external_id`, `by_funder_doi` | bare id, `https://ror.org/<id>`, or `ror.org/<id>` |
| `client.dumps` | `RorDump` release records | `releases`, `latest`, `download` | none (no id lookup) |

Pages hold 20 records and the API serves pages 1 to 500, so one query
reaches at most 10,000 records; a query that needs page 501 raises
`ConfigurationError`. ROR has no sort, field selection, cursor, or page-size
parameter, and passing any of them raises `ConfigurationError` without a
request. `batch_get` is disabled because the API has no multi-id route.
`search()` gains `advanced=` (an Elasticsearch query string) and
`all_status=` (include inactive and withdrawn records); ROR rejects a
request that carries `query` and `advanced` together, so the client raises
`ConfigurationError` for that pair before sending. `heartbeat()` on the
client calls the health check.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/ror](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/ror):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/ror/quickstart.py): fetch, filtered search, and bounded iteration.
- [`affiliation_matching.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/ror/affiliation_matching.py): the affiliation matcher and the FundRef lookup.
- [`dumps.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/ror/dumps.py): list dump releases with the sync client.

## Next

- [Organizations](organizations.md): records, search, filters, affiliation matching, and identifier lookups.
- [Data dumps](dumps.md): the Zenodo releases and how to read all records.
- [Upstream quirks](upstream-quirks.md): rejected requests that answer HTTP 200 and other live behavior.
- [API reference](reference.md): every public class generated from the source.
