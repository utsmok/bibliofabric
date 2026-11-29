# Search

ORCID exposes one Solr index through two routes. Both accept the same
query syntax, require a non-blank `query`, and raise
`ConfigurationError` without one. The `rows` and `start` parameters of
the API map to the bibliofabric paging arguments: `page_size` sets the
page size, and `page` turns into a zero-based offset; see
[paging](../guide/paging.md) for the shared operations. The snippets
of this page run top to bottom with top-level `await`, and the first
block creates the `client` every later block reuses.

## Search expanded profiles

`/expanded-search/` answers one expanded profile per result: names,
credit name, other names, emails, and institutions. The route supports
`search()`, `iterate()`, `collect()`, `first()`, and `count()`;
`get()` and `exists()` raise `ConfigurationError`, because it has no
single-item path.

```python
from bibliofabric.orcid import OrcidClient

client = OrcidClient()

page = await client.expanded_search.search(
    query="family-name:Hickey", page_size=5, page=2
)
print("total:", page.total, "| page:", page.page)
for result in page.results:
    print(
        "   ",
        result.orcid_id,
        result.given_names,
        result.family_names,
        result.institution_name,
    )
```

```text
total: 520 | page: 2
    0000-0001-8323-5187 Jean-Pierre Hickey | []
    0000-0001-5659-1813 Terry Hickey | []
    0000-0002-3278-4933 Gary Hickey | []
    0000-0002-3653-953X Molly Hickey | []
    0000-0002-3487-1643 Zachary Hickey | []
```

`institution_name` is a list, and many records carry none. A page past
the total answers an empty result list with the total intact. Keep
`page_size` at 100 or below: a larger `rows` value makes the server
answer HTTP 500 with a Solr exception (verified 2026-11-27).

`iterate()` walks pages until `limit` records are read.

```python
async for result in client.expanded_search.iterate(
    query="family-name:Hickey", page_size=10, limit=10
):
    print("iterated", result.orcid_id)
```

```text
iterated 0000-0003-4544-3254
iterated 0000-0001-8266-8597
iterated 0000-0002-3030-4289
iterated 0000-0001-9199-3316
iterated 0000-0001-7692-3061
iterated 0000-0002-0360-5975
iterated 0000-0001-5584-9528
iterated 0000-0002-1503-935X
iterated 0000-0003-1889-8114
iterated 0000-0001-6018-9915
```

`count()` returns the total in one request.

```python
print(await client.expanded_search.count(query="family-name:Hickey"), "via count()")
```

```text
520 via count()
```

## Search identifiers only

`/search/` answers the same index with one `orcid-identifier` per result
and no profile fields, so it costs less per page when you only need iDs.
`client.search` supports the same five operations and the same required
`query`.

```python
page = await client.search.search(query="family-name:Hickey", page_size=5)
print(page.total, "solr results")
for result in page.results:
    print("   ", result.orcid_identifier.path)
```

```text
520 solr results
    0000-0003-4544-3254
    0000-0001-8266-8597
    0000-0002-3030-4289
    0000-0001-9199-3316
    0000-0001-7692-3061
```

`first()` returns the first match or `None`.

```python
found = await client.search.first(query="Turing")
print(found.orcid_identifier.path)
```

```text
0000-0002-0185-5110
```

## Download CSV

`csv()` queries the same index and returns CSV text with a header row.
`fields` picks the columns through the `fl` parameter; without it ORCID
answers its nine default columns (`orcid`, `email`, `given-names`,
`family-name`, `given-and-family-names`,
`current-institution-affiliation-name`,
`past-institution-affiliation-name`, `credit-name`, `other-names`).
`rows` above 100 are capped to 100 before the request is sent, because a
larger page makes Solr answer HTTP 500.

```python
csv_text = await client.expanded_search.csv(
    "family-name:hickey",
    fields=["orcid", "given-names", "family-name"],
    rows=5,
)
for line in csv_text.splitlines()[:3]:
    print("   ", line)
```

```text
    orcid,given-names,family-name
    0000-0003-4544-3254,Delia,Hickey
    0000-0001-8266-8597,Brice,Hickey
```

## Query syntax

The query is a Solr query string over indexed fields: `family-name:Kucsko`,
`given-names:Georg`, `text-and-title:magnetic`, `doi:10.1088/...`, and so
on. A plain word searches the default fields. An unknown field name makes
the server answer HTTP 500 rather than a validation error, so quote field
values and check spellings before paging through results.
