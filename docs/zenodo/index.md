---
title: "Zenodo"
---

# Zenodo

The Zenodo client (`bibliofabric.zenodo`) is a Python client for the [Zenodo REST API](https://developers.zenodo.org/). It covers records (with versions, files, and downloads), communities, vocabularies, the OAI-PMH endpoint, and depositions for writing to Zenodo. Every call returns a typed Pydantic model, and the client paces the search routes to the limits the live API enforces. It ships an async client and a generated sync twin with the same API. Install follows the [setup guide](../guide/setup.md).

## Credentials

Public reads need no token. The optional `ZENODO_API_TOKEN` environment variable raises the page size cap from 25 to 100 and allows private record reads; the client sends it as an `Authorization: Bearer` header. An OAuth2 application can act instead: set `ZENODO_OAUTH_CLIENT_ID` and `ZENODO_OAUTH_CLIENT_SECRET` and the client authenticates with the client-credentials grant for the deposit routes. You can also pass both values as constructor arguments, `ZenodoClient(api_token=...)` and `ZenodoClient(mailto=...)`; an explicit argument wins over the environment value. `mailto=` sets the contact address in the `User-Agent`. See [settings](../guide/settings.md) for the `ZENODO_` variables and [deposits](usage/depositions.md) for the write routes.

## Quick start

```python
import asyncio

from bibliofabric.zenodo import ZenodoClient, community


async def main():
    async with ZenodoClient() as client:
        record = await client.records.get("10.5281/zenodo.24378467")
        print(record.title)

        page = await client.records.search(
            {"type": "dataset"},
            query=community("ror-data"),
            sort="mostrecent",
            page_size=3,
        )
        print(page.total, [r.title for r in page.results])

        versions = await client.records.versions(24378467, page_size=5)
        print(versions.total)


asyncio.run(main())
```

The `get()` call accepts a DOI, a record URL, a bare version id, or a concept id, and returns a `ZenodoRecord`. `search()` returns a `Page`; `versions()` lists every published version of a concept. The script prints:

```text
ROR Data
3 ['ROR Data', 'ROR Data 2021-09-23', 'ROR Data 2021-03-25']
97
```

## Sync quick start

`ZenodoSyncClient` is generated from the async source and takes the same calls without `async`:

```python
from bibliofabric.zenodo import ZenodoSyncClient, community

with ZenodoSyncClient() as client:
    record = client.records.get("10.5281/zenodo.24378467")
    print(record.title)

    page = client.records.search(
        {"type": "dataset"},
        query=community("ror-data"),
        sort="mostrecent",
        page_size=3,
    )
    print(page.total, [r.title for r in page.results])

    versions = client.records.versions(24378467, page_size=5)
    print(versions.total)
```

The output is the same as the async script. When to use which client is covered in [async or sync](../guide/async-sync.md).

## What the client offers

| Attribute | Returns | Common methods | Client-specific methods |
|---|---|---|---|
| `client.records` | `ZenodoRecord` | `get`, `search`, `iterate`, `collect`, `first`, `count`; `batch_get` is disabled | `versions()`, `latest()`, `files()`, `download_file()`, `communities()`, `export()` |
| `client.communities` | `ZenodoCommunity` | `get`, `search`, `iterate`, `collect`, `first`, `count`; `batch_get` is disabled | `records()` searches the records of one community, `subcommunities()` lists its children |
| `client.vocabularies` | `ZenodoVocabulary` | `search(name)`, `iterate(name)`, `collect(name)`, `first(name)`, `count(name)`, `get(name, id)` | the four large vocabularies route to their top-level paths automatically |
| `client.oai` | OAI-PMH answer models | None of the common methods | `identify()`, `list_metadata_formats()`, `list_sets()`, `list_identifiers()`, `list_records()`, `get_record()`, `iterate_records()`, `iterate_identifiers()` |
| `client.depositions` | `ZenodoDeposition` | None of the common methods | `list()`, `get()`, `create()`, `update()`, `upload_file()`, `delete_file()`, `delete()`, `edit()`, `discard()`, `new_version()`, `publish()`; every route needs a token or OAuth2 credentials |

`search()`, `iterate()`, `collect()`, `first()`, and `count()` on records and community records accept `all_versions=True` and the query helpers from `bibliofabric.zenodo.filters`. Paging is page-based, with a cap of 10,000 results per search; the details are in [paging](../guide/paging.md) and [search](../guide/search.md).

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/zenodo](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/zenodo):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/zenodo/quickstart.py) searches records, fetches one, and iterates a bounded result stream.
- [`files.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/zenodo/files.py) lists the files of a record and downloads a small one into a temporary directory.
- [`oaipmh.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/zenodo/oaipmh.py) runs the OAI-PMH verbs.
- [`records_sync.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/zenodo/records_sync.py) does the same with `ZenodoSyncClient`.

## Next

- [Records](usage/records.md), the guide to search, versions, files, and downloads.
- [Deposits](usage/depositions.md), the guide to creating, uploading, and publishing with `client.depositions`.
- [Errors and rate limits](../guide/errors.md): what the client retries and the two search-rate classes.
- [Upstream quirks](upstream-quirks.md): what the live Zenodo API does that its documentation does not say.
- The [API reference](reference.md), generated from the source.
