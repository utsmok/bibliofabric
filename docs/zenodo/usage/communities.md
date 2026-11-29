---
title: "Zenodo: Communities"
---

# Communities

`client.communities` talks to Zenodo's community routes and returns `ZenodoCommunity` models. Later blocks on this page reuse the `client` created here.

```python
import asyncio

from bibliofabric.zenodo import ZenodoClient

client = ZenodoClient()
```

## Find a community

`search()` queries the community catalog. Communities page like records (`size` up to 25, `page` from 1) and answer facet counts in `Page.meta`:

```python
page = await client.communities.search(query="data curation", page_size=3)
for community in page.results:
    print(community.slug, community.metadata.title)
```

```text
dcc27 Data Curation Conference 2027
mdmc Master in Data Management and Curation (MDMC) AA 2024-2025
mdmc25-26 Master in Data Management and Curation (MDMC) AA 2025-2026
```

`get()` accepts the slug (`ror-data`) or the community URL. The `id` field of a community is a UUID, but the routes accept the slug as well:

```python
community = await client.communities.get("ror-data")
print(community.id, community.metadata.title)
```

```text
433f41f0-e824-4498-9ae9-87baadcc27c7 ROR Data
```

## Search the records of one community

`records()` searches the records accepted into one community. It takes the same arguments as the records search, including `all_versions=True` and `on_error="skip"`, and answers the record envelope, so the results are `ZenodoRecord` objects and `Page.meta` carries the record facet counts:

```python
page = await client.communities.records(
    "ror-data", {"type": "dataset"}, query="ROR", page_size=5
)
print(page.total, [record.id for record in page.results])
```

```text
3 [5534443, 24378467, 4929693]
```

## List subcommunities

`subcommunities()` lists the children of one community. Most communities carry no children, so `total` is usually 0:

```python
page = await client.communities.subcommunities("zenodo")
print(page.total, [entry.slug for entry in page.results])
```

```text
0 []
```

## Where to go next

- [Records](records.md) for the search parameters, versions, and files.
- [Errors and retries](../../guide/errors.md); the community-records search runs in the slower `search` rate class.
- [Upstream quirks](../upstream-quirks.md).
