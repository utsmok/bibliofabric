# bibliofabric.openpolicyfinder: Project Guide

The Open Policy Finder client (`bibliofabric.openpolicyfinder`) is an async
+ generated-sync Python client for the Jisc Open Policy Finder API
(https://api.openpolicyfinder.jisc.ac.uk), which also serves the OpenDOAR
repository directory as the `repository` item type.

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins
(`OpenPolicyFinderSyncClient`, `FundersSyncResource`, and so on):

```
OpenPolicyFinderClient / OpenPolicyFinderSyncClient   # _async/client.py
 ├─ funders, funder_groups                  # _async/resources.py
 ├─ publishers, policies, journals, repositories
 └─ object_ids                              # _async/object_ids.py (CSV route)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `OpenPolicyFinderClient(BaseApiClient)` with `HeaderAuth("x-api-key", key)` (no key: `NoAuth`), `Accept: application/json`, and cached resource properties. Every route needs a key; without one the first request raises `AuthError` (gateway answers 403 with `{"message": "Missing Authentication Token"}` on every path). |
| `dialect.py` | Route constants, `ITEM_TYPES`, `OPENPOLICYFINDER_DIALECT` (`limit`, `offset`, `search_after`, `order` as sort). No query or select parameter: free-text `query=` and `select=` raise `ConfigurationError` through the dialect guards. |
| `unwrapper.py` | `OpenPolicyFinderUnwrapper` reads `{items, next_search_after, totalHits}`; `"[]"` or missing `next_search_after` means no next cursor. |
| `_async/resources.py` | `OpenPolicyFinderResource` base: `item_type` ClassVar into `_default_params`, `_item_path` fixed at `retrieve_by_id`, `get()`/`exists()` inject `item-type` and `identifier`, `_search_params` guards `offset * limit < 10000` with `ConfigurationError` before sending, `_build_filter_params` builds the JSON `filter` parameter, `batch_size = 0`. |
| `_async/object_ids.py` | `ObjectIdsResource.entries()` (one CSV page) and `.iterate()` (walks by the id of the last row). Validates item types, limit bounds, and the offset window before sending. |
| `filters.py` | `FunderFilters`, `PublisherFilters`, `PublisherPolicyFilters`, `PublicationFilters`, `RepositoryFilters`, and `filter_param()`. Field names are the wire names; the suffixes `_word`, `_gte`, `_lte` map to `contains word`, `gte`, `lte`; the rest is `equals`. Values serialize as JSON strings. No funder-group model: the docs list no filter fields for it. |
| `models/` | Pydantic records per item type (`Funder`, `FunderGroup`, `Publisher`, `PublisherPolicy`, `Publication`, `Repository`, `ObjectIdEntry`) plus shared pieces (`SystemMetadata`, `NameEntry`, `UrlEntry`, `IssnEntry`, phrase tables). All fields optional, `extra="allow"`, `SafeStr`/`SafeList` coercion. `PolicySummary` has two subclasses because `permitted_oa` is a string in publisher records and a rule list in publication records (`PublisherPolicySummary` and `PublicationPolicySummary`). Repository `policies` stays raw (`dict`), documented as under review upstream. |
| `config.py` | `OpenPolicyFinderSettings`, env prefix `OPENPOLICYFINDER_`, one secret `api_key`. No documented rate budget, so the core defaults stand. |

## Conventions and quirks

- Base URL `https://api.openpolicyfinder.jisc.ac.uk`; three GET routes:
  `/retrieve`, `/retrieve_by_id`, `/object_ids`. `item-type` values:
  `funder`, `funder_group`, `repository`, `publisher`,
  `publisher_policy`, `publication` (the journal records;
  `/retrieve_by_id` takes an ISSN for them).
- The envelope always carries `items`; `/retrieve_by_id` has no
  `totalHits`, so `get()` on a missing id sees an empty `items` and the
  foreign-record guard raises `ValidationError`.
- Position paging stops at record 10000 (`offset * limit < 10000` per the
  docs); deeper pages walk `search_after` tokens.
- Filters: up to three `[field, operator, value]` arrays in one `filter`
  parameter, values as JSON strings; dates accept year, month, day, or ISO
  with literal `Z`.
- The data is CC BY-NC-ND 4.0 (non-commercial use per Jisc).
- No live API check ran while building the client; every route rejects
  unauthenticated calls and no key was available. Models follow the
  published metadata schema; test fixtures are written from that schema,
  not from live payloads.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits:
regenerate twins with `uv run python scripts/unasync.py` and run the offline suite
with `uv run pytest packages/bibliofabric/tests/openpolicyfinder`. To verify behavior
against the real API, run the example scripts in
`packages/bibliofabric/examples/openpolicyfinder/` with a key.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the
`tests/_sync/` twins before every pytest run, and they are not committed.
pytest-httpx carries the responses. The fixtures under `tests/fixtures/`
are written from the developer documentation and metadata schema (there
are no recorded live payloads). Settings are built with `_env_file=None,
api_key=None`, and the suite passes with and without
`OPENPOLICYFINDER_API_KEY` exported. Request-shape tests assert the query
parameter names (`item-type`, `limit`, `offset`, `search_after`,
`identifier`) and the JSON `filter` array.
