# Authors

`client.authors` talks to the `/author` routes and returns `Author` models. Later blocks on this page reuse the `client` created here.

```python
import asyncio

from bibliofabric.semanticscholar import SemanticScholarClient

client = SemanticScholarClient()

author = await client.authors.get("1741101", select=["name", "hIndex", "paperCount"])
print(author.authorId, author.name, author.hIndex, author.paperCount)
```

```text
1741101 Oren Etzioni 89 262
```

## Get one author

`get()` takes the bare Semantic Scholar author id. Without `fields` (the same list `select` accepts) the API answers with `authorId` only, and `externalIds` and `papers` are key-gated upstream: a keyless request that asks for them answers HTTP 400. An unknown id raises `NotFoundError`; `exists()` returns `False` for one:

```python
print(await client.authors.exists("1741101"))
```

```text
True
```

The `Author` model keeps the API's camelCase names (`authorId`, `paperCount`, `hIndex`) and holds fields the API adds later in `model_extra`.

## Search authors

`search()` returns one `Page`. `search()`, `iterate()`, `collect()`, `first()`, and `count()` come from the resource base; paging uses `offset` and `limit` like the paper search:

```python
page = await client.authors.search(
    query="adam smith", fields=["name", "affiliations"], page_size=5
)
print(page.total, page.results[0].name)
```

```text
512 Adam M. Smith
```

A search page holds up to 1000 authors.

## List the papers of one author

`papers(id)` returns one page of `Paper` records. The route serves at most the most recent 10,000 papers of an author:

```python
page = await client.authors.papers(
    "1741101", fields=["title", "year", "citationCount"], limit=5
)
print(len(page.results), page.results[0].title[:50])
```

```text
5 Beyond Model Alignment: The Case for Bounded Auton
```

## Fetch many authors at once

`batch()` sends `POST /author/batch` calls of up to 1000 ids each. The API answers `null` for unknown ids and the client drops those entries; the POST is a read and is sent with retries:

```python
authors = await client.authors.batch(
    ["1741101", "1780531", "99999999"], fields=["name", "hIndex"]
)
print(len(authors), [a.name for a in authors])
```

```text
2 ['Oren Etzioni', 'Daniel S. Weld']
```

Blank ids raise `ConfigurationError` before any request.

## Where to go next

- [Papers](papers.md) for the paper routes and the id forms.
- [Upstream quirks](upstream-quirks.md) for the key-gated author fields.
