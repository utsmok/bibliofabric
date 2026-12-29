# bibliofabric package guide

`bibliofabric` is one distribution: the core modules directly under
`src/bibliofabric/` and one subpackage per client under
`src/bibliofabric/<client>/` (sixty-three clients, each with its own
`AGENTS.md`). This guide covers the core, which owns HTTP, auth, retries,
throttling, error mapping, paging, batch retrieval, identifier normalization,
XML decoding, OAI-PMH, SPARQL, and typed resource clients. Each client adds
only what is specific to its API. Repository commands live in the root
`AGENTS.md`.

## Architecture

```
BaseApiClient            # async HTTP: retries, throttling, error mapping (_async/client.py)
BaseApiSyncClient        # generated sync twin (_sync/client.py via scripts/unasync.py)
├── auth strategy        # NoAuth, StaticTokenAuth, QueryParameterAuth,
│                        # HeaderAuth, ClientCredentialsAuth, BasicAuth,
│                        # RefreshTokenAuth (auth.py)
├── limiter              # per-class rate_limits + shared max_concurrency (_concurrency.py)
└── retry policy         # _is_retryable() veto, Retry-After-aware wait

QueryDialect             # frozen paging/sort/search/select declaration (paging.py);
                         # per-instance override via Resource(..., dialect=...)
Resource[E]              # generic typed endpoint client (_async/resources.py; sync twin in _sync/)
OaiPmhResource           # shared OAI-PMH 2.0 harvester (_async/oai.py; models in oai.py)
Page[E]                  # uniform search envelope (paging.py)
ResponseUnwrapper        # protocol for API envelopes (unwrap.py)
BaseApiSettings          # pydantic-settings config (config.py)
```

## Module map

| Module | Contents |
|---|---|
| `_async/client.py` / `_sync/client.py` | `BaseApiClient` / `BaseApiSyncClient`: `request()` returns `httpx.Response`, raises typed errors; `_default_headers` merged into every call (per-call `headers=` wins, case-insensitive); per-call `follow_redirects=` and `retry=` overrides; `stream()` context manager; `download()` atomic file writer that raises `NetworkError` when fewer bytes than `Content-Length` arrive; `_on_response()` hook; `_parse_body()` (raises `BlockedError` on a challenge page); `_is_retryable()` veto; `Retry-After`-aware retries, and a class-wide cooldown latched by `_latch_backoff` when a 429 sends no `Retry-After`; limiter |
| `_async/resources.py` / `_sync/resources.py` | `Resource[E]` / `SyncResource[E]`: `get`/`exists`/`search`/`iterate`/`collect`/`first`/`count`/`batch_get`, `search_method = "GET" \| "POST"`, `_next_cursor(response, body)`, and private hooks (`_build_filter_params`, `_build_search_body`, `_format_sort`, `_build_batch_params`, `_batch_chunk_size`, `_fetch_batch_chunk`, `_normalize_id`, `_record_keys`, `_item_path`, `_default_params`, `_search_path`) |
| `_async/oai.py` / `_sync/oai.py` & `oai.py` | `OaiPmhResource` / `OaiPmhSyncResource` and `Oai*` answer models for OAI-PMH 2.0 harvesting |
| `_async/sparql.py` / `_sync/sparql.py` & `sparql.py` | `send_sparql` / `run_sparql` shared SPARQL 1.1 sender and `SparqlResult` models |
| `_async/_concurrency.py` / `_sync/_concurrency.py` & `concurrency.py` | Hand-written async and sync primitives: `Limiter`, `run_bounded`, `maybe_await`, `sleep`, `Lock` |
| `auth.py` | `AuthStrategy` protocol + `NoAuth`, `StaticTokenAuth`, `QueryParameterAuth`, `HeaderAuth`, `ClientCredentialsAuth`, `BasicAuth`, `RefreshTokenAuth` |
| `config.py` | `BaseApiSettings` + `resolve_settings()` |
| `decode.py` | `decode_xml(response)`, `looks_like_challenge(response)` |
| `exceptions.py` | `BibliofabricError` hierarchy (`status_code`, `APIError.body`, `AuthError.body`, `RateLimitError.retry_after`, `ValidationError` carrying `raw`/`error`/`model_name`, `WithheldError` and `NotFoundError`, `BlockedError` and `APIError`) + `validate_model()` + `attached_request()` |
| `filters.py` | `serialize_filter_params()` shared filter-model serializer |
| `paging.py` | `QueryDialect` (frozen, validated), `Page[E]`, `parse_link_header()` |
| `unwrap.py` | `ResponseUnwrapper` protocol, `JsonApiUnwrapper`, `NullUnwrapper` |
| `ids.py` | `normalize_doi`, `is_doi`, `normalize_orcid`, `normalize_ror`, `normalize_issn`, `normalize_isbn`, `normalize_isni`, `normalize_arxiv`, `normalize_pmid`, `normalize_pmcid`, `normalize_wikidata_qid`, `normalize_gnd`, `normalize_viaf`, `normalize_lei`, `is_lei`, `normalize_raid`, `is_raid`, `strip_url_prefix` |
| `types.py` | `SafeStr`, `SafeInt`, `SafeList` annotated pydantic types |
| `utils.py` | Internal log redaction: `sanitize_url`, `sanitize_headers` |
| `jats.py` | Typed JATS reader: `parse_jats`, `localname`, `text`, `has_body`, `JatsArticle` and its parts |
| `references/` | Reference checking: `parse_citation`, `ReferenceInput`, `WorkFields`, matching of a citation against candidate works |

## Tech Stack

- Python 3.12+, `uv`-managed, `uv_build` backend, `py.typed` shipped
- httpx, pydantic v2 + pydantic-settings, tenacity
- dev group: pytest, pytest-asyncio, pytest-httpx, ruff (pinned), ty (pinned exactly), unasync

## Key patterns

- Async source of truth (`_async/`) with committed sync twins (`_sync/`)
  generated by `uv run python scripts/unasync.py`. Import from the package
  root (`from bibliofabric import BaseApiClient, BaseApiSyncClient, ...`).
  Caller-owned `http_client`s are not closed by `aclose()`/`close()`.
- Errors by default: no raw fallbacks. Validation failures raise
  `ValidationError` with the payload attached (`validate_model()` wraps custom
  models); `search()`, `batch_get()`, `iterate()`, and `collect()` tolerate bad
  records via `on_error="skip", failures=[...]`.
- Behavior is declared in frozen dataclasses (`QueryDialect`), not mutable
  class attributes. Per-API variation lives in `Resource` hook methods.
- `batch_get(ids, field="id", select=None, batch_size=None, concurrency=4, on_error="raise", failures=None)`
  chunks (capped at `dialect.max_page_size`), normalizes, deduplicates, and
  keys by normalized id.
- Debug logs and exception strings redact `api_key`, tokens, cookies, and auth
  headers (`sanitize_url` / `sanitize_headers`).
