---
title: "Science Data Bank"
---

# Science Data Bank

The ScienceDataBank client (`bibliofabric.sciencedatabank`) reads
[Science Data Bank](https://www.scidb.cn), a data repository run by the
Computer Network Information Center of the Chinese Academy of Sciences. A
dataset there has a `10.57760/sciencedb.<id>` DOI, a version, and a tree of
folders and files that each declare a size and an md5. The client resolves a
DOI to the dataSetId and version behind it, lists the tree, and downloads a
file with its md5 checked. Calls return typed Pydantic models through an
async client and a generated sync twin.

The repository publishes no API document. Every route in this client was
read from the network calls its own website makes and measured on
2026-12-29; the [upstream quirks](upstream-quirks.md) page records what was
measured.

## Credentials

Neither `www.scidb.cn`, `download.scidb.cn`, nor `api.datacite.org` needs a
credential. The client paces itself to 5 requests per second with 4
concurrent requests; tune both with `SCIENCEDATABANK_MAX_REQUESTS_PER_SECOND`
and `SCIENCEDATABANK_MAX_CONCURRENCY` (see the
[settings guide](../guide/settings.md)). `SCIENCEDATABANK_MAILTO` adds a
contact address to the `User-Agent`.

## Quick start

```python
import asyncio
from pathlib import Path

from bibliofabric.sciencedatabank import ScienceDataBankClient


async def main() -> None:
    async with ScienceDataBankClient() as client:
        # The DOI record at DataCite names the dataSetId and the version.
        header = await client.datasets.resolve("10.57760/sciencedb.018bv")
        print(header.dataset_id, header.listing_version)

        # Every folder and file of one version, with size and md5.
        entries = await client.datasets.files(header.dataset_id, version=header.version)
        files = [entry for entry in entries if entry.is_file]
        print(len(files), "files")

        # A download checks the md5 the listing declares.
        small = next(entry for entry in files if entry.size < 10_000_000)
        path = await client.datasets.download(small, Path("out") / small.name)
        print(path)


asyncio.run(main())
```

The sync twin mirrors the resource method for method:

```python
from bibliofabric.sciencedatabank import ScienceDataBankSyncClient

with ScienceDataBankSyncClient() as client:
    header = client.datasets.resolve("10.57760/sciencedb.018bv")
    entries = client.datasets.files(header.dataset_id)
    for entry in entries[:5]:
        print(entry.path, entry.size, entry.checksum)
```

## How the three methods fit together

A Science Data Bank DOI carries no dataSetId. `resolve(doi)` reads the DOI
record from DataCite, whose landing URL carries the dataSetId and whose
`version` is the current version. It returns a `DatasetHeader`; `dataset_id`
and `listing_version` are what `files` takes. The `10.11922/sciencedb.`
DOIs are registered as Handles outside DataCite, so they answer
`NotFoundError`.

`files(dataset_id, version=...)` lists the tree of one version. Without a
version it lists `V1`, `V2`, and so on and keeps the last version that has
entries, which costs one request per version. A missing dataset or a wrong
version answers an empty list, because the listing answers an empty page for
both. The walk goes breadth-first from the version root, one folder per
request, and follows the listing's own pages.

`download(file_or_path, dest)` streams one file to `dest` through the core
`download()`. Pass a `FileEntry` from `files`, or a path together with
`dataset_id=` (and `version=` when the latest is not meant); a path costs a
walk of the tree to find its entry. When the entry declares an md5, the file
is checked after the download; a file that does not match is removed and
raises `APIError`.

`parse_dataset_reference` reads the dataSetId and version out of a landing
URL such as `https://www.scidb.cn/detail?dataSetId=<id>&version=V2`, so a
URL you already have needs no DOI resolution.

## Errors

Errors raise. A listing envelope with a `code` other than 20000 is an
`APIError` that carries the code and the body, also when the HTTP status is
200. A payload that fails validation raises `bibliofabric.ValidationError`
with the payload attached. DataCite answering 404 raises `NotFoundError`.

## Examples

The scripts under `packages/bibliofabric/examples/sciencedatabank/` run
against the live hosts and need no credentials:

```bash
uv run python packages/bibliofabric/examples/sciencedatabank/quickstart.py
uv run python packages/bibliofabric/examples/sciencedatabank/sync_quickstart.py
```

- `quickstart.py` resolves `10.57760/sciencedb.018bv` and prints the
  folders and files of its current version.
- `sync_quickstart.py` lists the files of `10.57760/sciencedb.01gqh` with the
  sync client and downloads its one spreadsheet, checking the md5.

## What the client leaves out

The client covers DOI resolution, the file tree, and verified single-file
downloads. It has no search, because the repository's public search route
takes a request body whose query key was not found; no dataset metadata
route, because the repository's own dataset routes answer `PERMISSION NO
ACCESS` without a login; and no ZIP download of a whole dataset. The
[upstream quirks](upstream-quirks.md) page lists each route and what it
answered. See the [API reference](reference.md) for every class and method.
