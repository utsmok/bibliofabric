---
title: "OpenAlex: OQL and OQO"
---

# OQL and OQO

OpenAlex accepts queries in two forms besides the filter syntax the typed resources use: OQL, a plain-English query language, and OQO, the JSON query object behind it. The client has one method per direction: `query_oql()` and `query_oqo()` run a query, `translate_oql()` and `translate_oqo()` translate one. All four sit on api.openalex.org and spend the same daily budget as a list call. Each returns the raw JSON answer as a dict, not a Pydantic model, so you read `meta` and `results` fields directly.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

## Run an OQL query

`query_oql()` posts the plain-English statement and returns the answer envelope:

```python
answer = await client.query_oql("get works from 2020", page_size=3)
print(answer["meta"]["count"], len(answer["results"]))
print(answer["meta"]["x_query"]["oqo"])
```

```text
10705465 3
{'get_rows': 'works', 'filter_rows': [{'column_id': 'publication_year', 'value': 2020}]}
```

`meta.count` and `results` work like on any list call. `meta.x_query` carries every form the server derived from the statement: the OQL string, the OQO object, the sort order, and the equivalent regular query in `x_query.url`.

## Translate an OQL string

`translate_oql()` validates the statement and returns its translations without running the query:

```python
translation = await client.translate_oql("get works from 2020")
print(translation["oxurl"])
print(list(translation["oql_render_v2"]))
```

```text
/works?filter=publication_year:2020
['version', 'entity', 'corpus_phrase', 'where_keyword', 'where', 'directives', 'lines']
```

`oxurl` is the path of the equivalent regular endpoint query, so a statement is also a way to discover the filter string for it. `oql_render_v2` is the full parse.

## Run an OQO object

`query_oqo()` runs the JSON object, either one you wrote or one the server produced. A statement's OQO lives at `meta.x_query.oqo` of its answer, and running it returns the same corpus:

```python
oqo = {
    "get_rows": "works",
    "filter_rows": [{"column_id": "publication_year", "value": 2020}],
}
answer = await client.query_oqo(oqo, page_size=2)
print(answer["meta"]["count"], len(answer["results"]))
```

```text
10705465 2
```

`translate_oqo()` sends an OQO object to `GET /query/oqo/{json}` and returns the OQL string and parse for it. A server answer that rejects an OQO object surfaces as `APIError` with the validation errors in the body, for example `Could not parse OQO` when the object is not a query.

## When to use which

Use the typed resources (`client.works.search()` and friends) for queries your code composes; they validate filters, page with cursors, and return models. Use `query_oql()` to drive the natural-language search the OpenAlex website offers, and `translate_oql()` to check which filter string a statement maps to. Because the answers are raw dicts, pin the fields you read to the live schema rather than to the models.
