---
title: "JCT"
---

# JCT

`bibliofabric.jct` is a Python client for the published transformative-agreement data of the cOAlition S [Journal Checker Tool](https://journalcheckertool.org/transformative-agreements/): the agreement index and one journal-and-institution sheet per agreement. Both are CC0 CSV exports of published Google Sheets. Every call returns typed Pydantic models with the verbatim cell values, and the raw bytes of every file stay available for landing. The client ships as an async class plus a generated sync twin.

The data needs no credentials, and the client paces itself at one request per second because a full harvest reads about 547 sheet URLs.

## Quick start

```python
import asyncio

from bibliofabric.jct import JctClient


async def main() -> None:
    async with JctClient(mailto="you@example.org") as client:
        index = await client.agreements.list()
        print("index rows:", len(index))
        fetchable = [entry for entry in index if entry.data_url]
        first = fetchable[0]
        print(first.esac_id, first.relationship or "-", first.end_date)

        sheet = await client.sheets.fetch(first.data_url)
        print(len(sheet.rows), "rows,", len(sheet.content), "bytes")
        journals = {row.journal_name for row in sheet.rows if row.journal_name}
        print(len(journals), "journals")


asyncio.run(main())
```

## Sync quick start

`JctSyncClient` is generated from the async source and offers the same methods without `async` and `await`. The page [Async and sync clients](../guide/async-sync.md) explains when to use which.

```python
from bibliofabric.jct import AgreementSheetRow, JctSyncClient, iter_sheet_rows

with JctSyncClient() as client:
    path = client.sheets.download(
        "https://docs.google.com/spreadsheets/d/e/2PACX-sheet/pub"
        "?gid=684626521&single=true&output=csv",
        "agreement.csv",
    )
    rows = list(iter_sheet_rows(path.read_bytes(), AgreementSheetRow))
    print(rows[0].journal_name, rows[0].ror_id)
```

## What the client offers

| Attribute | Reads | Methods | Client-specific methods |
|---|---|---|---|
| `client.agreements` | the Transformative Agreement Index (one published-CSV file) | `list`, `download` | none |
| `client.sheets` | one agreement sheet per `Data URL` (about 547 files per harvest) | `fetch`, `download` | none |

The index has one row per agreement and relationship group: an agreement that separates a hybrid list from a gold list lists twice, once per group, with a different sheet URL. Rows without a `Data URL` still list (the live index carries one); skip them before fetching. `agreements.download()` and `sheets.download()` stream to disk with the atomic-write guarantee of every client download, and `sheets.fetch()` serves both halves of a sheet in one request: `content` is the exact response body for landing, `rows` the validated cross-product records.

## The JSON routes

The Journal Checker Tool API at `api.journalcheckertool.org` documents per-query compliance routes (`/calculate`, `/ta`, `/tj/{issn}`, `/funder_language/{funder}`). None of them serves the index or the agreement sheets, so this client sends nothing to that host; the agreement data stays on the published CSV exports. The site's own search page answers a `ta_search` route with agreement stubs (`esac_id`, `end_date`, `data_url`) for a given ISSN or ROR, but it cannot enumerate the index and omits the `Relationship`, `C/A Only` and `Last Reviewed` fields.

## Examples

Runnable scripts live in [`packages/bibliofabric/examples/jct/`](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/jct):

- [`agreements.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/jct/agreements.py) lists the index and reads one agreement sheet; `--sheet ESAC_ID` pins the agreement and `--land DIR` lands the files before parsing.

## Next

- [Upstream quirks](upstream-quirks.md) lists where the live exports differ from their documentation.
- The [API reference](reference.md) is generated from the source.
