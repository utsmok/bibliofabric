---
title: "Semantic Scholar upstream quirks"
---

# Upstream quirks

This page lists where the Semantic Scholar APIs behave differently from
their documentation. The references are the [Academic Graph API reference](https://api.semanticscholar.org/api-docs/graph),
the [product page](https://www.semanticscholar.org/product/api), and the
published OpenAPI documents of the graph, recommendations, and datasets
services. Where a quirk affects bibliofabric.semanticscholar, the
behavior of the client is noted.

## Rate limits and the anonymous pool

The published limits are 1000 requests per second shared among all
unauthenticated callers, and 1 request per second guaranteed for an API key
(the introductory tier). The shared pool is contended in practice. Keyless
requests can answer HTTP 429 at a steady 1 request per second and stay
lossy even at 3 to 5 seconds between requests, while other requests answer
200 at the same time. The 429s are not proportional to
pacing; the pool throttles unevenly.

bibliofabric.semanticscholar therefore defaults to 1 request per second with
concurrency 1, which works with and without a key. Even that pace still
collects 429s, because the pool is shared and often exhausted.

## An inactive key answers 403

The API answers HTTP 403 to a key that is no longer active, with the key
sent as the `x-api-key` header. bibliofabric.semanticscholar accepts any key and sends
it as the `x-api-key` header, so the setting needs no change once a new key
is issued.

## Key-gated fields answer 400, not 401

`GET /paper/{id}?fields=openAccessDoi` keyless answers HTTP 400 with
`{"error": "Unrecognized or unsupported fields: [openAccessDoi]"}`. The
same happens for `embedding`, and on the author routes for
`normalizedAffiliations` and `aliases`. The fields exist and are documented; they are only served to keys with the
right access. bibliofabric.semanticscholar models these fields and sends
them to the API.

## Paper ids

- Every documented prefix answers 200 keyless: a bare S2
  paper id, `DOI:`, `ARXIV:`, `PMID:`, `MAG:`, `ACL:`, and `CorpusId:`.
- `URL:` answers 429 keyless in practice, so its 200 shape is not
  confirmed.
  The client percent-encodes the whole id as one path segment, so callers
  pass the raw URL value; a pre-encoded value would be encoded twice.
  The route is implemented per the API docs.
- `PMCID:PMC4221854` answers 404 even though the same paper's
  `externalIds` lists that PubMedCentral id. `PubMedCentral:` fails the
  same way. bibliofabric.semanticscholar passes all id forms
  through unchanged; a form the API does not accept answers 404.
- Unknown ids answer HTTP 404 with `{"error": "Paper with id ... not
  found"}`, which the client maps to `NotFoundError`.

## Batch routes answer a bare array

`POST /paper/batch` and `POST /author/batch` answer a JSON array, not an
envelope. Unknown ids hold the position with `null`. bibliofabric.semanticscholar
reads the array and drops the null entries; `batch_get()` returns a dict keyed
by the requested id, so a caller never maps positions back to ids. A body that
is not an array raises `APIError` with the response attached. The `fields`
parameter is a single-value query parameter, not part of the POST body. Both
POSTs are reads and are sent with retries (`retry=True`).

Limits: 500 ids per paper batch call, 1000 ids per author batch call. The
client chunks automatically.

## Search paging

- `/paper/search` answers `{total, offset, next, data}` and caps
  `offset + limit` at 10,000, so one relevance query reaches at most
  10,000 records. The client checks the window itself and refuses a page
  whose `offset + page size` reaches 10,000 with `ConfigurationError`.
- `/paper/search/bulk` answers `{total, token, data}` and returns up to
  1000 records per call; the route takes no `limit` parameter.
  Continuation works. Pass the opaque `token` back and the next
  1000-record page comes with a fresh token. The last
  page answers `"token": null`, which ends `bulk_iterate()`. If the API
  answers the same token twice, `bulk_iterate()` raises `APIError`
  instead of looping.
- The relevance-search route is the hardest to reach without a key. It
  mostly answers 429; a request that gets through answers 200 with
  `{total, offset, next, data}`. The envelope matches the documentation.

## Field selection

`fields` is a comma-joined single-value query parameter on every graph
route, including the batch POSTs (where it goes into the query string).
Without `fields`, a paper answers with `paperId` only (plus `title` and
`year` on some routes). `citationStyles` and `textAvailability` are
documented as objects; the models keep them permissive because their inner
shape varies.

## Fields differ per endpoint, and the error is quiet

The same `fields` list is not valid everywhere. `/paper/search/bulk` and
both recommendation endpoints answer 400 to `tldr`, to
`embedding.specter_v2`, and to `textAvailability`. The author field `aliases`
was removed in May 2024 and answers 400. The 400 fires only when the query
matches something, so an endpoint can look clean while a miss returns
nothing (measured by the ALMa project, 2026-11-06). Request only the fields
an endpoint documents, and test a request with a known id.

The author resource refuses `aliases` in `select` with
`ConfigurationError` before it sends a request.

## Batch answers have a byte cap

`POST /paper/batch` caps three things: 500 ids, a 10 MB answer, and 9999
citations. A paper row that carries the 768-dimension `embedding.specter_v2`
vector is about 18,899 bytes (measured by the ALMa project on 2026-07-27),
so 500 such rows reach 9.4 MB. With the vector in `select`, ask for at most
400 ids a call.

A 400 whose message is `no valid paper ids given` means that every id of
the call is unknown. One known id among unknowns answers 200 with `null`
rows (checked 2026-11-30). Read that 400 as a miss of every id, not as one
bad id.

The client applies both facts. When `select` names `embedding.specter_v2`,
`batch_get()` sends at most 400 ids a call. When the route still refuses
a call for its size (HTTP 413, or a 400 whose message names the size
cap), `batch_get()` halves that chunk and asks again, down to single ids;
a single id that is still refused raises `APIError`. A 400 `no valid
paper ids given` yields no records for that chunk: `batch_get()` returns
nothing for those ids and notes it in the debug log.

## A 429 is congestion, and it sends no Retry-After

Keyed, and inside the documented one request a second, the API still
answered 429 to about a quarter of the calls, without a `Retry-After`
header (measured by the ALMa project on 2026-07-04 and 2026-12-01). A
longer pause lowers the number of answers, not the number of refusals.
After a 429, hold about three seconds between requests for half a minute.

The client retries a 429 with a jittered backoff that `max_retry_wait`
caps. It also holds the rate class of the request for the delay that the
retry is about to wait, so the concurrent requests of the client wait as
well instead of adding to the refusals. A `Retry-After` header, when the
API sends one, is honored as before and holds the class for that long.

## `search/match` and late indexing

`GET /paper/search/match` answers 404 for a miss and paces at about one
request a second. Its `matchScore` is not bounded to 1 (131.8 on an exact
title) and cannot be requested in `fields` (measured 2026-07-27). The index
runs weeks behind OpenAlex for new papers, and a DOI lookup can miss a paper
that OpenAlex knows (2026-12-01).

## Other routes

`GET /paper/{id}/citations` and `/references` answer `{data, next, offset}`, and `/references` also carries `citingPaperInfo`. The routes serve at most the most recent 10,000 citation and reference edges per paper (documented limit). Each record carries flat `contexts`; the published spec types the `contextsWithIntent` entries with a singular `context`, and the model keeps both fields.

`GET /paper/autocomplete` answers `{"matches": [...]}` with minimal records (`id`, `title`, `authorsYear`), not the `data` key the other routes use. The unwrapper reads both. `GET /paper/search/match` answers `{"data": [record]}` where the record is the paper itself with `matchScore` beside it. `GET /author/search` answers `{total, offset, next, data}`.

`GET /patent/{ucid}` answers 200 keyless. The detail record carries `claims` as one text and the party names (`assignees`, `applicants`, `inventors`) as lists of strings. `GET /patent/search` answers 200 keyless (about 191,000 results for `neural network`), and `GET /patent/outbound-citations/{paper_id}` answers `{total, offset, next, data}`; a paper that no patent cites answers HTTP 404, not an empty list, which the client raises as `NotFoundError`.

`GET /snippet/search` is documented with a 1000 max limit; keyless it answers 429, so the client wraps it but the payload shape comes from the spec only. The spec types `snippetOffset` as a `{"start", "end"}` object; the model accepts that shape and a `[start, end]` array.

The recommendations routes live on their own base URL (`/recommendations/v1`). `GET /papers/forpaper/{id}` and `POST /papers/` both answer 200 keyless with `{"recommendedPapers": [...]}`. A body without that key raises `APIError` with the response attached.

The datasets routes also have their own base URL (`/datasets/v1`). `GET /release` answers a plain array of release id strings, starting at `2022-05-10`, and `GET /release/latest` answers `{release_id, datasets: [...]}`. The old `/datasets/v1/datasets` route answers 404; it is gone. `GET /release/latest/dataset/abstracts` answers HTTP 401 keyless, so dataset file listings and diffs need an API key, and the framework raises
`AuthError` for the status. The client sends the requests anyway and reports
the API's error. A release list that is not a JSON array raises `APIError`.

## Model field names

The datasets service uses snake_case (`release_id`, `from_release`,
`update_files`), and the graph service documents camelCase
(`paperId`, `openAccessPdf`). The models use snake_case names everywhere
(`paper_id`, `open_access_pdf`) and also accept the API's camelCase wire
names on input; `select` and the `PaperSearchFilters` arguments follow the
same rule, with `select` taking the API's own names because they travel to
the API verbatim.
