# Search

`client.search` wraps `wbsearchentities` and the REST search routes. The examples on this page use the client from the first block; later
blocks reuse it.

```python
import asyncio

from bibliofabric.wikidata import WikidataClient

client = WikidataClient()
```

## Find entities by label

```python
page = await client.search.search(
    query="douglas adams", language="en", type="item", page_size=3
)
for hit in page.results:
    print(hit.id, hit.label, "-", hit.description)
```

```text
Q28421831 Douglas Adams - American environmental engineer
Q42 Douglas Adams - British science fiction writer and humorist (1952
Q117249850 Douglas Adams - Global Co-Head of Equity Capital Markets, Citi
```

The output above trims the Q42 description, which ends with the years Douglas Adams lived. `language` sets the language to search in (default `en`), `type` picks `item`, `property`, or `lexeme`, and `strict_language=True` searches only in `language`. The result records are `EntitySearchResult` models with `id`, `label`, `description`, `match`, `aliases`, and `concepturi`.

The module reports no total, so `count()` raises `ConfigurationError`. `iterate()` and `collect()` walk `continue` offset pages until the API returns an empty page, and `first()` returns the first hit or `None`:

```python
count = 0
async for hit in client.search.iterate(
    query="crispr", type="item", page_size=5, limit=10
):
    count += 1
    print(hit.id, hit.label)
print("iterated:", count)
```

```text
Q412563 CRISPR
Q17310682 CRISPR-Cas method
Q16965677 Cas9
iterated: 10
```

The module has no per-id route, so `get()`, `exists()`, and `batch_get()` raise `ConfigurationError`; fetch ids through `client.entities`.

## Search through the REST routes

The Wikibase REST API answers `search/items` and `search/properties` with a language-fallback display label:

```python
items = await client.search.search_items("Douglas Adams", language="en", limit=3)
for record in items:
    print("item:", record.id, record.display_label.value)

props = await client.search.search_properties("instance", language="en", limit=3)
for record in props:
    print("prop:", record.id, record.display_label.value)
```

```text
item: Q42 Douglas Adams
item: Q28421831 Douglas Adams
item: Q61853920 Douglas H Adams
prop: P31 instance of
prop: P279 subclass of
prop: P4224 category contains
```

Both return `RestSearchResult` records with `id`, `display_label` (a `RestTerm`, `None` when no language serves a label), `description` (also a `RestTerm` or `None`), and `match`.

## Suggest entities and properties

The REST suggest routes answer the same result shape as the search routes and match aliases too:

```python
items = await client.search.suggest_items("einstein", language="en", limit=3)
print([(record.id, record.display_label.value) for record in items])

props = await client.search.suggest_properties("author", language="en", limit=3)
print([(record.id, record.display_label.value) for record in props])
```

```text
[('Q16834800', 'Einstein'), ('Q937', 'Albert Einstein'), ('Q901448', 'einstein')]
[('P50', 'author'), ('P676', 'lyricist'), ('P2093', 'author name string')]
```

Their query parameter is `q`; the alternative `search=` spelling answers 400 `parameter-validation-failed`, so the client sends `q`.
