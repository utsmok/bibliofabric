---
title: "OpenAlex upstream quirks"
---

# Upstream quirks

Behavior of the live OpenAlex API that differs from its [OpenAPI spec](https://developers.openalex.org/api-reference/openapi.json) and documentation. Where a mismatch affects OpenAlex, the workaround is noted.

## The OpenAPI spec is stale; the live API is ground truth

Across all nine entity endpoints, the live API returns 50+ fields that the [spec](https://developers.openalex.org/api-reference/openapi.json) does not model, and models 3 fields that the live API does not return (`longest_name` and `parsed_longest_name` on authors, `content_url` on works).

Highlights per entity:

| Entity | Live fields missing from spec | Spec fields absent from live API |
|---|---|---|
| Works | `apc_list`, `apc_paid`, `concepts`, `content_urls`, `corresponding_author_ids`, `corresponding_institution_ids`, `countries_distinct_count`, `has_fulltext`, `institutions`, `institutions_distinct_count`, `is_xpac`, `locations_count` | `content_url` |
| Authors | `block_key`, `full_name`, `raw_author_names`, `topic_share`, `x_concepts` | `longest_name`, `parsed_longest_name` |
| Sources | `alternate_titles`, `apc_prices`, `country_code`, `first_publication_year`, `is_core`, `is_high_oa_rate`, `is_high_oa_rate_since_year`, `is_in_doaj_since_year`, `is_in_scielo`, `is_ojs`, `last_publication_year`, `oa_flip_year`, `oa_works_count`, `societies`, `topic_share`, `topics` | none |
| Institutions | `associated_institutions`, `international`, `is_super_system`, `repositories`, `roles`, `status`, `topic_share`, `topics`, `type_id` | none |
| Topics | `siblings` | none |
| Publishers | `homepage_url`, `image_thumbnail_url`, `image_url`, `roles`, `summary_stats` | none |
| Funders | `awards_count`, `roles`, `summary_stats` | `grants_count` |
| Awards | `institution_awarded`, `primary_topic`, `topics` | none |

Two spec errors are more than omissions:

- `content_url` in the spec is a nullable string; the live API returns `content_urls`, an object with `pdf` and `grobid_xml` keys. The spec has the wrong name and the wrong type. OpenAlex models `Work.content_urls` as an object.
- The funder spec still says `grants_count`; the live API returns `awards_count`. OpenAlex models `Funder.awards_count`.

OpenAlex's models use `extra="allow"` everywhere, so fields that are missing from the spec and from the models still survive parsing.

## The /links endpoint only answers queries that name a work

`/links` without `filter=origin:` or `filter=target:` returns
HTTP 400 ("Name a work ..."). `group_by` and `sample` are rejected even when
combined with the filter, and `/links/{id}` returns 404 ("OpenAlex ID format
not recognized") because link records carry no `id` field at all. The client
guards `search`/`count`/`iterate`/`first`/`collect` (they require an
`origin` or `target` filter) and raises `ConfigurationError` for
`get`/`exists`/`batch_get`/`group_by`/`iterate_group_by`/`sample` before any
request; `origin()` and `target()` are the intended reads.

## Documentation gaps

- `per_page` was documented as capped at 100 while 200 still worked. The August 2026 documentation update now documents 100 as the supported maximum; 200 is deprecated legacy behavior slated for removal. OpenAlex caps at 100.
- The `llms.txt` endpoint list omits `/awards`, although the endpoint serves ~14.7M records with full spec coverage.
- `institution_awarded` on awards is returned on every record but appears in neither the spec nor the docs pages.
- The awards filter table lists about 23 filters while the API accepts 38+. The undocumented ones include `institution_awarded.continent`, `.country_code`, `.id`, `.lineage`, `.ror`, `.type`; `lead_investigator.affiliation.country`, `.affiliation.name`, `.family_name`, `.given_name`, `.orcid`; and `primary_topic.domain.id`, `.field.id`, `.id`, `.subfield.id` (and the same `topics.*` set). Send an invalid filter and read the 400 body to get the full list; `AwardsFilters` covers them.

## Live behaviors worth knowing

- `institution_awarded` is always a list, sometimes empty, despite the singular name. Each element has `id`, `display_name`, `ror`, `country_code`, `type`, `lineage`.
- `funded_outputs` on awards returns raw OpenAlex work URLs as strings, while sibling relationships such as `funder` return structured objects.
- Source `ids` no longer include a `fatcat` key. The removal was undocumented.
- Filter names and entity field names often differ (`best_oa_location` field vs `best_open_version` filter; `open_access.is_oa` field vs top-level `is_oa` filter). The filter models encode the filter names, not the field names.
- The polite pool is gone. Since February 2026 OpenAlex ignores `mailto` and meters unkeyed traffic at $0.10/day per IP. See [errors, retries, and rate limits](#errors-retries-and-rate-limits).
- The API has no version in its base URL and no changelog; breaking changes (field renames, removals) happen silently. Trust the live API over any static schema.

### Part-of link type rename, live since 7 December 2026

OpenAlex renamed the part-of link types on 7 December 2026: `volume` and `part` became `subwork` and `component`, and works linked only as `component` or `data-series` left the default view and stopped counting toward the `works_count` and `cited_by_count` of authors, institutions, and sources ([the announcement](https://help.openalex.org/api/deprecations/#part-of-link-types-subwork-component-and-data-series)). The rename is live: `parent_works.link_type:subwork` matched 31.3 million works on 2026-12-19.

A filter on an unknown link-type value still answers HTTP 200 with zero results instead of an error. Checked 2026-12-19: `parent_works.link_type:part_of`, a value the API has never defined, returns count 0 silently.

probe: openalex.parent-works-subwork

## The content API is not in the spec

OpenAlex sells PDFs of paywalled works through `content.openalex.org`, which the OpenAPI spec does not describe. The endpoints behave as follows (fetchpdf checked them live on 2026-12-05; the list call again on 2026-12-28):

- `GET /works?filter=doi:a|b|c&select=id,doi,type,has_content,primary_location` answers up to 100 DOIs in one list call and costs the same as any list request. `has_content.pdf` says whether OpenAlex holds a PDF, and `primary_location.source.display_name` names the journal. A DOI that contains `|` or `,` cannot be asked for this way.
- `GET content.openalex.org/works/{W-id}.pdf?api_key=KEY` is the download. It takes an OpenAlex work id, not a DOI, and reads the key from the query string only. A 4xx or 5xx costs nothing. A 429 whose body says `reason: "daily_budget"` means the key has nothing left to spend that day.
- `GET /rate-limit?api_key=KEY` is free and reports the price of one download as `endpoint_costs_usd.content`.

`client.works.paid_pdf_availability()` and `client.works.buy_content_pdf()` wrap the two content endpoints; [works](usage/works.md#check-which-dois-openalex-sells-a-pdf-for) shows both.

## Errors, retries, and rate limits

Every error inherits from `BibliofabricError`, and carries the failed `httpx.Request` and, when available, the `httpx.Response`.

```
BibliofabricError
├── APIError                     # any other 4xx/5xx; body holds the parsed JSON
│   ├── NotFoundError            # 404
│   └── RateLimitError           # 429
├── AuthError                    # 401 and 403
├── NetworkError                 # DNS, connection refused, reset
├── TimeoutError                 # also a builtin TimeoutError
├── ConfigurationError           # bad input caught client-side
├── QuotaExhaustedError          # a quota gate gave up waiting for budget
└── ValidationError              # a record failed model validation
```

Catch specific types where you can react, and `BibliofabricError` as a last resort. Import every exception from the package root:

```python
from bibliofabric import NotFoundError, RateLimitError
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
try:
    work = await client.works.get("W0000000000")
except NotFoundError:
    ...
except RateLimitError as e:
    print(e.body)  # parsed JSON error payload, or None
```

Error strings redact credential query parameters, so printing them never leaks your key.

### Client-side guards

Some mistakes fail before any request is sent, with a `ConfigurationError`:

- More than 100 pipe-joined values in one filter.
- Basic paging past OpenAlex's 10,000-result ceiling (`page * per_page > 10,000`), combining `page` with `cursor`, `page < 1`, or `page_size <= 0`.
- A `corpus` value outside `core`/`expansion`/`all` on `works.search()`.
- A `sample()` size outside 1 to 10,000.
- An unknown `search_scoped()` scope, `autocomplete()` entity type, or `auth_scheme`.

A record that fails model validation raises `ValidationError` with the raw payload (`raw`), the pydantic error (`error`), and the model name (`model_name`). In `search()`, `batch_get()`, `iterate()`, and `collect()`, pass `on_error="skip"` to drop bad records and collect them in a `failures` list instead.

### Retries

The client retries 429, 500, 502, 503, and 504 responses plus network errors and timeouts. A `Retry-After` header is honored when present; otherwise it waits with jittered exponential backoff, capped at `OPENALEX_MAX_RETRY_WAIT` (default 60 seconds). The number of attempts is `OPENALEX_MAX_RETRIES` (default 3).

One OpenAlex-specific veto applies: a 429 whose body carries `reason: "daily_budget"` is not retried, because it cannot succeed before the UTC midnight reset and retrying would only burn budget.

### Rate limits and budgets

OpenAlex meters requests in dollars per day, not requests per day. The polite pool is gone, and OpenAlex ignores `mailto`.

| Access | Daily budget | Cursor paging |
|---|---|---|
| No key | $0.10/day per IP | First page only |
| Free key | $1/day | Full cursor paging |

Costs differ by request type. Plain list requests are cheapest, free-text search costs about 10 times more, and semantic search has its own per-second cap of 1 request. Content downloads cost the most.

Check your remaining budget for free:

```python
status = await client.rate_limit()
print(status.rate_limit.daily_remaining_usd)
```

`rate_limit()` reads the key from settings and never stores the echoed key value. Every HTTP response also updates `client.last_rate_limit_headers` with any `x-ratelimit-*` headers returned by OpenAlex.

#### Credit and cost headers

Every response tells you what the request cost and what is left of the daily budget. `client.last_rate_limit_headers` holds these headers from the most recent response, with lower-case names and string values. OpenAlex sends the following headers:

| Header | Meaning | Example |
|---|---|---|
| `x-ratelimit-credits-used` | Credits the request used. A single-record lookup by id uses 0, and a list request uses 1. | `1` |
| `x-ratelimit-cost-usd` | Cost of the request in US dollars. | `0.0001` |
| `x-ratelimit-limit` | Daily budget in credits. | `10000` |
| `x-ratelimit-remaining` | Credits left today. | `9999` |
| `x-ratelimit-limit-usd` | Daily budget in US dollars. | `1` |
| `x-ratelimit-remaining-usd` | Dollars left today. | `0.9999` |
| `x-ratelimit-prepaid-remaining-usd` | Prepaid balance in US dollars. | `0` |
| `x-ratelimit-onetime-remaining` | Remaining one-time credits. | `0` |
| `x-ratelimit-reset` | Seconds until the budget resets at UTC midnight. | `77578` |

OpenAlex also lists `X-RateLimit-Credits-Required` and `X-RateLimit-Cost-Required-USD` in `Access-Control-Expose-Headers`. They are absent from successful responses; the names suggest that they report the price of a request that the budget cannot cover.

Read the cost of each request after it returns:

```python
page = await client.works.search({"publication_year": 2024})
headers = client.last_rate_limit_headers
print(headers.get("x-ratelimit-cost-usd"), headers.get("x-ratelimit-remaining-usd"))
```

The headers describe the last response only. Under concurrent requests, read them right after the call you want to measure, or call `rate_limit()` for the authoritative daily totals.

### Client-side pacing

The client spaces requests at a default of 10 per second with at most 5 concurrent requests, and caps `search.semantic` requests at 1 per second through the `"semantic"` rate class. Change these with `OPENALEX_MAX_REQUESTS_PER_SECOND`, `OPENALEX_MAX_CONCURRENCY`, and `OPENALEX_RATE_LIMITS`.

The client also watches the quota headers of every response (`x-ratelimit-remaining` and `x-ratelimit-reset`). The remaining count is credits, not requests, so the client sets no request window cap; but when a response reports no credits left, the core quota hook holds the client until the reset the headers report (seconds to UTC midnight, so `quota_reset_epoch` is `False` here). `OPENALEX_QUOTA_EXCEEDED=raise` refuses to wait and raises `QuotaExhaustedError`; `OPENALEX_MAX_QUOTA_WAIT` (default 3600 seconds) bounds the wait. The daily-budget 429 veto above stays in place: it stops retries of a 429 that already happened, while the header hook stops the next request before it is sent.

### Keyless 401s

The most common 401 is cursor paging without a key. OpenAlex replaces the opaque upstream body with an `AuthError` that names the fix. Get a free key and set `OPENALEX_API_KEY`, or pass `api_key=` to `OpenAlexClient`. A keyed client keeps the upstream message. A keyless client that iterates past its first page gets this message:

```text
OpenAlex rejected this request with 401. Keyless access cannot use cursor paging past the
first page and shares a small daily budget per IP address. Get a free API key at
https://openalex.org/settings/api and set OPENALE...
```

The text is trimmed here; the raised exception carries the full sentence with the environment variable name.

## Credit classes of the keyed plans

Since February 2026 a key is required, and `mailto` is ignored: the polite
pool closed on 2026-02-13. A free key holds 10,000 credits a day, reset at
00:00 UTC. Requests cost by class. A singleton `GET /works/W...` costs
nothing and is not limited. A list or filter call costs 1 credit
($0.0001), a `search=` call costs 10 ($0.001), and a content PDF costs 100
($0.01). The keyed limit is 30 requests a second (read by the ALMa project
on 2026-11-29). This client defaults to 10 requests a second and a
concurrency of 5.

A key travels in the `Authorization: Bearer` header more safely than in the
`api_key` query parameter, which appears in every logged URL. A batch that
answers 400 or 414 holds one bad id: split it to find the id. The
`libguides` work type was removed on 2026-11-07, and an unknown type in a
filter is an error.

A cursor walk (`iterate()`, `collect()`) ends on an empty page as well as
on a null `next_cursor`; the paging stops on either. The live API showed
no empty page before the end on 2026-12-29: five 200-row pages of a
4,009-work filter all carried rows, and a last page that was full (19 of
19 rows) already answered `next_cursor: null`, so the walk ended there.
An empty page with a cursor in the middle was not observed and could not
be built. A walk that ends early gives no warning, so compare the rows
collected with `count()` when a harvest looks short.
