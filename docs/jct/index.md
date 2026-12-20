---
title: "JCT"
---

# JCT

`bibliofabric.jct` is a Python client for the published transformative-agreement data of the cOAlition S [Journal Checker Tool](https://journalcheckertool.org/transformative-agreements/): the agreement index and one journal-and-institution sheet per agreement, both CC0 CSV exports of published Google Sheets, plus the live `/calculate` query on the tool's API, which evaluates one journal and funder against every JCT route. Every call returns typed Pydantic models with the verbatim cell values, and the raw bytes of every file stay available for landing. The client ships as an async class plus a generated sync twin.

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

## The calculate route

`calculate()` asks the Journal Checker Tool API at `api.journalcheckertool.org` how one journal and one funder or institution comply. It sends `GET /calculate` with an `issn`, a `funder` id or an `ror` id, and returns a `JctCalculation`:

```python
import asyncio

from bibliofabric.jct import JctClient


async def main():
    async with JctClient() as client:
        calc = await client.calculate(
            issn="0028-0836",
            funder="netherlandsorganisationforscientificresearchnwo",
        )
        print(calc.compliant, [(r.route, r.compliant) for r in calc.results])


asyncio.run(main())
```

```text
True [('tj', 'no'), ('ta', 'no'), ('self_archiving', 'yes'), ('fully_oa', 'no')]
```

`compliant` is the overall answer; `results` carries one `JctRouteResult` per route, each with its `route` name (`fully_oa`, `ta`, `self_archiving`, `tj`), the per-route `compliant` verdict, and a structured `log` of the rules the engine evaluated. `calc.request` echoes the query: `journal`, `funder`, and `institution` as the API resolved them, `checks` with the routes it ran, and `took` with the server time in milliseconds.

The `funder` value must be a funder id from [journalcheckertool.org/funder-ids/](https://journalcheckertool.org/funder-ids/), not a name or a Crossref id. Anything else fails with `APIError`:

```text
API request failed with status 400 (status: 400, URL: https://api.journalcheckertool.org/calculate): Supplied funder id is not valid. Please use a funder ID from https://journalcheckertool.org/funder-ids/
```

The same API documents `ta`, `tj/{issn}`, and `funder_language` routes, which this client does not call. The agreement index and sheets come from the published CSV exports; see [upstream quirks](upstream-quirks.md) for how the exports and the API differ.

## Examples

Runnable scripts live in [`packages/bibliofabric/examples/jct/`](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/jct):

- [`agreements.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/jct/agreements.py) lists the index and reads one agreement sheet; `--sheet ESAC_ID` pins the agreement and `--land DIR` lands the files before parsing.

## Next

- [Upstream quirks](upstream-quirks.md) lists where the live exports differ from their documentation.
- The [API reference](reference.md) is generated from the source.
