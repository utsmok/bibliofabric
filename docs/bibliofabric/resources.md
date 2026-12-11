---
title: Resources
---

# Resources

`Resource[E]` is a generic client for one API endpoint. Declare the
endpoint path, the entity model, and the query dialect; override hook methods
where the API deviates from the defaults. Both `path=` and `dialect=` may also
be overridden per instance in the constructor.

```python
from pydantic import BaseModel

from bibliofabric import QueryDialect, Resource


class Work(BaseModel):
    title: str = ""


DIALECT = QueryDialect(page_size_param="per-page", max_page_size=100)


class Works(Resource[Work]):
    path = "works"
    model = Work
    dialect = DIALECT
```

## Operations

| Method | What it does |
|---|---|
| `get(id, *, select=None, params=None)` | Fetches one entity (`str` or `int` id); a 404 raises `NotFoundError`. The unwrapped item must contain at least one key the model declares (aliases count); a payload with none of them raises `ValidationError` with the request and response attached, because the route most likely serves a different shape than the caller expects. Models that declare no fields keep working. |
| `exists(id)` | Sends a `HEAD` request and returns `True` or `False` (on 404). |
| `search(filters, ..., on_error="raise", failures=None)` | Fetches one page and returns a `Page[E]` with `results`, `total`, `next_cursor`, `page`, and `meta`. Filters accept a pydantic model or a plain dict. Passing unsupported dialect parameters (`query`, `select`, `sort`, `cursor`, or `page`) or exceeding `dialect.max_offset` raises `ConfigurationError` before any request is sent. |
| `iterate(...)` | Yields entities across pages. It uses cursor paging when the dialect has a `cursor_param` or `cursor_header`, otherwise page or offset paging (or fetches once for unpaged dialects where `page_param` and `offset_param` are `None`). It stops at `limit`, on an empty page, when there is no next cursor, at the dialect's offset or window cap (with a `WARNING` log naming the cap and the records served), or when a page repeats the previous page's records, which means the API ignores the page parameter. An explicit `search(page=...)` beyond the cap still raises `ConfigurationError`. `on_page(page_number, next_cursor)` checkpoints progress; passing a saved cursor back via `cursor=` resumes a cursor-mode harvest. |
| `first(...)` | Returns the first matching entity (defaulting `page_size=1`), or `None`. On a dialect with `page_size_param=None`, the page is fetched at the API's natural size whatever `page_size` says. |
| `count()` | Reads the unwrapper total from a minimal page. |
| `batch_get(ids, field="id", select=None, batch_size=None, concurrency=None, on_error="raise", failures=None)` | Normalizes and deduplicates ids, fetches them in concurrent chunks (capped at `dialect.max_page_size`), and returns a dict keyed by normalized id. Missing ids are absent from the result. |

On the default `on_error="raise"` path, `search()`, `batch_get()`, and
`iterate()` bulk-validate each page or chunk with a lazily cached
`TypeAdapter(list[E])` per subclass, falling back to per-record validation only
when a record fails so that `ValidationError.raw` still attaches the offending
record. A record with none of the keys the model declares counts as a
validation failure too. It raises on the default path and lands in
`failures` with `on_error="skip"`.

An error the unwrapper raises from the parsed body (an `APIError` for a wrong
envelope, a `NotFoundError` for an error payload answered with HTTP 200)
carries the request and response of the call, because an unwrapper sees only
the body. A `Resource` subclass that reads the body itself gets the same
by unwrapping inside `with self._unwrap_context(response):`.


## Hooks

Override these methods on subclasses.

`_build_filter_params(filters)` changes the filter serialization; OpenAlex
joins filters into one `filter` parameter. The default serializes booleans
through the dialect's `bool_param_style` (`"true_false"` or `"one_zero"`).
`_format_sort(sort)` changes the
sort parameter shape; Crossref splits `sort` and `order`.
`_build_batch_params(field, values)` changes the batch OR syntax; OpenAlex and
OpenAIRE use pipe-separated values in one `filter` parameter, and Crossref
repeats keys like `doi:a,doi:b`.

`_fetch_batch_chunk(field, chunk, *, select=None)` is the chunk transport for
`batch_get`. Override it for `POST`-batch APIs (such as Semantic Scholar) or
path-encoded batch endpoints while keeping chunking, deduplication,
concurrency, validation, `on_error`/`failures`, and keying.

`_normalize_id(value)` returns the canonical identifier form; the default
strips whitespace. Override it when an API needs its ids in a canonical
shape, for example DOIs through `bibliofabric.ids.normalize_doi`.
`_record_keys(entity, field)` returns
the normalized keys an entity matches in `batch_get`. `_item_path(id)` builds
the single-entity path; the default URL-encodes the id.

`_default_params()` returns the query parameters sent with every list request
(`search()`, `iterate()`, `count()`, and each `batch_get` chunk), `{}` by
default. Filter parameters and caller-supplied `params=` take precedence, so
the hook is for API-wide requirements such as Europe PMC's `format=json`.

`_search_path(query)` returns the route for search, `iterate()`, `count()`,
and batch requests; the default returns `self.path`. Override it for APIs
that carry the query in the path (DOAJ's `/search/journals/{query}`). With
such an override, `query=` is accepted even when `dialect.query_param` is
`None`; without an override that combination raises `ConfigurationError`.
What the override does with `query=None` is the subclass's own choice. It can
map the call to a wildcard, or reject it by raising. `query` is `None` for
`count()` without a query and for batch chunks.

`params=` is the escape hatch for API extras (facets, `sample`, `seed`); typed
wrappers for those belong on resource subclasses.

## POST search bodies

Set `search_method = "POST"` on a subclass to send `search()`, `count()`,
`iterate()`, and `batch_get()` chunks as JSON bodies instead of query
strings. The body comes from `_build_search_body(query_params)`, which
receives exactly what a GET search would send as the query string and
returns the mapping unchanged by default, so the body mirrors the GET
parameters.

Override `_build_search_body` for APIs that nest or rename keys. NIH
RePORTER v2 wraps the filters in `criteria` and keeps the paging and sort
fields at the top level:

```python
from collections.abc import Mapping
from typing import Any

from bibliofabric import Resource


class ReporterProjects(Resource[Project]):
    search_method = "POST"

    def _build_search_body(self, query_params: Mapping[str, Any]) -> Any:
        body = dict(query_params)
        body["criteria"] = {
            key: body.pop(key)
            for key in ("term", "org_names", "fiscal_years")
            if key in body
        }
        return body
```

A POST search goes out as one JSON body with no query string, and the POST
carries `retry=True`, because a search only reads.

## Paging through Link headers

`search()` and cursor-mode `iterate()` read the next cursor through
`_next_cursor(response, body)`. When the dialect sets
`next_cursor_header`, the default reads that response header first and
falls back to the client unwrapper's `next_cursor` from the body.
Otherwise the default reads the body only. A resource whose API pages
through the RFC 5988
`Link` header overrides the hook and parses the header with
`parse_link_header`, exported from `bibliofabric`:

```python
import httpx

from bibliofabric import Resource, parse_link_header


class OriginSearch(Resource[Origin]):
    def _next_cursor(self, response: httpx.Response, body: Any) -> str | None:
        return parse_link_header(response.headers.get("link")).get("next")
```

Software Heritage answers
`Link: <https://archive.softwareheritage.org/api/1/origin/search/https/?page=2>; rel="next"`,
so `Page.next_cursor` holds that URL and the next call resumes from it. For
a route outside `search()`, walk it with `_walk_pages` and pass the header
URL back to your `fetch_page` as the cursor.

## SPARQL endpoints

The module `bibliofabric._async.sparql` (generated sync twin:
`bibliofabric._sync.sparql`) holds the shared sender for SPARQL endpoints.
`send_sparql(client, endpoint, query, *, method="GET", accept=None,
timeout=None, extra_params=None)` sends one request: the query travels as a
`query` parameter with GET or as a form body with POST (`retry=True`),
`accept` goes into the `Accept` header, and `extra_params` travel alongside
the query. A blank query or a method other than `GET` and `POST` raises
`ConfigurationError` before any request. `run_sparql(...)` takes the same
arguments and validates the SPARQL 1.1 JSON answer into a `SparqlResult`; a
body of another shape raises `ValidationError` with the request and
response attached. Import from the module path, like `_walk_pages`:

```python
from bibliofabric._async.sparql import run_sparql

result = await run_sparql(
    client,
    "https://query.wikidata.org/sparql",
    query,
    extra_params={"format": "json"},
)
for row in result.rows():
    print(row)
```

The result models live in `bibliofabric.sparql`. Wikidata's
`client.sparql` and the OpenCitations `sparql()` methods are built on these
two functions.

## Unsupported operations

`Resource` entry points that a route cannot serve should fail before
any HTTP call. Assign the `unsupported_operation` marker exported from
`bibliofabric` to the method on the subclass:

```python
from bibliofabric import Resource, unsupported_operation


class OrcidWorks(Resource):
    count = unsupported_operation("count")
```

Calling the method raises `ConfigurationError` naming the class and the
method. `batch_size = 0` disables `batch_get()` the same way.

## API reference

::: bibliofabric.Resource
