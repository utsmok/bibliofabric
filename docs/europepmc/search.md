# Search

`client.search` talks to the `/search` endpoint. Every method sends `format=json` and returns a `Page` whose records are `SearchResult` models. The examples on this page use the client from the first block; later blocks reuse it.

```python
import asyncio

from bibliofabric.europepmc import EuropePmcClient

client = EuropePmcClient()
```

## Get one page of results

```python
page = await client.search.search(
    query="CRISPR AND OPEN_ACCESS:Y", result_type="lite", page_size=5
)
print("total:", page.total)
print("next_cursor set:", page.next_cursor is not None)
print(page.results[0].title)
```

```text
total: 169390
next_cursor set: True
Controlling CRISPR: a review of current anti-CRISPR technologies.
```

`query` is a Europe PMC query string: free text, field queries (`DOI:`, `PMCID:`, `AUTH:`, `SRC:PMC`), boolean operators, and parentheses. The [search guide](../guide/search.md) covers the shared `select=` and paging parameters.

## Choose the record shape

`result_type` picks how much each record carries: `"idlist"` returns ids only, `"lite"` returns scalar metadata, and `"core"` (the default) adds the abstract, MeSH headings, grants, chemicals, and full text URLs.

```python
page = await client.search.search(
    query="nanodiamond AND OPEN_ACCESS:Y", result_type="idlist", page_size=3
)
for record in page.results:
    print(record.id, record.source)
```

```text
42769596 MED
42921275 MED
42883136 MED
```

The route answers an invalid `resultType` with HTTP 200 and an XML `errorBean` body, and the client raises that answer as `APIError`. The synonym flag expands query terms with MeSH synonyms, for example `search(query="cancer", synonym=True)`.

## Sort results

`sort` takes an expression such as `"CITED desc"`, `"P_PDATE_D asc"`, or a sequence such as `["CITED", "desc"]`, which the client joins with a space. The field must be one of `CITED`, `P_PDATE_D`, `PDATE`, `AUTHOR_ID`, or `RELEVANCE`; other fields are rejected before the request.

```python
page = await client.search.search(
    query="nanodiamond", sort="CITED desc", result_type="lite", page_size=3
)
for record in page.results:
    print(record.cited_by_count, record.title)
```

```text
1670 The antimicrobial activity of nanoparticles: present situati
1080 Ultrasensitive proteome analysis using paramagnetic bead tec
1037 Chemistry of MRI Contrast Agents: Current Challenges and New
```

The live run that produced this output cut titles at 60 characters.

## Page through every match

Search pages with `cursorMark` tokens. `nextCursorMark` repeats unchanged once the result list is exhausted, and `iterate()` stops on that. `limit` bounds the number of records.

```python
count = 0
async for record in client.search.iterate(
    query="nanodiamond AND SRC:MED", result_type="lite", page_size=5, limit=10
):
    count += 1
    print(record.id, record.title)
print("iterated:", count)
```

```text
42769596 Graphene-nanodiamond membranes for atomic-impact sensing: de
42921275 Spin-Uniform Nanodiamond Quantum Sensors for Reproducible In
42883136 Imaging Contrast of Diamond Nanoparticle Structures on Diffe
iterated: 10
```

The live run that produced this output cut titles at 60 characters.

Pass a saved cursor back with `iterate(query="cancer", cursor=saved_cursor)` to resume. A search can take about ten seconds, and the client timeout default of 30 seconds covers that. `page_size` is capped at 1000, the maximum the API accepts; a larger value answers HTTP 404.

## Count matches

`count()` sends the same query and returns `hitCount` without fetching records.

```python
total = await client.search.count(query="SRC:PPR AND TITLE:nanodiamond")
print("count:", total)
```

```text
count: 23
```

## Search over POST

`POST /searchPOST` is the same search with the parameters in a form-encoded body. `search_post()` mirrors `search()`, and cursor paging works on the route, so `iterate_post()` mirrors `iterate()` with the same `limit`, `cursor`, `on_error`, `on_page`, and `failures` parameters. `limit=0` sends no request, and a negative `limit` raises `ConfigurationError`.

Europe PMC serves no single-record route under `/search`, so `client.search.get()` and `client.search.exists()` raise `ConfigurationError` that names `client.articles` as the way to fetch a record. `client.articles.get()` serves `GET /article/{source}/{id}` for preprints too, and `client.preprints.get(id)` does the same for preprint ids in any accepted form.

```python
page = await client.search.search_post(
    query="quantum dot", result_type="lite", page_size=2
)
print("post total:", page.total)

count = 0
async for record in client.search.iterate_post(
    query="quantum dot", result_type="lite", page_size=5, limit=4
):
    count += 1
print("iterate_post records:", count)
```

```text
post total: 48360
iterate_post records: 4
```

## List the searchable fields

`fields()` returns the `/fields` terms; `client.profiles.fields()` returns the same list as a typed `FieldsResponse` model.

```python
fields = await client.search.fields()
print(len(fields), fields[:5])
```

```text
143 ['ABBR', 'ABSTRACT', 'ACCESSION_ID', 'ACCESSION_TYPE', 'ACK_FUND']
```
