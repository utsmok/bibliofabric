# Resources

`ResourceClient[E]` is a generic client for one API endpoint. Declare the
endpoint path, the entity model, and the query dialect; override hook methods
where the API deviates from the defaults. Both `path=` and `dialect=` may also
be overridden per instance in the constructor.

```python
from pydantic import BaseModel

from bibliofabric import QueryDialect, ResourceClient


class Work(BaseModel):
    title: str = ""


DIALECT = QueryDialect(page_size_param="per-page", max_page_size=100)


class Works(ResourceClient[Work]):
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
| `iterate(...)` | Yields entities across pages. It uses cursor paging when the dialect has a `cursor_param`, otherwise page or offset paging (or fetches once for unpaged dialects where `page_param` and `offset_param` are `None`). It stops at `limit`, on an empty page, or when there is no next cursor. `on_page(page_number, next_cursor)` checkpoints progress; passing a saved cursor back via `cursor=` resumes a cursor-mode harvest. |
| `first(...)` | Returns the first matching entity (defaulting `page_size=1`), or `None`. |
| `count()` | Reads the unwrapper total from a minimal page. |
| `batch_get(ids, field="id", select=None, batch_size=None, concurrency=4, on_error="raise", failures=None)` | Normalizes and deduplicates ids, fetches them in concurrent chunks (capped at `dialect.max_page_size`), and returns a dict keyed by normalized id. Missing ids are absent from the result. |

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
the body. A `ResourceClient` subclass that reads the body itself gets the same
by unwrapping inside `with self._unwrap_context(response):`.


## Hooks

Override these methods on subclasses.

`build_filter_params(filters)` changes the filter serialization; OpenAlex
joins filters into one `filter` parameter. `format_sort(sort)` changes the
sort parameter shape; Crossref splits `sort` and `order`.
`build_batch_params(field, values)` changes the batch OR syntax; OpenAlex and
OpenAIRE use pipe-separated values in one `filter` parameter, and Crossref
repeats keys like `doi:a,doi:b`.

`_fetch_batch_chunk(field, chunk, *, select=None)` is the chunk transport for
`batch_get`. Override it for `POST`-batch APIs (such as Semantic Scholar) or
path-encoded batch endpoints while keeping chunking, deduplication,
concurrency, validation, `on_error`/`failures`, and keying.

`normalize_id(value)` returns the canonical identifier form; the DOI default
uses `bibliofabric.ids.normalize_doi`. `record_keys(entity, field)` returns
the normalized keys an entity matches in `batch_get`. `item_path(id)` builds
the single-entity path; the default URL-encodes the id.

`default_params()` returns the query parameters sent with every list request
(`search()`, `iterate()`, `count()`, and each `batch_get` chunk), `{}` by
default. Filter parameters and caller-supplied `params=` take precedence, so
the hook is for API-wide requirements such as Europe PMC's `format=json`.

`search_path(query)` returns the route for search, `iterate()`, `count()`,
and batch requests; the default returns `self.path`. Override it for APIs
that carry the query in the path (DOAJ's `/search/journals/{query}`). With
such an override, `query=` is accepted even when `dialect.query_param` is
`None`; without an override that combination raises `ConfigurationError`.
What the override does with `query=None` is the subclass's own choice. It can
map the call to a wildcard, or reject it by raising. `query` is `None` for
`count()` without a query and for batch chunks.

`params=` is the escape hatch for API extras (facets, `sample`, `seed`); typed
wrappers for those belong on resource subclasses.

## Unsupported operations

`ResourceClient` entry points that a route cannot serve should fail before
any HTTP call. Assign the `unsupported_operation` marker exported from
`bibliofabric` to the method on the subclass:

```python
from bibliofabric import ResourceClient, unsupported_operation


class OrcidWorks(ResourceClient):
    count = unsupported_operation("count")
```

Calling the method raises `ConfigurationError` naming the class and the
method. `batch_size = 0` disables `batch_get()` the same way.

## API reference

::: bibliofabric._async.resources
    options:
      show_root_heading: true
