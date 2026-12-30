---
title: "DataCite"
---

# bibliofabric.datacite

The DataCite client (`bibliofabric.datacite`) reads works registered with
DataCite DOIs and the registry around them: repository accounts, providers,
prefixes, prefix assignments, provenance activities, and the citation event
log. It also sends queries to the public GraphQL API. Every call returns
typed Pydantic models, and an async client ships with a generated sync twin
that exposes the same methods.

The upstream references are the [REST API guide](https://support.datacite.org/docs/rest-api)
and the [reference](https://support.datacite.org/reference/get_dois.md) in
the DataCite support portal.

## Credentials

The API needs no credentials. The client never sends a login, and it paces
itself at 1.5 requests per second, just under the documented anonymous
budget of 500 requests per 5 minutes, or at 3 requests per second when
`mailto` is set, under the budget of 1000 for identified callers. Routes that need an account (DOI
writes, media, usage reports) are not wrapped; see
[upstream quirks](upstream-quirks.md).

## Quick start

```python
import asyncio

from bibliofabric.datacite import DataCiteClient


async def main() -> None:
    async with DataCiteClient() as client:
        doi = await client.dois.get("10.5438/0012")
        print(doi.doi, "-", doi.title, f"({doi.publicationYear})")

        page = await client.dois.search(
            {"client-id": "cern.zenodo", "resource-type-id": "dataset"},
            query="photosynthesis",
            page_size=5,
        )
        print(f"{page.total} CERN Zenodo datasets match 'photosynthesis'")
        for record in page.results:
            print(" ", record.doi, "-", record.title)

        async for record in client.dois.iterate({"prefix": "10.5438"}, limit=5):
            print("iterated", record.doi, "created", record.created)


asyncio.run(main())
```

The `search()` call totals change as
Zenodo registers new records. `iterate()` walks a cursor and can go past
the first 10,000 records of a query, where numbered paging stops.

```text
10.5438/0012 - DataCite Metadata Schema Documentation for the Publication and Citation of Research Data v4.0 (2016)
1011 CERN Zenodo datasets match 'photosynthesis'
  10.5281/zenodo.24636016 - Code and derived results for physics-informed inverse learning of C4 photosynthesis from leaf reflectance
  10.5281/zenodo.24636017 - Code and derived results for physics-informed inverse learning of C4 photosynthesis from leaf reflectance
  10.5281/zenodo.24635913 - Code and derived results for physics-informed inverse learning of C4 photosynthesis from leaf reflectance
  10.5281/zenodo.24635914 - Code and derived results for physics-informed inverse learning of C4 photosynthesis from leaf reflectance
  10.5281/zenodo.24511050 - Global Potential Landscape and Leaf-Scale Photosynthesis and Precipitation Response Regimes: Dataset
iterated 10.5438/0001 created 2011-12-07T17:55:37Z
iterated 10.5438/0002 created 2011-12-07T17:55:38Z
iterated 10.5438/0003 created 2011-12-07T17:55:38Z
iterated 10.5438/0004 created 2011-12-07T17:55:38Z
iterated 10.5438/0005 created 2011-12-07T17:55:38Z
```

## Sync quick start

`DataCiteSyncClient` is generated from the async client and behaves the
same: same resources, parameters, errors, and rate limits. It never starts
or needs an event loop, so it works in scripts, Jupyter, and threads. See
[When to use the sync client](../guide/async-sync.md).

```python
from bibliofabric.datacite import DataCiteSyncClient

with DataCiteSyncClient() as client:
    doi = client.dois.get("https://doi.org/10.5438/0012")
    print(doi.doi, doi.resource_type, doi.client_id, doi.citationCount)

    page = client.providers.search(page_size=5)
    for provider in page.results:
        print(provider.symbol, "-", provider.displayName)
```

```text
10.5438/0012 Text datacite.datacite 10
SCPR - 4TU.ResearchData
FAAA - AAAF Association Aéronautique et Astronautique de France
EJIJ - Aalborg University
ACJP - Aalto University
KRIT - Aarhus University
```

## What the client offers

Every resource supports `get()`, `exists()`, `search()`, `iterate()`,
`collect()`, `first()`, and `count()`. The table marks the resources that
add helpers. `batch_get()` raises `ConfigurationError` on every resource,
because DataCite has no route that reads several records by id; fetch each
record with `get()`.

| Attribute | Returns | Adds |
|---|---|---|
| `client.dois` | `DataCiteDoi` records | `activities(doi)` for provenance, `by_related_identifier(doi)` for the records that name a DOI |
| `client.activities` | global `DataCiteActivity` records | |
| `client.clients` | `DataCiteClientRecord` repository accounts | `totals()`, `dois(id)`, `activities(id)` |
| `client.providers` | `DataCiteProvider` members | `totals()`, `dois(id)`, `activities(id)` |
| `client.repositories` | `DataCiteRepository` accounts | `dois(id)` |
| `client.prefixes` | `DataCitePrefix` prefixes | `totals(client_id)`, `dois(id)` |
| `client.client_prefixes` | `DataCiteClientPrefix` assignments | |
| `client.provider_prefixes` | `DataCiteProviderPrefix` assignments | |
| `client.events` | `DataCiteEvent` citations, views, downloads | |
| `client.graphql` | plain dictionaries from GraphQL | `query()` |

Filters travel in typed models (`DoiFilters`, `ClientFilters`,
`ProviderFilters`, `RepositoryFilters`, `PrefixFilters`,
`EventFilters`), and `get()` on DOI-addressed resources accepts bare DOIs
and `https://doi.org/` links in any case. Numbered paging in `search()`
reaches the first 10,000 records of a query; `iterate()` and `collect()`
walk a cursor with no depth limit.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/datacite](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/datacite):

- `quickstart.py` looks up one DOI, searches with filters, and iterates a bounded cursor stream.
- `dois_sync.py` runs the same calls through `DataCiteSyncClient`.
- `rest_vs_graphql.py` reads one DOI through both the REST and the GraphQL API.

## Next

- [DOIs](usage/dois.md), the resource most calls start with.
- [Upstream quirks](upstream-quirks.md), the paging and filter behavior that surprises people.
- [API reference](reference.md), every public class and filter model.
- [Errors and retries](../guide/errors.md), what raises and what the client retries on its own.
