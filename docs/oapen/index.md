---
title: "OAPEN Library"
---

# OAPEN Library

The OAPEN client (`bibliofabric.oapen`) is a Python client for the [OAPEN Library](https://library.oapen.org). It covers the REST search (`/rest/search`), item reads by handle, and the OAI-PMH endpoint through the shared harvester. OAPEN metadata is CC0. It ships an async client and a generated sync twin with the same API. Install follows the [setup guide](../guide/setup.md).

The library also distributes the catalogs of Big Ten Open Books and other collection partners, so records from those projects arrive through this client. OAPEN shares one DSpace platform family with DOAB, so both clients use the same parsing in `bibliofabric.dspace`.

## Credentials and the REST gate

Public reads need no credentials, and the OAPEN documentation mentions no API key. The OAPEN Library gates its REST API by source address: many datacenter and cloud networks answer `403 Your address is not allowed to access this API`. The OAI-PMH endpoint on the same host answers datacenter addresses without a key, so the client remains fully usable through `client.oai` from any network. `mailto=` sets the contact address in the `User-Agent`. See [settings](../guide/settings.md) for the `OAPEN_` variables.

## Quick start

```python
import asyncio

from bibliofabric.oapen import OapenClient, collection


async def main():
    async with OapenClient() as client:
        page = await client.works.search(
            query=collection("Knowledge Unlatched (KU)"),
            sort="dc.date.accessioned_dt:desc",
            page_size=10,
        )
        for book in page.results:
            print(book.title, book.year, book.doi)

        book = await client.works.by_handle("20.500.12657/60401")
        print(book.handle, book.publisher)


asyncio.run(main())
```

`works.search()` returns a `Page` of `OapenWork` models with complete metadata and bitstream lists, because the resource always requests `expand=metadata,bitstreams`. `by_handle()` accepts the bare handle, the record page URL, the `hdl.handle.net` URL, and the OAI identifier spelling. `count()` is not available because the search answers no total; walk `search()` or `iterate()` instead.

## OAI-PMH harvesting

Harvest with `metadata_prefix="xoai"`. The `oai_dc` prefix drops DOIs and `dc.type`, which the work models need. Records flagged deleted carry no metadata.

```python
from bibliofabric.oapen import OapenWork

async with OapenClient() as client:
    async for record in client.oai.iterate_records("xoai"):
        if record.header.deleted or record.metadata is None:
            continue
        book = OapenWork.from_oai(record)
        print(book.handle, book.doi)
```

## Sync quick start

`OapenSyncClient` is generated from the async source and takes the same calls without `async`:

```python
from bibliofabric.oapen import OapenSyncClient

with OapenSyncClient() as client:
    page = client.works.search(query="open access monographs", page_size=5)
    print(page.results[0].title)
```

## Filters and sort

The `query` parameter takes free text plus Solr-style field clauses. The filter helpers quote values and name the fields the OAPEN REST API guide documents: `title()`, `collection()`, `funded_by(uuid)`, `published_by(uuid)`, `added_between(start, end)`, plus `term()`, `phrase()`, `any_of()`, and `all_of()`. Funder and publisher searches take a UUID that you find with a `grantor.name` or `publisher.name` search first, as the guide describes. Sort fields take `field:asc` or `field:desc`; date fields need the `_dt` suffix (`dc.date.issued_dt`), title sorts use `dc.title_sort`.

## What each field means

`OapenWork` fields map from the qualified DSpace metadata. DOIs come from `oapen.identifier.doi` (a bare lower-case DOI on `book.doi`), ISBNs from `oapen.relation.isbn`, publisher names from the `linkedItemsMetadata` blocks, and chapters carry the parent book on `part_of_title`. `work_type` is the raw `dc.type` value, `book` or `chapter`. Every export writer that accepts works reads `OapenWork` through the registered adapter, keyed by handle.

## Upstream quirks

- The REST gate described above, with no documented API key. Re-test the REST routes from an allowed address before relying on them in production.
- The search response is a JSON array of items and carries no total. The client raises an error instead of reading a malformed body as an empty result.
- `dc.identifier` holds internal ids and ONIX codes, not DOIs.
- Chapter titles literally start with `Chapter `; the client keeps them as the repository serves them.

## API reference

See [the OAPEN reference page](reference.md) for the generated API documentation.
