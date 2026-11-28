# Data citations (beta)

`client.data_citations` covers the Crossref Data Citations API at `https://api.crossref.org/beta/datacitations`. Each record links a citing work (`subject`) to a cited dataset, software, or other work (`object`) with a relation type such as `references`. Crossref marks the route as beta: its contents and output format may change.

```python
page = await client.data_citations.search(
    object_id="10.3886/ICPSR01132.v1", page_size=20
)
page.total  # 57 on 2026-11-28
citation = page.results[0]
citation.subject.id  # DOI of the citing work
citation.subject.member  # Crossref member of the citing work
citation.object.type  # "dataset"
citation.relation  # "references"
citation.timestamp  # when Crossref added the relationship
```

## Filters

Every filter is optional, and the filters combine with AND.

| Argument | Query parameter | Matches |
|---|---|---|
| `subject_id` | `subject-id` | DOI of the citing work |
| `object_id` | `object-id` | DOI of the cited object |
| `member_id` | `member-id` | Crossref member ID of the citing work |
| `relation` | `relation` | Relation type, for example `references` |
| `from_created_date` | `from-created-date` | Added on or after this date or time |
| `until_created_date` | `until-created-date` | Added on or before this date or time |

The DOI filters accept a bare DOI or a `https://doi.org/` URL and send the DOI in lower case. The date filters take `2025`, `2025-01`, `2025-01-01`, `2025-01-01T12`, or `2025-01-01T12:00`.

## Paging

The route pages by a 0-based page number. `search()` takes `page_size=` (1 to 1000, default 20 on the route) and `page=`, and `page.next_cursor` holds the next page number as a string, or `None` after the last page. `count()` reads the total with one 1-row request and returns `0` when the envelope carries no total.

`iterate()` follows the pages with 1000 rows each and repeats every filter on each page. It checks its arguments before the first request (`page_size` within the route cap, non-negative `limit`, `on_error` in `{"raise", "skip"}`), accepts `limit=` to bound the yield count, and takes `cursor=` to resume at a page number (`page.next_cursor` holds it as a string, an int works too). Records that fail validation raise `ValidationError`, or are skipped and recorded in `failures` with `on_error="skip"`. `on_page(page_number, next_page)` runs after every fetched page and may be an async function. Iteration stops on an empty page and when `next-page` is missing or fails to advance past the current page, which guards against a beta-route paging loop. `collect()` gathers the results into a list, and `first()` returns the first match or `None` (it requests one row).

```python
async for citation in client.data_citations.iterate(
    member_id=78, from_created_date="2026-11"
):
    ...

await client.data_citations.count(relation="references")
```

## Errors

Crossref marks the route as beta, so its envelope can be malformed. A response without a `message` object, or a `total-results` / `next-page` value that is neither an integer nor a digit string, raises `APIError` with the request and response attached instead of silently coercing the value. Records that fail model validation raise `ValidationError` with the same context.

## Rate limits

The route runs in its own Crossref pool. On 2026-11-28 it answered `x-api-pool: datacitations`, `x-rate-limit: 3`, and `x-concurrency-limit: 3` with and without `mailto`. The client sends these requests in the `datacitations` rate class at 3 requests per second for every credential type; change it through `STAVROPHORA_RATE_LIMITS`. The singular `x-rate-limit` header is captured into `client.last_rate_limit_headers` like the other pool headers.
