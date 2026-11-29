---
title: "Zenodo: Records"
---

# Records

`client.records` talks to Zenodo's record routes and returns `ZenodoRecord` models. Later blocks on this page reuse the `client` created here.

```python
import asyncio

from bibliofabric.zenodo import ZenodoClient

client = ZenodoClient()

record = await client.records.get("10.5281/zenodo.24378467")
print(record.title, record.metadata.publication_date)
```

```text
ROR Data 2026-11-19
```

## Get a record by id, DOI, or URL

`get()` accepts a bare version id (`24378467`), a concept id (`6347574`, which Zenodo answers with a redirect to the newest version), a `10.5281/zenodo.<id>` DOI, a `doi.org` URL of one, and `zenodo.org/records/` or `zenodo.org/doi/` URLs:

```python
record = await client.records.get("https://zenodo.org/records/24378467")
print(record.id, record.conceptrecid)
```

```text
24378467 6347574
```

A missing record raises `NotFoundError`; `exists()` returns `False` for one instead. The normalizers behind this live in `bibliofabric.zenodo.ids`, and [identifiers](../../guide/identifiers.md) covers them.

## Search with filters

`search()` returns one `Page`. `query` is an Elasticsearch query string; build the clauses with the helpers from `bibliofabric.zenodo` so that the
values are quoted correctly. `filters` take a plain mapping such as `{"type": "dataset"}`.

```python
from bibliofabric.zenodo import all_of, community, phrase

page = await client.records.search(
    {"type": "dataset"},
    query=all_of(community("ror-data"), phrase("title", "ROR Data")),
    sort="mostrecent",
)
print(page.total, page.results[0].title)
```

```text
4 ROR Data
```

Verified sorts are `bestmatch` (the default), `mostrecent` (newest update first), and `-mostrecent` (oldest first). Both order by last update, not by publication date. Page sizes above 25 are clamped, because Zenodo rejects larger unauthenticated requests with HTTP 400.

By default a search answers only the newest version of each concept. Pass `all_versions=True` to count and return every version:

```python
page = await client.records.search(
    query=community("ror-data"), page_size=1, all_versions=True
)
print(page.total)
```

```text
99
```

`search()`, `iterate()`, `collect()`, `first()`, and `count()` accept `all_versions` alike. Facet counts travel in `page.meta`.

## Page through results

The resource base adds `iterate()`, `collect()`, `first()`, and `count()`, which take the same arguments as `search()`:

```python
total = await client.records.count(query="access_right:open")
first = await client.records.first(query=phrase("title", "ROR Data"))
print(total, first.id)

async for record in client.records.iterate(query="galaxy", page_size=25, limit=3):
    print(record.id, record.title)
```

```text
7590486 24378467
10399485 Evaluating the efficacy of different agro-chemicals for management of bacterial leaf blight in Basmati rice in Pakistan
13948826 WORKSHOP: Online data analysis for biologists
7850935 Protein Structure Files and Galaxy Workflows for Conducting Molecular Dynamics Simulations of Flavivirus Helicases -- Output Files
```

Deep paging stops at the Elasticsearch window of 10,000 results. The client
rejects a page whose `page * page_size` crosses the window with
`ConfigurationError` before sending. Paging mechanics are in
[paging](../../guide/paging.md).

## Versions and the latest version

`versions()` lists every published version of one concept, newest first. The id must be a version id; a concept id answers 404. `latest()` resolves the newest version through Zenodo's `versions/latest` redirect.

```python
versions = await client.records.versions(24378467, page_size=5)
print(versions.total)
for record in versions.results:
    print(record.id, record.metadata.version)

newest = await client.records.latest(24378467)
print(newest.id)
```

```text
97
24378467 v2.16
23500708 v2.15
23187250 v2.14
22902037 v2.13
22099990 v2.12
24378467
```

## List files and download one

The file list embedded in a record carries `key`, `size`, and `checksum`. The full listing from `files()` adds `mimetype` and the download links:

```python
files = await client.records.files(24650262)
print(files.filenames)
print(files.entries[0].mimetype)
```

```text
['EmadYaY/dlst-mqtt-adaptation-analysis-v1.0.2.zip']
application/zip
```

`download_file()` streams one file to a path without loading it into memory. It creates parent directories, quotes the key so file names with slashes and punctuation work, and replaces the target only when the download is complete:

```python
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    target = await client.records.download_file(
        24650262,
        "EmadYaY/dlst-mqtt-adaptation-analysis-v1.0.2.zip",
        Path(tmp) / "dlst.zip",
    )
    print(target.stat().st_size)
```

```text
182072
```

## Export a citation

`export()` takes the format as `output_format`. `RECORD_EXPORT_FORMATS` lists the twelve formats that answered on 2026-11-28 (`bibtex`, `csl`, `datacite-json`, `dcat-ap`, and others), and a name outside the list raises `ConfigurationError` before the request:

```python
bibtex = await client.records.export(24650262, output_format="bibtex")
print(bibtex.splitlines()[0])
print(len(bibtex), "characters")
```

```text
@software{mohammad_ali_pour_2026_24650262,
513 characters
```

## Communities of a record

`communities()` lists the communities that include one record version:

```python
page = await client.records.communities(24378467)
print([entry.slug for entry in page.results])
```

```text
['ror-data']
```

## The access token

Without a token the client sends no `Authorization` header and clamps `page_size` to 25. Set `ZENODO_API_TOKEN` (or pass `api_token=` to the constructor; the explicit argument wins) and every request carries `Authorization: Bearer`; the page size cap rises to the documented 100 and private record reads become available. See [settings](../../guide/settings.md).

## Where to go next

- [Communities](communities.md) for the community catalog and its records.
- [Errors and retries](../../guide/errors.md) for the search rate class and 429 handling.
- [Upstream quirks](../upstream-quirks.md) for paging limits, redirects, and sort behavior.
