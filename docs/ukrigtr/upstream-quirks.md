---
title: "Gateway to Research upstream quirks"
---

# Upstream quirks

Observed behavior of the live GTR-2 API that its documentation does not spell out, or contradicts.

## Paging

- The page size `s` must be between 10 and 100. A smaller or larger value answers HTTP 400 with `{"text": "Invalid request: Page size cannot be less than 10"}`. The client defaults to 20 (the upstream default) and clamps requested sizes into the window through the dialect (`min_page_size` 10, `max_page_size` 100); `count()` requests 10, the smallest legal page.
- A page number beyond the last page answers HTTP 404, not an empty page. A far larger page number (99,999) answers HTTP 500 with an error reference instead.
- The envelope reports `page`, `size`, `totalPages`, and `totalSize`; `links` and `ext` are present but null in every observed response.
- There is no cursor paging; iteration walks page numbers.

## Search

- Unknown query parameters are ignored, not rejected: `&zzz=1` answers a normal page (checked 2026-12-06). A bad value for the typed `f` restriction is the exception: `f=pro.x` answers zero results instead of passing through unfiltered. There is no server-side validation to discover filters from, so the only documented filters are `q`, `f` (field restriction), `sf`, and `so`.
- The `f` field restriction takes one field code per repeated parameter (`f=pro.t&f=pro.a`). The client does not type it; pass `params={"f": ["pro.t"]}` to use it.
- `sf` (sort field) and `so` (`A` or `D`) are two separate parameters; the client splits `sort="pro.sd desc"` into them.
- The `id` query parameter is absent from `/configs` and upstream ignores it: a request with `id=<uuid>` returns every project. A batch lookup would therefore fetch unrelated records and silently answer the wrong ids, so the client disables `batch_get` and raises `ConfigurationError` before any request; call `get()` per id.
- The framework asks `first()` for a one-record page by default; the dialect's `min_page_size` clamps that page up to 10.

## Records

- `created`, `updated`, and every date field (`start`, `end`, `datePublished`, link `start`/`end`) are epoch milliseconds.
- Record ids are UUIDs in upper case, but lookups answer for lower-case ids too.
- The `href` values upstream embeds in records and links sometimes contain a double slash (`.../gtr/api//outcomes/...`). The client builds its own paths and never follows those values.
- `HEAD` works on record routes, so `exists()` is one request.
- Many free-text fields, including a project's `start`/`end` and `participantValues`, are null in practice; the funded dates live on the fund records.

## Outcomes

- The merged `/outcomes` route pages a global stream of about 2.5 million records grouped by outcome type in alphabetical order, but neighboring pages repeat most of their records: an observed page 1 and page 2 pair shared 9 of 10 ids. `iterate()` and `collect()` therefore raise `ConfigurationError` on `client.outcomes`; page it with `search(page=...)` or use the typed routes, which page cleanly.
- The per-type route `/outcomes/furtherfundings` spells its envelope key `futherfunding` (one "r"), while the merged stream spells the same key `furtherFunding`. The client reads both.
- Upstream serves no per-type route for exploitation, other research item, or research database and model outcomes; the routes answer 404. The records still appear in the merged stream. The corresponding `client.outcomes` attributes raise `ConfigurationError` on access.
- Impact summaries are the closest thing to "impacts": there is no `/impacts` route in this API.
- `clinicalTrial` on product outcomes is a boolean on some records and a string on others; the model accepts both. The yes/no fields `softwareDeveloped` and `softwareOpenSourced` (research materials and software products) behave the same way.

## Errors

- Transient `503 Service Temporarily Unavailable` answers happen under load; the body is an nginx HTML page, not JSON. The framework retry (statuses 429, 500, 502, 503, 504) covers them.
- The 400 and 404 bodies are small JSON objects, `{"text": "...", "timestamp": ...}`, with content type `application/vnd.rcuk.gtr.json-v7`.
- Status 404 raises `bibliofabric.NotFoundError` (unknown id, page beyond the last). Status 400 raises `bibliofabric.APIError` (page size outside 10 to 100).

## Metadata

- The `/configs/{resource}` routes document the URL parameters and the searchable and sortable field codes; they are typed and wrapped.
- The upstream documentation (`resources/api.html`) now redirects to UKRI pages describing a newer v3 API at `https://gtr.ukri.org/api/v3`. That service is wrapped separately under `client.v3`; see [The GTR-3 API](v3.md).

## GTR-3

Behavior of the live GTR-3 API observed in December 2026, mostly against its OpenAPI document at `https://gtr.ukri.org/openapi.yaml`.

- Every request must send an `Accept` header the service knows (`application/json` or `*/*`); the GTR-2 header `application/vnd.rcuk.gtr.json-v7` answers HTTP 406. The v3 resources therefore override the client default on every request.
- Page sizes must be between 20 and 100; a smaller value answers HTTP 400 (`Invalid value '10' for query parameter size`). The client declares a `min_page_size` of 20, so `first()` and `count()` request 20 and smaller `page_size` values clamp up.
- `sortorder` accepts only `A` and `D`; a lowercase `d` answers HTTP 400. The client maps `asc` and `desc` to `A` and `D` and sends the uppercase form.
- Facet filters read as repeated query parameters, and values inside one facet OR: `funder=BBSRC&funder=EPSRC` matched 66,665 awards when written. A comma-joined value is still a silent wrong result: `funder=BBSRC,EPSRC` matched 11 awards on 2026-12-06, a small fraction of the union, with HTTP 200 and no error (it used to match none). The filter serialization therefore emits repeated parameters.
- A page number beyond the envelope's `totalPages` answers an empty envelope: `page=501` of an awards search with `totalPages` 500 answered HTTP 200 with no records (checked 2026-12-06; those pages used to answer full windows of non-sequential records). The v3 unwrapper still treats a `page` greater than `totalPages` as an empty page, and `iterate()` stops there. At the default page size only the first 10,000 records of a collection are reachable by page walking, while `totals` and `paging.totalSize` report the real counts.
- The metadata route is `/gtrmetadata`; `/api/v3/metadata` and `/api/v3` itself answer 404. The OpenAPI document spells the envelope key `item`, but the live route answers `metadata.items`, which the model reads.
- The metadata item carrying the dataset refresh date is named `lastDataRefreshDate` at the top level of the item list, not inside a `gtr` group as the document examples suggest.
- Organisation lookups by `idtype=ukprn` answered 404 for the UKPRN `10007777` read seconds earlier from the same organisation's record, while `idtype=grantRef` award lookups resolve. Treat the organisation external-id lookups as unverified upstream.
- The error bodies are JSON (`errorType`, `errorCode`, `errorMessage`, `detailedDescription`, sometimes `timestamp`, `correlationId`), with no content type suffix. Status 404 raises `NotFoundError`; status 400 raises `APIError`; the framework retry covers 429, 500, 502, 503, and 504 here too.
- The list routes also answer `text/csv` when the `Accept` header asks for it. The client always requests JSON; the CSV columns are documented in the OpenAPI document.
- The website content API (`/api/content/search/project` and friends, described on the UKRI usage pages) is a separate surface for rendering gtr.ukri.org pages and is not covered by this client.
