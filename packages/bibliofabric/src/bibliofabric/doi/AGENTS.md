# bibliofabric.doi: Project Guide

The Doi client (`bibliofabric.doi`) is an async + generated-sync Python client for the DOI System proxy server at doi.org.

## Architecture

Unlike the resource-based clients, this package is one flat client: doi.org has a handful of small routes and no paging, so `DoiClient` carries every method itself. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins:

```
DoiClient / DoiSyncClient     # _async/client.py -> _sync/client.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `DoiClient(BaseApiClient)`. No credentials, no `default_headers` override (the `Accept` header is per request because it selects the representation); a `mailto=` constructor shortcut sets the contact address in the `User-Agent`. Methods: `agencies`/`agency`, `handle(value_type=...)` (wire name `type`), `landing_url`, `resolve`, `locations`, the typed shortcuts `csl`/`datacite`/`schema_org`, `text` (a JSON media type raises `ConfigurationError`; a 204 answer raises `NotFoundError`), `citation(doi, format=...)`/`citations(dois, format=...)` (`"apa"`, `"bibtex"`, `"ris"`, `"csl-json"`, or any CSL style name on `text/x-bibliography`; `"csl-json"` returns `CslItem`, the rest the agency text; a 404 raises `NotFoundError` and a 406 an `APIError`; `citations()` fans out with `run_bounded` under the settings `max_concurrency` or the `concurrency=` argument and raises on the first failure), `raw`. The negotiation methods follow the resolver's redirect by default; `raw(follow_redirects=False)` returns the 302 body; `resolve()` forces `follow_redirects=False` regardless of the setting; every other method keeps the settings default (off). The negotiation methods compare the answered Content-Type with the requested media type (parameters excluded) and share `_check_negotiated()`. `content()` compares the answered `Content-Type` with the requested media type (parameters excluded) and raises `APIError` on a mismatch, so publisher HTML never comes back as metadata. |
| `dialect.py` | `DOI_BASE_URL`, `RA_BATCH_SIZE` (100), `RA_MAX_PATH_CHARS` (4000, counted including the `/ra/` prefix), `doi_path()` (percent-encodes a DOI for the URL path), `ra_chunks()` (groups DOIs for `/ra/`), `normalize_doi()` (validating; strips `https://doi.org/`, `dx.doi.org`, `doi:`, `info:doi:` wrappers, and whitespace around the name), `strip_doi_form()` (wrapper stripping only, used by `agencies()` because `/ra/` answers malformed strings itself). |
| `xmlparse.py` | `parse_locations(response)`, the reader for the XML of `?action=showurls`; raises `APIError` (request and response attached) for a body that is not the listing and `ValidationError` for a location without an `href`. |
| `media_types.py` | The catalog: `CSL_JSON`, `DATACITE_JSON`, `DATACITE_XML`, `SCHEMAORG_JSONLD`, `UNIXREF_XML`, `UNIXSD_XML`, `ONIX_DOI_XML`, `BIBTEX`, `RIS`, `BIBLIOGRAPHY`, `RDF_XML`, `TURTLE`, plus `JSON_MEDIA_TYPES` and `AGENCY_SUPPORT`. |
| `config.py` | `DoiSettings` (prefix `DOI_`): timeout 60 s, 2 req/s, concurrency 2, `follow_redirects` off. |
| `models/` | `AgencyAnswer` (`doi` alias `DOI`, `agency` alias `RA`, `status`), `HandleRecord` (`response_code` alias `responseCode`), `HandleRecord`/`HandleValue`/`HandleValueData`/`HandleAdminValue` (a `site` value parses as a dict, a `vlist` value as a list), `RedirectLocation` (`href`, `mode`, `weight`, `http_role`, `href_template`), `CslItem`, `DataciteRecord` (`publisher` and `titles` entries accept any JSON values), `SchemaOrgThing` (`@context` and `@type` also accept the JSON-LD dict/list forms); all `extra="allow"`. |

## Conventions

- Base URL `https://doi.org`. No authentication, no paging.
- Every DOI is percent-encoded with `doi_path()` before it enters a URL path, because the proxy decodes the path before it matches the DOI.
- `handle()`, `landing_url()`, `resolve()`, `locations()`, `text()`, and `raw()` validate the input with `normalize_doi()`, which raises `ConfigurationError` for anything that is not a DOI name. `agencies()` only strips the wrapper, because `/ra/` answers a malformed string with `status: "Invalid DOI"`.
- `/ra/` answers HTTP 200 for unknown (`DOI does not exist`), malformed (`Invalid DOI`), and unknown-prefix (`Unknown`) DOIs; `AgencyAnswer.status` carries the string. Every entry of the answer is validated, and a body that is not a list raises `APIError` with the request and response attached.
- `handle()` raises `NotFoundError` on HTTP 404, and `APIError` when an HTTP 200 body carries a `responseCode` other than 1 or 200. A filter that matches no value answers HTTP 200 with `responseCode` 200 and an empty `values` list.
- The metadata methods raise `APIError` with the agency's error body for media types the agency does not serve, and `NotFoundError` when the agency answers HTTP 204.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/doi`. To check behavior against the real API, run the example scripts in `packages/bibliofabric/examples/doi/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the sync twins under `tests/_sync/` before every pytest run, and they are not committed. `tests/test_sync_in_event_loop.py` is hand-written. Tests without I/O live directly under `tests/` (`test_media_types.py`, `test_models.py`, `test_dialect.py`); the shared settings behavior is tested in `packages/bibliofabric/tests/test_settings_matrix.py`. Tests use pytest-httpx: responses are registered with `add_response(json=...)` or `text=...` without URL matchers, and the outgoing shape is asserted through `httpx_mock.get_requests()`. Register the media type the real service answers (`headers={"content-type": CSL_JSON}` for JSON, the constant of the requested type for text), because the metadata methods compare it. Real payload fixtures (trimmed) live in `tests/fixtures/`.

## Known gaps

- doi.org publishes no rate limit; 2 req/s is a courtesy default, not a documented cap.
- The `/ra/` answers of Crossref, DataCite, and mEDRA are covered by fixtures. Other agencies (EIDR, JaLC, etc.) answer `/ra/` with their names, but their content negotiation and handle records are not exercised.
- The resolver parameters that reshape a redirect (`noredirect`, `urlappend`, `locatt`, `ignore_aliases`, `nols`) are not sent. `locations()` lists the redirect targets of a DOI, and `handle()` returns the record that holds them. `docs/roadmap/deferred.md` lists what is left out and why.
