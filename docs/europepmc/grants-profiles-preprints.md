---
title: "Europe PMC: Grants, profiles, and preprints"
---

# Grants, profiles, and preprints

The client wraps three smaller resources: the grants (Grist) API, the profile endpoint, and the preprint-scoped article resource. The examples on this page use the client from the first block; later blocks reuse it.

```python
import asyncio

from bibliofabric.europepmc import EuropePmcClient

client = EuropePmcClient()
```

## Search the grants database

`client.grants` talks to the [grants RESTful (Grist) API](https://europepmc.org/GristAPI), which holds the grants of the Europe PMC funders. `search()` returns a `Page[GrantRecord]`; `total` is the `hitCount` the API reports (a JSON string upstream, read as an int).

```python
page = await client.grants.search("malaria", page=1)
print("total:", page.total)
record = page.results[0]
print("grant:", record.grant.id, record.grant.funder.name)
print("person:", record.person.family_name)
```

```text
total: 1739
grant: 346897 Wellcome Trust
person: Masiga
```

The route pages with `page` and has no page-size parameter; each page carries a fixed number of records, and the upstream repeats some records inside a page. `iterate()` walks pages until the record list empties and yields `GrantRecord` objects one by one; `limit` bounds the number of records, `limit=0` sends no request, and a negative `limit` raises `ConfigurationError`. `count()` returns the `hitCount` without fetching records, `first()` returns the first `GrantRecord` or `None`, and `collect()` gathers every record into a list.

```python
count = 0
async for record in client.grants.iterate("malaria", limit=3):
    count += 1
    print("grant:", record.grant.id, record.grant.funder.name)
print("iterated:", count)
```

```text
grant: 346897 Wellcome Trust
grant: 346897 Wellcome Trust
grant: 346897 Wellcome Trust
iterated: 3
```

The repeated id comes from the upstream page. The Grist service lists the same grant record more than once inside a page, and the client passes records through unchanged. The field query `ga:Wellcome Trust`, which older documentation suggests, answers `HitCount: "0"`, while free-text queries such as `malaria` work; see [upstream quirks](upstream-quirks.md).

## Profile a query

`profile()` reports how many articles match a query per source (`MED`, `PMC`, `PPR`, and others), publication type, and subset. It is one request, not paged.

```python
response = await client.profiles.profile('AUTH:"Kucsko G"')
for source in response.profile_list.source:
    print("profile:", source.name, source.count)
```

```text
profile: AGR 0
profile: CBA 0
profile: CTX 0
profile: ETH 0
profile: HIR 0
profile: MED 6
profile: PAT 0
profile: CIT 0
profile: PMC 0
profile: PPR 0
```

The query is a Europe PMC query string, usually an author query such as `'AUTH:"Kucsko G"'` or a grant query. `profile_type` accepts `all` (the default), `lite`, or `core`, and `synonym=True` expands query terms with MeSH synonyms. `client.profiles.fields()` and `client.articles.index_terms()` both read the searchable index terms; `fields()` returns the typed `FieldsResponse` and `index_terms()` the bare term list.

## Search preprints only

Europe PMC indexes preprints under the `PPR` source. `client.preprints` is the article resource scoped to that source. It wraps every query in `SRC:PPR AND (...)`, with the caller query parenthesized so that its `OR` branches stay inside the scope. Every entry point applies the scope, including `count()`, `search_post()`, and `iterate_post()`. `get()` and `exists()` fetch a single preprint through the article route with the `PPR` source; the id accepts `PPR1380554`, `PPR:PPR1380554`, `PPR/PPR1380554`, or a copied Europe PMC preprint URL, and a combined id with another source raises `ConfigurationError` that names `client.articles.get()`. `batch_get()` raises `ConfigurationError` naming `get()`, because no route returns many preprints at once. `get()` raises `NotFoundError` for an unknown id, and `exists()` returns `False` for it. The inherited article routes that fail on `PPR` ids raise `ConfigurationError` before any request: `references()`, `citations()`, and `full_text_xml()`. `supplementary_files()` works on a preprint id.

```python
page = await client.preprints.search(query="nanodiamond", page_size=3)
print("total:", page.total)
print("sources:", {record.source for record in page.results})

total = await client.preprints.count(query="TITLE:novel")
print("count:", total)

count = 0
async for record in client.preprints.iterate(page_size=10, limit=3):
    count += 1
    print("ppr:", record.id, record.title)
print("iterated:", count)
```

```text
total: 57
sources: {'PPR'}
count: 25371
ppr: PPR1380554 Domain-general and domain-specific neural mechanis
ppr: PPR1380548 The fate of social dilemmas under randomly fluctua
ppr: PPR1380542 p53β, an alternatively spliced isoform of p53, ind
iterated: 3
```

Titles in this output are cut at 60 characters for brevity. A single preprint record comes from `client.articles.get("PPR:PPR324115")`, because `/search` serves no single-record route.
