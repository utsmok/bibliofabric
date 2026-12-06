---
title: "OpenAlex: Links"
---

# Links

`client.links` talks to the `/links` endpoint and returns `Link` models for typed one-hop edges between works, each labeled with a link-type URL such as `https://openalex.org/link-types/citation`. OpenAlex renamed these edges from "relationships" on 2026-11-14 and stops serving the old name on 2026-12-07; the models accept either field name until then and map old `/relationships/` ids to `/link-types/`. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
references = await client.links.origin("W2741809807", limit=2)
citations = await client.links.target("W2741809807", limit=2)
print([(edge.origin, edge.target) for edge in references])
print([(edge.origin, edge.target) for edge in citations])
```

```text
[('https://openalex.org/W2741809807', 'https://openalex.org/W1989318653'), ('https://openalex.org/W2741809807', 'https://openalex.org/W2016860460')]
[('https://openalex.org/W2608989550', 'https://openalex.org/W2741809807'), ('https://openalex.org/W2914357003', 'https://openalex.org/W2741809807')]
```

## Walk one direction of the graph

`origin()` sends `filter=origin:<id>` and returns the edges leaving the work, that is, its references. `target()` sends `filter=target:<id>` and returns the edges pointing at the work, that is, its citations. Both cursor-page up to `limit` edges (default 100), and both accept bare `W...` ids and full URLs. Each `Link` exposes `origin`, `target`, and `link_type`. A list request costs one credit.

`link_type=` keeps one kind of edge. From 7 December 2026 the values are `citation`, `subwork`, `component`, `data-series`, and `review`; until then `volume` and `part` are the part-of values. A full link-type URL is shortened to the value form:

```python
reviews = await client.links.target("W2741809807", limit=10, link_type="review")
```

OpenAlex announced that from 7 December 2026 `volume` and `part` become `subwork` and `component` ([the announcement](https://help.openalex.org/api/deprecations/#part-of-link-types-subwork-component-and-data-series)). Until then `volume` and `part` are the valid part-of values, and a `subwork` or `component` filter answers 200 with zero results. From the change, OpenAlex reads a `volume` filter as `subwork` until March 2027; a `part` filter errors from that date, so split it into `subwork` or `component`.

For plain works lists without the typed edges, `client.works.citing()` and `client.works.referenced()` ([works](works.md#follow-the-citation-graph)) are the cheaper helpers. For raw queries beyond the two helpers, use `client.links.search({"origin": "W..."})` or `client.links.iterate(...)`. OpenAlex rejects `/links` requests that do not name a work, so `search()`, `count()`, `first()`, `collect()`, and `iterate()` raise `ConfigurationError` when the filters carry neither `origin` nor `target`. The route has no by-id form and its records carry no `id`, so `get()`, `exists()`, `batch_get()`, `group_by()`, `iterate_group_by()`, and `sample()` always raise `ConfigurationError`; use `origin()` or `target()` instead.
