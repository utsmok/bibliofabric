# bibliofabric.doi: Project Guide

The Doi client (`bibliofabric.doi`) is an async + generated-sync Python client for the DOI System proxy server at doi.org.

## Architecture

Unlike the resource-based clients, this package is one flat client: doi.org has a handful of small routes and no paging, so `DoiClient` carries every method itself. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins:

```
DoiClient / DoiSyncClient     # _async/client.py -> _sync/client.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `DoiClient(BaseApiClient)`. No credentials, no `default_headers` override (the `Accept` header is per request because it selects the representation); a `mailto=` constructor shortcut sets the contact address in the `User-Agent`. Methods: `agencies`/`agency`, `handle`, `landing_url`, `resolve`, `locations`, `content`, the typed shortcuts `csl`/`datacite`/`schema_org` and `text` (a JSON media type to `text()` raises `ConfigurationError`; a 204 answer raises `NotFoundError`), `raw`. `content()` sends `follow_redirects=True`; `raw()` takes a `follow_redirects` argument (`None` keeps the setting); `resolve()` forces `follow_redirects=False` regardless of the setting; every other method keeps the settings default (off). `content()` compares the answered `Content-Type` with the requested media type (parameters excluded) and raises `APIError` on a mismatch, so publisher HTML never comes back as metadata. |
| `dialect.py` | `DOI_BASE_URL`, `RA_BATCH_SIZE` (100), `RA_MAX_PATH_CHARS` (4000, counted including the `/ra/` prefix), `doi_path()` (percent-encodes a DOI for the URL path), `ra_chunks()` (groups DOIs for `/ra/`), `normalize_doi()` (validating; strips `https://doi.org/`, `dx.doi.org`, `doi:`, `info:doi:` wrappers, and whitespace around the name), `strip_doi_form()` (wrapper stripping only, used by `agencies()` because `/ra/` answers malformed strings itself). |
| `xmlparse.py` | `parse_locations(response)`, the reader for the XML of `?action=showurls`; raises `APIError` (request and response attached) for a body that is not the listing and `ValidationError` for a location without an `href`. |
| `media_types.py` | The catalog: `CSL_JSON`, `DATACITE_JSON`, `DATACITE_XML`, `SCHEMAORG_JSONLD`, `UNIXREF_XML`, `UNIXSD_XML`, `ONIX_DOI_XML`, `BIBTEX`, `RIS`, `BIBLIOGRAPHY`, `RDF_XML`, `TURTLE`, plus `JSON_MEDIA_TYPES` and `AGENCY_SUPPORT`. |
| `config.py` | `DoiSettings` (prefix `DOI_`): timeout 60 s, 2 req/s, concurrency 2, `follow_redirects` off. |
| `unwrapper.py` | `DoiUnwrapper`, a minimal `ResponseUnwrapper`; the client reads responses directly, so this only satisfies the `BaseApiClient` constructor. Its `item()` raises `ValidationError` for a body that is not a JSON object, and its readers raise `APIError` for an `errors` envelope; the protocol passes the body alone, so these carry no HTTP context. |
| `models/` | `AgencyAnswer` (`DOI`, `RA`, `status`), `HandleRecord`/`HandleValue`/`HandleValueData`/`HandleAdminValue` (a `site` value parses as a dict, a `vlist` value as a list), `RedirectLocation` (`href`, `mode`, `weight`, `http_role`, `href_template`), `CslItem`, `DataciteRecord` (`publisher` and `titles` entries accept any JSON values), `SchemaOrgThing` (`@context` and `@type` also accept the JSON-LD dict/list forms); all `extra="allow"`. |

## Conventions

- Base URL `https://doi.org`. No authentication, no paging.
- Every DOI is percent-encoded with `doi_path()` before it enters a URL path, because the proxy decodes the path before it matches the DOI.
- `handle()`, `landing_url()`, `resolve()`, `locations()`, `content()`, and `raw()` validate the input with `normalize_doi()`, which raises `ConfigurationError` for anything that is not a DOI name. `agencies()` only strips the wrapper, because `/ra/` answers a malformed string with `status: "Invalid DOI"`.
- `/ra/` answers HTTP 200 for unknown (`DOI does not exist`), malformed (`Invalid DOI`), and unknown-prefix (`Unknown`) DOIs; `AgencyAnswer.status` carries the string. Every entry of the answer is validated, and a body that is not a list raises `APIError` with the request and response attached.
- `handle()` raises `NotFoundError` on HTTP 404, and `APIError` when an HTTP 200 body carries a `responseCode` other than 1 or 200. A filter that matches no value answers HTTP 200 with `responseCode` 200 and an empty `values` list.
- `content()` raises `APIError` with the agency's error body for media types the agency does not serve, and returns `None` when the agency answers HTTP 204.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/doi`, and run the live tests with `uv run pytest -m live_api packages/bibliofabric/tests/doi` (no credentials needed).

## Testing

`tests/_async/` is the source of truth (sync twin generated in `tests/_sync/`, plus hand-written `tests/test_sync_in_event_loop.py`). Tests without I/O live directly under `tests/` (`test_settings.py`, `test_media_types.py`, `test_models.py`, `test_unwrapper.py`, `test_dialect.py`). Tests use pytest-httpx: responses are registered with `add_response(json=...)` or `text=...` without URL matchers, and the outgoing shape is asserted through `httpx_mock.get_requests()`. Register the media type the real service answers (`headers={"content-type": CSL_JSON}` for JSON, the constant of the requested type for text), because `content()` compares it. Real payload fixtures (trimmed, 2026-11-27 and 2026-11-28) live in `tests/fixtures/`. `tests/_async/test_live_api.py` (and `_sync`) carries the `live_api` marker.

## Known gaps

- doi.org publishes no rate limit; 2 req/s is a courtesy default, not a documented cap.
- Only Crossref, DataCite, and mEDRA were verified live. Other agencies (EIDR, JaLC, etc.) answer `/ra/` with their names but their content negotiation and handle records were not exercised.
- The resolver parameters that reshape a redirect (`noredirect`, `urlappend`, `locatt`, `ignore_aliases`, `nols`) are not sent. `locations()` lists the redirect targets of a DOI, and `handle()` returns the record that holds them. `docs/roadmap/deferred.md` lists what is left out and why.
