# bibliofabric.ror

The Ror client (`bibliofabric.ror`) is a Python client for the [ROR API v2](https://ror.readme.io/docs/rest-api). It types the organizations endpoint with Pydantic models, serializes the ROR filter syntax for you, and reads the registry dumps that ROR publishes on Zenodo. It ships an async client and a generated sync twin with the same API. The API needs no credentials.

## Install

```bash
uv add bibliofabric
```

The Ror client ships in bibliofabric 0.9.0 and newer. Requires Python 3.12 or newer.

## Quick start

```python
import asyncio
from bibliofabric.ror import RorClient


async def main():
    async with RorClient() as client:
        org = await client.organizations.get("006hf6230")
        print(org.display_name, org.status)

        page = await client.organizations.search(query="university of twente")
        print(page.total, [org.display_name for org in page.results])

        chosen = [
            match.organization
            for match in await client.organizations.match_affiliation(
                "University of Twente, Enschede, Netherlands"
            )
            if match.chosen
        ]
        print(chosen[0].id)


asyncio.run(main())
```

`client.organizations` exposes `get()`, `exists()`, `search()`, `iterate()`, `collect()`, `first()`, and `count()`, plus `match_affiliation()`, `find_by_external_id()`, and `find_by_funder_doi()`. `client.dumps` lists the registry dumps on Zenodo and downloads one.

## Sync usage

`RorSyncClient` is generated from the async source and behaves the same. The sync client uses plain `httpx.Client` and never starts or touches an event loop, so it works in scripts, in Jupyter, in threads, and when called from inside a running event loop.

```python
from bibliofabric.ror import RorSyncClient

with RorSyncClient() as client:
    org = client.organizations.get("https://ror.org/006hf6230")
    print(org.display_name)

    for org in client.organizations.iterate(
        {"types": ["education", "nonprofit"], "country.country_code": "NL"}, limit=200
    ):
        print(org.id, org.established)
```

## Settings

`RorSettings` loads from environment variables prefixed with `ROR_` and from a `.env` file in the working directory. `ROR_MAX_REQUESTS_PER_SECOND` (default 6) and `ROR_MAX_CONCURRENCY` (default 5) set the request pace. Requests to Zenodo, which lists the data dumps, run in their own rate class: `ROR_RATE_LIMITS` is a JSON object of requests per second per class and defaults to `{"zenodo": 0.5}`, because the anonymous Zenodo search accepts 30 requests per minute. A `ROR_MAX_REQUESTS_PER_SECOND` that you set applies to every class, unless you also set `ROR_RATE_LIMITS`. The shared fields of `bibliofabric.config.BaseApiSettings` also apply, such as `ROR_TIMEOUT`, `ROR_MAX_RETRIES`, `ROR_MAX_RETRY_WAIT`, and `ROR_USER_AGENT`.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/ror](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/ror):
`quickstart.py` for fetch, search, and iteration, `affiliation_matching.py`
for the affiliation matcher and the FundRef lookup, and `dumps.py` for
listing dump releases with `RorSyncClient`.

## Where to go next

- [Organizations](organizations.md) covers records, search, filters, affiliation matching, and the identifier lookup.
- [Data dumps](dumps.md) covers the Zenodo dumps and how to read all 150,000 records.
- [Upstream quirks](upstream-quirks.md) lists what the live API does differently from its documentation.
- The [API reference](reference.md) is generated from the source.
