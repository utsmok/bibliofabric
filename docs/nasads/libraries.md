---
title: "NASA ADS libraries"
---

# Libraries

The libraries service stores the bibcode collections ADS users build in the [interface](https://ui.adsabs.harvard.edu/user/libraries). The client wraps the read routes: list your libraries, read one library with its documents, and read a public library by id. Creating, editing, and deleting libraries and documents are write routes; this client does not send them.

## Verification status

This page was written from the published API documentation (the `Libraries_API_Python` notebook and the `biblib.yaml` OpenAPI service in the [adsabs-dev-api repository](https://github.com/adsabs/adsabs-dev-api), plus the `biblib-service` source) without a live check, because no ADS token was available. Run `packages/bibliofabric/examples/nasads/libraries.py` against your own token to confirm the shapes.

## List your libraries

```python
import asyncio

from bibliofabric.nasads import NasAdsClient


async def main():
    async with NasAdsClient() as client:
        libraries = await client.libraries.list(sort="date_last_modified", order="desc")
        for library in libraries.libraries:
            print(library.id, library.name, library.num_documents)


asyncio.run(main())
```

`libraries.list()` returns a `LibraryList` whose `libraries` entries carry `id`, `name`, `description`, `num_documents`, `date_created`, `date_last_modified`, `permission` (`read`, `write`, `admin`, or `owner`), `public`, `num_users`, and `owner`. The route lists the libraries of the token's user. `start` and `rows` page the list, and `sort` orders it by `date_created`, `date_last_modified`, or `name` with `order="asc"` or `order="desc"`.

## Read one library with its documents

```python
contents = await client.libraries.get("Z7cCXDXQRC2HxB8CA8uu2g", start=0, rows=25)
for bibcode in contents.documents:
    print(bibcode)
```

`libraries.get()` pages the documents with `start` and `rows` and sorts them with `sort` (the service default is `date desc`). The route validates the stored bibcodes against the search index, so besides `documents` the answer carries:

- `metadata`: the same `Library` model the list returns.
- `solr`: the raw validation answer from the Solr `bigquery` endpoint.
- `updates`: how the validation changed the stored bibcodes (`num_updated`, `duplicates_removed`, `update_list`).

Pass `select=["bibcode", "title"]` to request extra fields in the `solr` validation, `raw=True` to get the stored bibcodes even when ADS no longer holds them, and `notes=True` to receive the library's notes. An unknown library id raises `NotFoundError`.

## Public libraries

A public library is readable by any authenticated user through the same `libraries.get()` route; there is no separate public route. The `public` flag on the library metadata tells you whether a library is publicly visible. Take the library id from the ADS interface URL of the library.

## Sync client

```python
from bibliofabric.nasads import NasAdsSyncClient

with NasAdsSyncClient() as client:
    libraries = client.libraries.list()
    for library in libraries.libraries:
        print(library.name)
```

## Reference

The full method and model list lives in [reference](reference.md). The stored-query reads of the vault service are separate; see [stored queries](stored-queries.md).
