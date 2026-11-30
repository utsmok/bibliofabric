# bibliofabric.chemrxiv: Project Guide

bibliofabric.chemrxiv is an async + generated-sync Python client for the
ChemRxiv public API (Cambridge Open Engage).

## Endpoint status

ChemRxiv retired the public API on 2026-01-21 when it moved to Wiley
Research Exchange Preprints. The chemrxiv.org host answers 403 to plain
HTTP clients behind a Cloudflare TLS fingerprint check, and the old Engage
backend answers 404 for every resource. The client keeps the documented
ChemRxiv behavior from the final published OpenAPI specification
(`chemrxiv-openapi-spec` 0.0.102). Live verification ran against the
sibling Engage instance at `https://www.cambridge.org/engage/coe/
public-api/v1` (spec 0.0.112), which serves the same platform without the
TLS check.

## Architecture

One generic framework layer (bibliofabric) plus a ChemRxiv-specific
overlay. Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`ChemRxivSyncClient`,
`ItemsSyncResource`, and so on):

```
ChemRxivClient / ChemRxivSyncClient  # _async/client.py -> _sync/client.py
 ├─ items                            # _async/resources.py -> _sync/resources.py (cached_property)
 ├─ categories                       # same file
 ├─ subjects                         # same file
 ├─ licenses                         # same file
 └─ oai                              # framework OaiPmhResource on the /oai endpoint
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `ChemRxivClient(BaseApiClient)`. No credentials; constructor order `settings, *, base_url, http_client, mailto`; `mailto=` wins over the settings value. Default base URL `https://chemrxiv.org/engage/chemrxiv/public-api/v1` (`CHEMRXIV_API_BASE_URL` in `dialect.py`); examples override it to reach a live Engage instance. Exposes `items`, `categories`, `subjects`, `licenses` as cached properties and `oai` (`OaiPmhResource(self, CHEMRXIV_OAI_ENDPOINT)`). `api_version()` reads `/version`. |
| `dialect.py` | `CHEMRXIV_DIALECT` (`offset_param="skip"`, `page_size_param="limit"`, page from 1, default page size 10, cap 50) and `CHEMRXIV_LIST_DIALECT` (no paging, for the taxonomy lists). `sort_token()` maps `field:direction` and plain tokens to the wire enum (`PUBLISHED_DATE_DESC`, ...) and raises `ConfigurationError` otherwise. `CHEMRXIV_MAX_PAGE_SIZE` is 50; `CHEMRXIV_OAI_ENDPOINT` is the OAI-PMH path. |
| `_async/resources.py` | `ItemsResource[Item]`: `search()` with `ItemFilters`, `_format_sort()` accepting one token or `field:direction` (a sequence raises `TypeError`, the API has no multi-sort), `get(id)` (404 and 410 both raise `NotFoundError`), `by_doi()` on `/items/doi/{doi}` keeping the `.vN` suffix. `CategoriesResource`, `SubjectsResource`, `LicensesResource` use `CHEMRXIV_LIST_DIALECT` and a `_unwrapper` of `ListUnwrapper(key)`; `batch_size = 0`, so `batch_get()` raises `ConfigurationError` from the framework. |
| `filters.py` | `ItemFilters(BaseModel)` (term, author, category/subject id lists, license id, date window) and `item_filter_params()`; 24-hex ids validated before the request, bad shapes raise `ConfigurationError`. |
| `unwrapper.py` | `ChemRxivUnwrapper` flattens the `/items` envelope (`totalCount`, `itemHits[].item` into `Page`) and `ListUnwrapper(key)` the taxonomy envelopes. |
| `config.py` | `ChemRxivSettings(BaseApiSettings)`, env prefix `CHEMRXIV_`, `.env` support. Defaults: 1 request per second, concurrency 1 (no documented limit). |
| `models/` | Pydantic v2 models (`Item`, `Author`, `Category`, `Subject`, `License`, event and sponsor parts, metrics), `extra="allow"`, SafeStr/SafeList. `item.version` and `gainedEthicsApproval` are strings on the wire. |

## Conventions

- `/items` pages by `skip`/`limit` offset; `limit` is clamped to 50 (the
  API answers 400 above 50). The taxonomy routes take no paging parameters.
- `sort` is an enum token, not free text; unknown tokens answer 400 and
  `sort_token()` rejects them client-side.
- The OAI-PMH resource lives in the framework (`bibliofabric.oai`); the
  client only mounts it on `/oai`.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the repository root (see the root `AGENTS.md`).
Package-specific bits: regenerate sync twins with
`uv run python scripts/unasync.py`, run the suite with
`uv run pytest packages/bibliofabric/tests/chemrxiv`, and try the scripts
in `packages/bibliofabric/examples/chemrxiv/` (they default to the sibling
Engage instance because chemrxiv.org is retired).

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates
the sync twins in `tests/_sync/` before every pytest run, and they are not
committed. `tests/test_sync_in_event_loop.py` is hand-written. Tests use
pytest-httpx with fixtures trimmed from real payloads (archived
chemrxiv.org `/items` records and live sibling-instance records) in
`tests/fixtures/`.

## Known gaps

- `/item-types`, `/items/{id}/versions`, `/versions/{id}`, and
  `/versions/{id}/file` are not in the published spec 0.0.102 and answer
  404 on live Engage; they need ChemRxiv to publish them before they can
  be wrapped.
- `/subjects` is implemented on live Engage but absent from the published
  spec; the client wraps it and the docs mark it as such.
- No bulk dumps: the public API has no export route; OAI-PMH `oai_dc` is
  the only bulk channel.
