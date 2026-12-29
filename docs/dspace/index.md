---
title: "DSpace"
---

# DSpace

The Dspace client (`bibliofabric.dspace`) reads the REST API of a DSpace 7
installation: the item behind a handle or DOI, the bundles of an item, the
files of a bundle, and the bytes of one file. Hundreds of repositories run
DSpace 7, among them [DSpace at MIT](https://dspace.mit.edu) and
[Harvard DASH](https://dash.harvard.edu), and every one serves the same API
under `/server/api`. The client takes one installation at a time. Calls
return typed Pydantic models through an async client and a generated sync
twin.

The package also holds `bibliofabric.dspace.parsing`, the parsing of the
`xoai` OAI-PMH format and of the legacy REST search that the
[DOAB](../doab/index.md) and [OAPEN](../oapen/index.md) clients share. Those
names are unchanged; the client was added around them.

## Credentials and the installation

Public reads need no credential. There is no default installation: set
`DSPACE_BASE_URL` to the root of yours, for example `https://dspace.mit.edu`,
or pass `DspaceSettings(base_url=...)`. Without one the client raises
`ConfigurationError`. The client
paces itself to one request per second with 5 concurrent requests; tune both
with `DSPACE_MAX_REQUESTS_PER_SECOND` and `DSPACE_MAX_CONCURRENCY` (see the
[settings guide](../guide/settings.md)). `DSPACE_MAILTO` adds a contact
address to the `User-Agent`.

## Quick start

```python
import asyncio

from bibliofabric.dspace import DspaceClient


async def main() -> None:
    async with DspaceClient() as client:  # reads DSPACE_BASE_URL
        # A handle in any spelling: bare, hdl:, hdl.handle.net, a /handle/
        # URL, or a Harvard DASH purl (nrs.harvard.edu/urn-3:HUL.InstRepos:...).
        item = await client.items.find("hdl:1721.1/179826")
        print(item.uuid, item.name)
        print(item.values("dc.date.issued"))

        # ORIGINAL holds the deposited files; the listing follows every page.
        for file in await client.items.files(item):
            print(file.name, file.size_bytes, file.checksum.value)
            print(" ", file.content_url)

        # Stream one file; the content route redirects to the file store.
        path = await client.bitstreams.download(file.uuid, "out.pdf")


asyncio.run(main())
```

## Sync quick start

```python
from pathlib import Path

from bibliofabric.dspace import DspaceSyncClient

with DspaceSyncClient() as client:
    item = client.items.find("https://dspace.mit.edu/handle/1721.1/179826")
    for file in client.items.files(item):
        print(file.name, file.size_bytes)

    # verify=True hashes the file and compares it with the declared checksum.
    path = client.bitstreams.download(file, Path("out.pdf"), verify=True)
```

## From a landing page URL to the right installation

`split_handle` reads the installation and the handle out of the URLs that
landing pages come as. A `hdl.handle.net` URL or a bare handle names no
installation, so both need the one you have.

```python
from bibliofabric.dspace import split_handle

split_handle("https://dspace.mit.edu/handle/1721.1/179826")
# ('https://dspace.mit.edu', '1721.1/179826')
split_handle("https://nrs.harvard.edu/urn-3:HUL.InstRepos:10976353")
# ('https://dash.harvard.edu', '1/10976353')
split_handle("hdl:1721.1/179826", base_url="https://dspace.mit.edu")
# ('https://dspace.mit.edu', '1721.1/179826')
```

Anything else, a DOI for example, raises `ConfigurationError`. `find()`
also takes a DOI, but only installations that register their DOIs as
persistent identifiers answer it; MIT does not.

## Next

- [Upstream quirks](upstream-quirks.md) lists what the live installations
  answered, with dates.
- [API reference](reference.md) documents every class and method.
