---
title: Paging
---

# Paging

Paging behavior is declared once per API in a frozen `QueryDialect` and shared
by all resource clients of that API (or overridden per instance via
`Resource(..., dialect=...)`).

```python
from bibliofabric import QueryDialect

DIALECT = QueryDialect(
    page_size_param="per_page",  # None for unpaged APIs (e.g. OpenCitations)
    max_page_size=200,
    min_page_size=1,  # smaller requested page sizes clamp up to this floor
    default_page_size=25,
    page_param="page",  # None when the API has no page numbers
    page_start=1,  # 0 for OpenAIRE links and Scholix
    offset_param=None,  # "offset" for Crossref; replaces page_param
    max_offset=None,  # optional cap enforced on page/offset paging
    window_cap=None,  # records-served cap: offset + page_size must stay within it
    cursor_param=None,  # "cursor" enables cursor paging
    cursor_start="*",
    cursor_header=None,  # "X-Cursor" sends the cursor as a request header
    next_cursor_header=None,  # response header that carries the next cursor
    sort_param="sort",
    query_param=None,  # free-text search parameter
    select_param=None,  # field selection parameter
    iterate_page_size=100,  # page size iterate() uses when the caller passes none; falls back to default_page_size
    count_page_size=0,  # page size count() requests; 0 for APIs that return totals with zero rows
    bool_param_style="true_false",  # "one_zero" for APIs that read booleans as 1/0
)
```

`iterate()` uses cursor paging when `cursor_param` or `cursor_header` is set;
otherwise it walks page numbers (`page_param`) or offsets (`offset_param`,
where page N becomes `offset=(N - page_start) * page_size`). When `page_param`,
`offset_param`, `cursor_param`, and `cursor_header` are all `None`,
`iterate()` fetches once and stops.

Passing `query`, `select`, `sort`, `cursor`, or `page` when the corresponding
dialect support is `None`, or exceeding `max_offset` (or the `window_cap`,
when set) in page/offset mode, raises `ConfigurationError` before sending any
request.

`iterate()` never raises at the cap: when the next page would pass
`max_offset` or `window_cap`, it stops cleanly and logs a `WARNING` naming the
cap and the records served. It also stops with a `WARNING` when a page returns
the same records as the previous page, because that means the API ignores the
page or offset parameter and the walk would never end.

Page sizes clamp into the accepted window: values above `max_page_size`
clamp down and values below `min_page_size` clamp up, in `search()`,
`iterate()`, and `first()`. Validation rejects a dialect whose
`default_page_size`, `iterate_page_size`, or nonzero `count_page_size`
falls outside the window.

With `cursor_header`, the cursor travels in that request header instead of a
query parameter or body key, and the request carries no page or offset.
With `next_cursor_header`, `Page.next_cursor` and `iterate()` read the next
cursor from that response header, falling back to the body when the header
is absent, so walks end when the API stops sending it.

Filter booleans serialize into query parameters as `"true"`/`"false"` by
default; `bool_param_style="one_zero"` switches them to `"1"`/`"0"`. String
values keep their spelling either way.

`search()` returns a generic `Page[E]`:

| Field | Meaning |
|---|---|
| `results` | Validated entities |
| `total` | Total matches, or None when the API does not report it |
| `next_cursor` | Cursor for the next page, or None |
| `page` | The requested page number |
| `meta` | The raw envelope minus the results (facets, group-by) |

A page whose envelope key is missing or not a list raises `APIError`
instead of reading as an empty page, and `iterate()` stops with that
error rather than ending silently; see
[Errors, retries, and limits](errors.md). An empty list in a present
envelope key is a legitimate last page and ends the walk normally.

## Parsing Link headers

`parse_link_header(value)` reads an RFC 5988 `Link` header into a dict that
maps each `rel` token to its URL. Every space-separated token of an entry's
`rel` parameter maps to the entry's URL, and the first entry for a repeated
token wins. `None` or an unparsable value returns `{}`:

```python
from bibliofabric import parse_link_header

parse_link_header(
    '<https://archive.softwareheritage.org/api/1/origin/search/https/?page=2>; rel="next"'
)
# {"next": "https://archive.softwareheritage.org/api/1/origin/search/https/?page=2"}
```

Pair it with the `_next_cursor(response, body)` hook on `Resource` for APIs
that page through the header instead of the body; see
[Resources](resources.md).

## API reference

::: bibliofabric.paging
