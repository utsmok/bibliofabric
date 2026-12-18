---
title: Caching responses
---

# Caching responses

Every client can cache successful `GET` responses and serve them again
without sending a request. Caching is off by default: with the default
settings, a client behaves exactly as before. Turn it on per client, per
process, or per project through the environment.

## Turning it on

Pass a cache instance to the constructor when you build the client
yourself:

```python
from bibliofabric import BaseApiClient, MemoryCache, SqliteCache

cache = SqliteCache("cache/myproject.sqlite3")
client = BaseApiClient(
    base_url="https://api.example.org",
    settings=settings,
    cache=cache,
)
```

`SqliteCache` keeps entries in one SQLite file, so they survive process
restarts and are shared by concurrent processes. The file is created with
mode `0600`, runs in WAL mode, and stores bodies zlib-compressed. Close
the cache with `cache.close()` when you are done with it; a cache you pass
to the constructor stays yours to close.

Callers who only hold settings turn caching on with `cache_enabled`. This
builds an in-memory cache for the client, or a SQLite cache when
`cache_sqlite_path` names a file:

```python
settings = CrossrefSettings(
    _env_file=None,
    cache_enabled=True,
    cache_sqlite_path="cache/crossref.sqlite3",
)
```

A client that builds the cache itself from `cache_enabled` closes it again
on `aclose()`.

## What is cached

Only these responses are stored:

- `GET` requests sent through `request()`, which covers `get_json()` and
  every typed resource method built on it.
- Responses with status `200`.
- Non-streamed responses. `stream()` and `download()` never read or write
  the cache.
- Responses whose `Cache-Control` header does not carry `no-store`.

Errors are never cached: a `4xx` or `5xx` response raises as usual, and the
next request goes to the server again. `POST` and other non-`GET` methods
are never cached.

## Cache keys

The key is a SHA-256 digest of the method, the full URL with its query
parameters, and the `Accept` value when the caller overrides that header
per request. Credential redaction applies first (the same redaction the
client uses in logs): an API key in a query parameter is replaced with `***`
before the key is computed, so the key and the stored URL never carry a
credential, and auth headers never enter the key.

The `Accept` term separates content-negotiated responses of one URL, such
as two DOI metadata formats. Requests without a per-call `Accept` override
keep the two-part key, so caches written before the media-type term stay
valid. A client-wide default `Accept` (for example ORCID's
`application/vnd.orcid+json`) applies to every request of that client and
stays out of the key.

Two callers that use different API keys for the same request therefore
share one entry. The cache does not split entries per credential identity;
a payload that differs per key needs its own client or its own cache
instance.

## Freshness and revalidation

How long an entry stays fresh comes from the `cache_ttl` setting in
seconds. Each client's settings class ships a default that fits how fast
the API's data changes:

| Default | Clients |
|---|---|
| 30 days | ROR, ISSN Portal, DOAJ, GLEIF, Wikidata, lobid-GND, VIAF, MeSH RDF, re3data, Identifiers.org, JUFO, Mir@bel, Open Policy Finder, HK-dir |
| 7 days | Every other client (works, preprints, repositories, grants, records) |
| 1 day | OpenCitations, Semantic Scholar |

The 7-day default comes from `BaseApiSettings.cache_ttl`. The 30-day
clients serve registry records that change slowly; the 1-day clients carry
citation counts that move daily. Semantic Scholar counts are embedded in
its paper payloads, so the whole client uses the 1-day tier.

Override the default through settings, a constructor keyword, or the
environment, as with every settings field (`ROR_CACHE_TTL=86400`, for
example, drops the ROR client to one day).

A fresh entry is returned without a request. The freshness window is fixed:
it starts when the entry is stored and does not restart on reads, so an
entry read many times still goes stale at `stored_at + cache_ttl`. When an
entry is stale and the stored response carries an `ETag` or a
`Last-Modified` header, the client revalidates: it sends the request again
with `If-None-Match` or `If-Modified-Since`. A `304` answer refreshes the
stored entry (adopting new validators when the server sent them, TTL
restarting) and the caller receives the stored `200` response with the
cached body. A `200` answer replaces the entry. A stale entry without
either header is not revalidated: the client sends the request and stores
the response when it is a storable `200`.

A `304` that carries `Cache-Control: no-store` removes the entry; the
caller still receives the cached body one last time.

## Response listeners

A `GET` answered from a fresh cache entry sends nothing, so
`add_response_listener` callbacks do not run for it. A revalidation does
send a request, and its real response reaches the listeners: a `304` when
the cached body is still current, a `200` when it changed. The caller
receives the cached `200` in the `304` case, while the listener saw the
`304`. The `add_response_listener` docstring documents the same behavior.

To observe fresh cache hits themselves, call
`client.add_cache_hit_listener(listener)`. The listener receives one
sanitized `httpx.Request` copy per fresh hit: the request the client would
have sent, with credential query parameters and headers redacted the same
way the debug logs redact them. Revalidations and cache misses send nothing
to these listeners; the response listeners above cover those. A listener
exception propagates as itself and never triggers a retry.
`client.remove_cache_hit_listener(listener)` detaches a listener, and
`aclose()` clears the listener list.

## What is not cached

- Non-`GET` methods, including read-only `POST` batch APIs.
- Streamed reads (`stream()`, `download()`).
- Any status other than `200`, including redirects and errors.
- Responses sent with `Cache-Control: no-store`.

## API reference

::: bibliofabric.cache
