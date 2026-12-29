---
title: "PANGAEA"
---

# PANGAEA

The Pangaea client (`bibliofabric.pangaea`) reads
[PANGAEA](https://www.pangaea.de/), the Data Publisher for Earth and
Environmental Science. Every dataset has a DOI of the form
`10.1594/PANGAEA.<number>`, and the DOI landing at `doi.pangaea.de` is the
entry point for everything: a schema.org `Dataset` as JSON-LD, citations in
three styles, the data files, and the OAI-PMH provider next door. Calls
return typed Pydantic models through an async client and a generated sync
twin. No route needs a credential.

## Credentials

The client sends no credential. The only protected route is the download of
a dataset under moratorium or behind a signup; it answers 401 without a
token. PANGAEA's wiki documents a session token for such datasets of your
own account: set `PANGAEA_TOKEN` (or pass `token=`) and the client sends it
as a bearer token. The client paces itself to 2 requests per second with 5
concurrent requests; tune both with `PANGAEA_MAX_REQUESTS_PER_SECOND` and
`PANGAEA_MAX_CONCURRENCY` (see the [settings guide](../guide/settings.md)).
PANGAEA publishes no rate limit.

## Quick start

```python
import asyncio

from bibliofabric.pangaea import PangaeaClient, downloadable_renditions


async def main() -> None:
    async with PangaeaClient() as client:
        ds = await client.datasets.get("10.1594/PANGAEA.962980")
        print(ds.doi, ds.name, ds.date_published)
        for rendition in downloadable_renditions(ds):
            print(rendition.encoding_format, rendition.content_url)

        # The search index takes a Lucene query; quote a slash.
        page = await client.metadata.search(
            query='foraminifera AND "Mg/Ca"', page_size=10
        )
        for hit in page:
            print(hit.id, hit.status, hit.title)


asyncio.run(main())
```

## Sync quick start

```python
from pathlib import Path

from bibliofabric.pangaea import PangaeaSyncClient

with PangaeaSyncClient() as client:
    print(client.datasets.citation("962980"))  # one text line
    client.datasets.download("962980", "text/tab-separated-values", Path("data.tab"))

    series = client.datasets.get("10.1594/PANGAEA.910198")
    client.datasets.download(series, "application/zip", Path("series.zip"))
```

Use the sync client in scripts, notebooks, or threads; it never starts or
touches an event loop. See
[async and sync clients](../guide/async-sync.md) for when each fits.
Both variants take the same parameters and raise the same errors.

## What the client offers

| Attribute | Returns | Methods |
|---|---|---|
| `client.datasets` | `PangaeaDataset` records, citations, files | `get`, `exists`, `citation`, `download` |
| `client.metadata` | `Page[PangaeaSearchHit]` | `search`, `iterate`, `collect`, `first`, `count` |
| `client.oai` | the shared OAI-PMH harvester | `identify`, `list_metadata_formats`, `list_sets`, `list_identifiers`, `list_records`, `get_record`, `iterate_records`, `iterate_identifiers` |

`client.datasets.get(id)` takes a PANGAEA number, the DOI in any case, or a
DOI URL, and asks the landing for its JSON-LD record: creators with ORCID
iDs, the article it supplements, the parent series, geographic and temporal
coverage, the measured variables with their ontology terms, the licence, the
access conditions, and `distribution`. A number that names no dataset raises
`NotFoundError`. Records that are not yet published also answer; they carry
no DOI and `creative_work_status` names the editorial state.

`downloadable_renditions(dataset)` is a pure helper that returns the
`distribution` entries holding data and drops the HTML view.
`client.datasets.download(dataset, rendition, dest)` streams one rendition
to a file. Pass the record you already have, or an id to fetch first, and
either a `PangaeaDistribution` or a media type: `text/tab-separated-values`
for a table, `application/zip` for a publication series (a zip of its
members) or an uploaded file. The record declares no checksum, so nothing is
checked afterwards.

`client.metadata.search(query=...)` posts a Lucene query to the search
index behind the PANGAEA search engine and returns hits with the citation,
the editorial status, the access option, the moratorium end date, and the
extent. The index serves a window of 10,000 hits per query; `iterate()` walks
it and stops at the edge. The index also holds unpublished records, so add
`AND sp-dataStatus:4` to a query to keep the published ones.

`client.oai` is the shared harvester on
`https://ws.pangaea.de/oai/provider`; it offers eight metadata prefixes,
among them `oai_dc`, `datacite4`, and `pan_md`, the PANGAEA XML that carries
the moratorium end date. `oai_identifier(id)` builds the identifier of a
dataset for `get_record`.

## Downloads and restrictions

| Record | `conditions_of_access` | `is_accessible_for_free` | Download |
|---|---|---|---|
| `dataset` with a table | `unrestricted` | `true` | `?format=textfile`, one tab-separated file with a metadata header |
| `dataset publication series` | `unrestricted` | `true` | `?format=zip`, holding a `.tab` per member and a `summary.txt` |
| an uploaded file | `unrestricted` | `true` | an absolute `download.pangaea.de` URL |
| under moratorium | `access rights needed` | `false` | 401 without a token; `moratoriumUntil` in the `pan_md` metadata |
| signup required | `signup required` | `false` | 401 without a token |
| not yet published | `access rights needed` | `false` | 401 without a token; no DOI |

Of the 40 records read on 2026-12-29, 24 were tables (one an uploaded zip),
16 were publication series, 8 carried a single creator, 1 was under
moratorium, 2 needed a signup, and 3 were unpublished. See
[Upstream quirks](upstream-quirks.md) for the dated measurements behind this
table.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/pangaea](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/pangaea):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/pangaea/quickstart.py): read a dataset, list its renditions, search, and read a moratorium date through OAI-PMH.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/pangaea/sync_quickstart.py): citations and two downloads with the sync client.

## Next

- [Upstream quirks](upstream-quirks.md): the 404 page, the 301 for lower case, the 400 for a wrong format, the window, and the DataCite JSON-LD.
- [API reference](reference.md): every public class generated from the source.
