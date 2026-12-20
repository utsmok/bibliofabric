---
title: "OA Forward"
---

# OA Forward

`bibliofabric.oaforward` is a Python client for the [OA Forward Registry of Open Publishing Agreements](https://oaforward.org/portfolio/registry-of-open-publishing-agreements/), the public list of publisher open-access agreements published as one Google Sheets CSV export. It fetches the registry, parses the rows into typed Pydantic models, and streams the raw CSV to disk. The client ships as an async class plus a generated sync twin. It reads the OA Forward registry only; the OA Switchboard runs a separate agreement registry that this client does not cover.

The registry needs no credentials, and the client paces itself at one request per second.

## Quick start

```python
import asyncio

from bibliofabric.oaforward import OaForwardClient


async def main() -> None:
    async with OaForwardClient() as client:
        rows = await client.agreements.list()
        print("agreements:", len(rows))

        open_rows = [r for r in rows if r.publicly_available.lower() == "yes"]
        print("with public terms:", len(open_rows))

        row = open_rows[0]
        print(row.publisher, "|", row.consortium_institution)
        print(row.start_date, "to", row.end_date)
        print(row.link)


asyncio.run(main())
```

```text
agreements: 1751
with public terms: 654
European Respiratory Society | EIFL
1/1/2021 to 12/31/2023
https://oaforward.org/community-resources/agreement-registry/ers2021eifl/
```

The counts above come from the live registry on 2026-12-20 and grow as OA Forward adds agreements.

## Sync quick start

`OaForwardSyncClient` is generated from the async source and offers the same methods without `async` and `await`. The page [Async and sync clients](../guide/async-sync.md) explains when to use which.

```python
from bibliofabric.oaforward import OaForwardSyncClient

with OaForwardSyncClient() as client:
    rows = client.agreements.list()
    saved = client.agreements.download("oaforward-registry.csv")
    print(len(rows), saved)
```

## What the client offers

| Attribute | Reads | Methods |
|---|---|---|
| `client.agreements` | the registry CSV (one file) | `fetch`, `list`, `download` |

`fetch()` returns an `OaForwardRegistry` that carries the request URL, the exact raw CSV bytes, and the validated rows, so a harvest can land the source file and the parsed rows from one request. `list()` returns only the rows. `download()` streams the CSV to a path with the atomic-write guarantee of every client download.

The rows are `OaForwardAgreement` models with one field per registry column:

| Field | Column header | Example |
|---|---|---|
| `publisher` | `Publisher` | `European Respiratory Society` |
| `country_territory` | `Country / Territory` | `Albania, Georgia` |
| `consortium_institution` | `Consortium / Institution` | `EIFL` |
| `start_date` | `Start date` | `1/1/2024` |
| `end_date` | `End date` | `12/31/2026` |
| `labeling` | `Labeling` | `ERS Journals Agreement` |
| `publicly_available` | `Publicly available?` | `Yes` |
| `agreement_id` | `Agreement ID` | `ers2024eifl` |
| `link` | `Link to agreement page` | `https://oaforward.org/community-resources/agreement-registry/ers2024eifl/` |

Every field is a string, verbatim from the sheet; empty cells are `""`. Columns the registry adds later stay reachable through `model_extra`, because the model allows extra fields.

## Parse a landed copy

`iter_registry_rows()` parses raw CSV bytes without the client, so a downloaded copy parses offline:

```python
from bibliofabric.oaforward import iter_registry_rows

rows = list(iter_registry_rows(path.read_bytes()))
```

## Next

- [Upstream quirks](upstream-quirks.md) lists where the live export differs from a tidy CSV.
- The [API reference](reference.md) is generated from the source.
