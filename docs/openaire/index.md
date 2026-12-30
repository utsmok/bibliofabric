---
title: "OpenAIRE"
---

# OpenAIRE

The OpenAire client (`bibliofabric.openaire`) reads the [OpenAIRE Graph API](https://graph.openaire.eu/docs/apis/)
for research products, projects, organizations, data sources, and persons,
plus the [Scholexplorer API](https://api.scholexplorer.openaire.eu) for
relationships between products. Every call returns typed Pydantic models, and
the same calls work through an async client and a generated sync twin.

## Credentials

The API works anonymously, but the anonymous budget is small. For the
registered-service quota, set `OPENAIRE_CLIENT_ID` and
`OPENAIRE_CLIENT_SECRET` (environment variables or a `.env` file in the
working directory). You register a service at the [OpenAIRE AAI](https://aai.openaire.eu/)
to get them, and the client then fetches and reuses a bearer token from the
OpenAIRE Keycloak endpoint. Setting only one of the two raises
`ConfigurationError`. `OPENAIRE_REFRESH_TOKEN` (or `refresh_token=`) selects
OAuth2 refresh-token authentication instead, and an explicit `auth_strategy=`
overrides both. See the [settings guide](../guide/settings.md) for every
variable.

## Quick start

```python
import asyncio

from bibliofabric.openaire import OpenAireClient, ResearchProductsFilters


async def main() -> None:
    async with OpenAireClient() as client:
        # get() accepts DOIs (bare or as a resolver URL) and internal ids.
        product = await client.research_products.get("10.1038/nature12373")
        print(product.main_title, product.publication_date)

        page = await client.research_products.search(
            ResearchProductsFilters(type="publication"),
            query="graph neural networks",
            page_size=5,
        )
        print(page.total, "matches")
        for product in page.results:
            print(" ", product.id, product.main_title)

        async for project in client.projects.iterate(limit=3):
            print(project.id, project.acronym or project.code)


asyncio.run(main())
```

```text
Nanometre-scale thermometry in a living cell 2013-07-31
44767 matches
  doi_________::8c0e5864eff5feb32cfcbf2349fa5b26 Methods for Constructing Graph Neural Networks
  doi_dedup___::7b405ec41e15bac01b33de27a98567ce Graph Neural Networks : Graph Representation Learning using Neural Networks
  doi_dedup___::0f5568a333773206dcd1703c11cade1d Neural networks and graph theory
  doi_dedup___::100a4690365edaed3d53dfca053c6146 Graph-Based Fast-Flux Domain Detection Using Graph Neural Networks
  doi_dedup___::4063c811546bcb8464d4b3211e900378 Reverse-Graph Enhanced Graph Neural Networks for Session-Based Recommendation
100002089___::1e5e62235d094afd01cd56e65112fc63 unidentified
100007490___::1e5e62235d094afd01cd56e65112fc63 unidentified
100007630___::1e5e62235d094afd01cd56e65112fc63 unidentified
```

The project ids in the last three lines are
unlinked records that the Graph serves first for an unfiltered `iterate()`;
the [projects guide](usage/projects.md) shows how to narrow them.

## Sync quick start

```python
from bibliofabric.openaire import OpenAireSyncClient, ResearchProductsFilters

with OpenAireSyncClient() as client:
    product = client.research_products.get("10.1038/nature12373")
    print(product.main_title, product.publication_date)

    page = client.research_products.search(
        ResearchProductsFilters(type="publication"),
        query="graph neural networks",
        page_size=5,
    )
    print(page.total, "matches")
    for product in page.results:
        print(" ", product.id, product.main_title)
```

The output matches the async script above. Use the sync client in scripts,
notebooks, or threads; it never starts or touches an event loop. The
[async and sync guide](../guide/async-sync.md) explains when each fits.
Both variants take the same parameters, raise the same errors, and enforce
the same limits.

## What the client offers

| Attribute | Returns | Methods | `get()` accepts |
|---|---|---|---|
| `client.research_products` | `ResearchProduct` records | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`, `batch_get`, plus `batch_get_by_doi`, `batch_get(select=...)`, `by_orcid`, `relations`, `iterate_relations`, `relation_types`, `facets` | internal id or DOI |
| `client.projects` | `Project` records | `get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`, `batch_get`, `facets` | internal id |
| `client.organizations` | `Organization` records | the project list plus `find_variants` | internal id |
| `client.data_sources` | `DataSource` records | the project list | internal id |
| `client.persons` | `Person` records | the project list plus `batch_get_by_orcid` | internal id or ORCID iD |
| `client.scholix` | `ScholixRelationship` links | `search`, `iterate`, `list_link_providers`, `list_link_publishers`, `kpi` | no `get()` |

The five Graph resources paginate through `iterate()` (100 per page by
cursor) and answer `count()` without fetching records. `batch_get` fetches
many internal ids in chunks of 50. The Scholix resource talks to a second
host, throttles itself to one request per second, and has no id lookup.
`get()` resolves a DOI or an ORCID iD through the matching V4 filter and
raises `NotFoundError` when nothing matches.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/openaire](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/openaire):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openaire/quickstart.py): DOI lookup, search, and a bounded project iterate.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openaire/sync_quickstart.py): the same calls with the sync client.
- [`batch_and_fields.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openaire/batch_and_fields.py): batch DOI lookups, sparse `select` fetches, and one aggregation.
- [`links_and_scholix.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/openaire/links_and_scholix.py): relations through the Graph links route and Scholix.

## Errors and limits

Every error derives from `BibliofabricError`; import them from the package
root (`from bibliofabric import NotFoundError`):

| Exception | Raised when |
|---|---|
| `NotFoundError` | the API answers 404 |
| `AuthError` | token fetch or authentication fails |
| `RateLimitError` | the API answers 429 after retries |
| `TimeoutError` | the request exceeds the timeout |
| `NetworkError` | connection or DNS failure |
| `ValidationError` | a response record fails model validation |
| `ConfigurationError` | invalid client usage, such as an unknown sort field |

`ValidationError` carries the raw record. Pass `on_error="skip"` and a
`failures` list to `search` or `collect` to keep going past bad records and
inspect them afterwards.

The core retries transient failures (429, 500, 502, 503, 504, and network
errors) with exponential backoff and honors `Retry-After`. Client defaults
follow the [OpenAIRE terms of use](https://graph.openaire.eu/docs/apis/terms):
at most 2 requests per second, one at a time, on the Graph host, and 1 request
per second on the Scholexplorer host. Without credentials the Graph host is
also capped at 60 requests per hour: the 61st request waits until the hour is
over. Change the defaults through `OpenAireSettings`
(`max_requests_per_second`, `max_concurrency`, `max_requests_per_window`,
`window_seconds`). Set `mailto` in the settings
to attach your contact address to every V4 request for polite-pool admission;
V3 routes and the Scholix host reject `mailto`, so the client attaches it to
V4 requests only.

## Next

- [Research products](usage/research_products.md): search, filters, batch lookups, and aggregations.
- [Upstream quirks](upstream-quirks.md): the caps and silent truncations of the two APIs.
- [API reference](reference.md): every public class generated from the source.
