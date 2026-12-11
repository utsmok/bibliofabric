---
title: "OpenAPC"
---

# OpenAPC

The OpenAPC client (`bibliofabric.openapc`) reads the versioned release
archive that [OpenAPC](https://github.com/OpenAPC/openapc-de) publishes on
Zenodo: the release list, the newest or a pinned release, the release zip,
and the rows of the five harvest CSVs inside it. The files are the national
APC data (`apc_de.csv`), the transformative agreements and their contracts,
the additional costs, and the book processing charges. The release family is
served by Zenodo, so the client owns a
[Zenodo client](../zenodo/index.md) and rides its pacing, retries, and
error mapping. An async client and a generated sync twin expose the same
calls.

## Credentials

The releases are open access, so no credentials are needed. The client
keeps the Zenodo transport defaults (2 requests per second; the search
routes in their own slower class) and reads `OPENAPC_`-prefixed
environment variables, as the [settings guide](../guide/settings.md)
describes. The concept record of the release family is a setting too
(`OPENAPC_CONCEPT_ID`, default `6883472`).

## Quick start

```python
import asyncio

from bibliofabric.openapc import OpenapcClient


async def main():
    async with OpenapcClient() as client:
        latest = await client.releases.latest()
        print(latest.version, latest.date, latest.record_id)

        page = await client.releases.list()
        for release in page.results[:5]:
            print(release.version, release.date, release.record_id)

        pinned = await client.releases.resolve(version="v5.17.1")
        archive_path = await client.files.download_archive(
            pinned, "landing/openapc.zip"
        )
        with client.files.open_archive(archive_path, pinned) as archive:
            for row in archive.iter_rows("bpc"):
                print(row["institution"], row["euro"])
                break


asyncio.run(main())
```

```text
v5.17.2-1-0 2026-12-09 25017716
v5.17.2-1-0 2026-12-09 25017716
v5.17.1-0-0 2026-12-08 24979400
v5.16.1-0-0-fixed 2026-12-04 24831291
v5.16.1-0-0 2026-12-02 24754953
v5.15.4-4-2 2026-12-01 24716346
Knowledge Unlatched 1875
```

## Sync quick start

```python
from bibliofabric.openapc import OpenapcSyncClient

with OpenapcSyncClient() as client:
    release = client.releases.latest()
    print(release.version, release.date)
```

```text
v5.17.2-1-0 2026-12-09
```

The first output line matches the async script above. The sync client uses
plain `httpx.Client` and never starts or touches an event loop, so it fits
scripts, notebooks, and threads; see
[async and sync clients](../guide/async-sync.md).

## What the client offers

| Attribute | Returns | Methods |
|---|---|---|
| `client.releases` | The release list of the family | `latest()`, `list(page=, page_size=)`, `resolve(version=, record_id=)` |
| `client.files` | The files of one release | `download_archive(release, dest)`, `download_file(release, key, dest)`, `open_archive(archive, release=)` |

Every release is an `OpenapcRelease` with `record_id`, `version`, `date`,
`doi`, `title`, and the file list. A release resolves by exact version tag,
by unique version prefix (`v5.17.1` pins `v5.17.1-0-0`), by record id, or
latest. The five CSVs are named by their files: `apc_de`,
`transformative_agreements`, `contracts`, `additional_costs`, and `bpc`
(see `RELEASE_FILES`). `download_archive` streams the release zip to disk
the way the Zenodo client downloads files (atomic write, retries), and
`open_archive` checks the CSV layout at open time. `iter_rows` reads one
CSV at a time with flat memory use and leaves every cell as OpenAPC wrote
it: `NA` for missing values, `TRUE`/`FALSE` for booleans.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/openapc](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/openapc):

- [`releases.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openapc/releases.py): the newest releases, a pinned release, and the downloaded archive with one row per CSV entity when you pass `--zip PATH`.

## Next

- [Upstream quirks](upstream-quirks.md): release cadence, version tags, and the archive layout.
- [API reference](reference.md): the client, the resources, and the models.
