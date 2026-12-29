---
title: "CORE upstream quirks"
---

# Upstream quirks

Behavior of the CORE API v3 that shapes how the client works, with the
[published OpenAPI document](https://api.core.ac.uk/swagger/v3.json) and the
[API documentation](https://api.core.ac.uk/docs/v3) as the references. No
live check ran while building the client, so most entries here come from the
published document, recorded production payloads indexed by search engines,
and third-party API reviews; treat those as unverified. On 28 December 2026
one live check ran against the search route, with a key and without one; the
last two sections record what it showed.

## Two field spellings are in circulation

The published OpenAPI document declares snake_case fields
(`total_hits`, `search_id`, `year_published`), while recorded production
responses answer camelCase (`totalHits`, `yearPublished`) with camelCase
envelope keys. The models accept both spellings for every field, and the
search unwrapper reads the total under both names.

## Record fields changed shape between API generations

The document types `authors` as an array of strings, but recorded
production responses carry `{"name": ...}` objects; the document types
`links` as an array of strings, while reviews of the live API describe
objects with `type` and `url`. The models wrap scalar elements into the
object shape before validation, so both element shapes read. Date fields
come back as empty strings when a date is missing, which the models map to
`None`.

## Search pages by offset and caps at 10,000

The search routes take `q`, `limit`, and `offset`. CORE documents a
10,000-result ceiling for the simple search; the documentation's own advice
for larger walks is its harvest notebooks, not the search route. The
published document's GET search path carries a trailing slash
(`/v3/search/works/`), the POST path none, and the client mirrors both.
Recorded production responses answer the same search without the trailing
slash.

## The scroll pagination has no published contract

Older CORE API documentation and the official notebooks describe a scroll
search (`scroll=true` with a `scrollId`), but the current published
document defines no `scroll` or `scrollId` parameter, and the search
response carries a `search_id` instead. bibliofabric.core does not expose
scroll paging; it pages by offset.

## Search requires a query

There is no unfiltered listing route: every search, count, and iteration
needs a `q` value, and the client raises `ConfigurationError` without one.
Field scoping lives in the query language (`title:"..."`,
`yearPublished>2018`, `_exists_:fullText`), not in filter parameters.

## Stats counts arrive as strings

The journal and data provider stats document their counts as strings
(`"countMetadata": "300000"`). The stats models keep `str | int`, so
callers see the value as delivered.

## Full text is credential-gated

The document's token table gives unauthenticated users 100 tokens per day
and 10 requests per minute, and full text fields answer keyless requests
with a "Not available for public API users" placeholder. A key raises the
quota; it does not change the response schema.

## The batch routes do not exist

CORE v3 has no batch retrieval route. The resources disable `batch_get`,
so a call raises `ConfigurationError` instead of guessing a query-language
workaround.

## The rate limit is a budget in the response headers

Every response carries three headers. The names were confirmed live on 28 December 2026:

| Header | Meaning | Example |
|---|---|---|
| `x-ratelimit-limit` | Requests the current window allows. The value follows the plan: `10` on the checked key and on keyless access, and `500` per day on the plan fetchpdf used. | `10` |
| `x-ratelimit-remaining` | Requests left in the window. | `9` |
| `x-ratelimit-retry-after` | When the window resets, as an ISO datetime with a `+0000` offset. On a 429 it lies in the future. | `2026-12-28T23:28:31+0000` |

A 429 means the budget is spent, not that you asked too fast. The refused request already counted, and a keyless 429 answers with an empty `text/html` body. Pacing cannot prevent it, and retrying only spends another request.

The client acts on that. It never retries a 429, so `RateLimitError` raises at once. It copies the headers of the latest response into `client.last_rate_limit_headers`. When a response reports `x-ratelimit-remaining: 0`, the client holds its next request until `x-ratelimit-retry-after`. `CORE_QUOTA_EXCEEDED=raise` turns the hold into `QuotaExhaustedError`, and `CORE_MAX_QUOTA_WAIT` (default 3600 seconds) bounds it, so a reset further away raises the same error instead of a long sleep.

Sources: fetchpdf `fetchpdf.py` (`_core_quota_note_headers` and `try_core_fallback`, which read `x-ratelimit-limit: 500` as a daily budget on its author's plan) and the live check of 28 December 2026.

## A DOI search hit can be a different document

`q=doi:"10.1111/psyp.14329"` returned two records on 28 December 2026: the paper ("Visuospatial attention revamps cortical processing of sound amid audiovisual uncertainty") and a Spanish grant report by the same authors ("Informe final del proyecto: Codificación predictiva en el efecto de fiesta de coctel"). CORE files reports and theses under the DOI of the paper they belong to, and both records carried a `downloadUrl`. fetchpdf met the same pair in September 2026.

Compare the `title` of each hit with the title you expect before you trust its `downloadUrl`. Lowercase both, collapse whitespace, and accept one title containing the other, because a report often carries the paper's title with a subtitle added or removed. Fall back to a similarity ratio of 0.93 for spelling variants. A hit without a title gives you nothing to compare, so check the first page of the downloaded file instead.
