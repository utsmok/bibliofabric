# bibliofabric.softwareheritage: Project Guide

The Software Heritage client (`bibliofabric.softwareheritage`) is an async +
generated-sync Python client for the Software Heritage archive Web API
(`https://archive.softwareheritage.org/api/1/`).

## Architecture

One generic framework layer (bibliofabric) plus a Software Heritage-specific
overlay. Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins
(`SoftwareHeritageSyncClient`, `OriginsSyncResource`, and so on):

```
SoftwareHeritageClient / SoftwareHeritageSyncClient   # _async/client.py -> _sync/client.py
 ├─ origins        snapshots    revisions    releases
 ├─ directories    contents     known        resolve
 ├─ raw            extid        provenance   metadata
 └─ vault          saves        forges       stats
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `SoftwareHeritageClient(BaseApiClient)`. The client sends no authentication; authenticated routes (the graph API, save bulk writes) are out of scope. Defaults pace requests to one every 30 seconds with concurrency 1 so an anonymous caller stays inside the 120-per-hour archive limit. `ping()` reads the JSON `pong` of `GET /`. Exposes the sixteen resources as cached properties. |
| `dialect.py` | Constants. `SWH_API_BASE_URL`, `SWH_PING_PATH`, `SWHID_TYPES` (re-exported from `bibliofabric.ids`, which owns the SWHID grammar), the vault bundle names, and `SWH_DIALECT` (`page_token` cursors, Link-header paging, no sort or select). |
| `ids.py` | `swhid_path` quotes a SWHID for a route path; `object_hash` reduces a SWHID to its hex hash, validated by the core SWHID normalizer (`bibliofabric.ids`), so a malformed SWHID raises `ConfigurationError`. |
| `_async/resources.py` | `SoftwareHeritageResource[E]`. `_next_cursor` parses the RFC 5988 `Link` header so walks follow the absolute `next` URL the archive sends; `_get_one` and `_get_list` validate single-object and list routes, and `_check_limit` caps page-size parameters. |
| `_async/origins.py` | `OriginsResource`. `get()` serves `origin/{url}/get/`; `search()` serves `origin/search/{pattern}/` with `limit`, `with_visit`, `visit_type`, and `use_ql`, reads the total from `X-Total-Count`, and accepts a `cursor` resume URL; `iterate()` walks `/origins/` with `origin_count` pages when no pattern is given; `visits()`/`iterate_visits()` walk `origin/{url}/visits/` by `last_visit`; `visit()` and `visit_latest()` wrap the visit routes; `search_metadata()` reads the origin metadata route, which sends no `Link` header, so one call returns every match. `sort`/`select`/`page` raise `ConfigurationError`; the archive has none of them. |
| `_async/snapshots.py` | `SnapshotsResource`. `get()` returns one branch page plus `next_branch`; `iterate_branches()` walks the `Link` header so a snapshot with tens of thousands of branches can be read without loading them all. |
| `_async/revisions.py` | `log()` walks `revision/{id}/log/`; `directory()` and `directory_entry()` read the revision's root directory and a path inside it; `vulnerabilities()` lists the vulnerability records that mention a revision. |
| `_async/directories.py` | `entries()` lists a directory; `entry()` resolves `directory/{id}/{path}`. `get()` is disabled; the archive serves directory listings, not a single object for the whole tree. |
| `_async/contents.py` | `get()` reads a content record; `raw()` streams bytes to a file; `filetype()`, `language()`, `license()` wrap the per-facet routes. Content ids accept any computed SWHID (`sha1_git:`, `sha1:`, and so on). |
| `_async/known.py` | `check()` POSTs SWHIDs to `/known/` in chunks of 1000 (the upstream cap) and returns one `KnownCheck` per SWHID. |
| `_async/resolve.py` | `ResolveResource.get()` maps a SWHID to its canonical form (the route requires the full SWHID). `RawResource.download()` streams `raw/{swhid}/` bytes to a file. |
| `_async/extid.py` | `by_extid()` resolves an external id (scheme, id) to SWHIDs; `targets()` walks the reverse route. |
| `_async/provenance.py` | `whereis()` returns the URL string that anchors a SWHID; `whereare()` posts a batch. The archive answers anonymous calls with 401. |
| `_async/metadata.py` | Intrinsic and extrinsic origin metadata, authority listings, `raw()` paging `/raw-extrinsic-metadata/{target}/` by `page_token` with an optional `authority` filter, and the citation routes. |
| `_async/vault.py` | `status(bundle, swhid)` reads one of `flat`, `git-bare`, `gitfast`; a not-yet-cooked bundle answers 404. `download()` streams the bundle from `vault/{bundle}/{swhid}/raw/`, the URL a ready task reports as `fetch_url`. Cooking (`POST`) is out of scope. |
| `_async/saves.py` | `get()`, `for_origin()`, `iterate_bulk_requests()`, and `bulk_request()`. `bulk_request` needs authentication and answers 401 anonymously. |
| `_async/forges.py` | `ForgeRequestsResource.get()` reads one request by id; `list_requests()` reads the recent requests across forges. |
| `_async/stats.py` | `StatsResource.get()` reads `/stat/counters/`. |
| `config.py` | `SoftwareHeritageSettings(BaseApiSettings)`, env prefix `SOFTWAREHERITAGE_`, `.env` support. |
| `models.py` | Pydantic v2 models (`OriginSummary`, `OriginVisit`, `Snapshot`, `Branch`, `Revision`, `Release`, `DirectoryEntry`, `Content`, `KnownCheck`, `RawMetadata`, `VaultTask`, `SaveRequest`, `ArchiveStats`, and their parts), `extra="allow"`. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |

## Conventions

- Base URL `https://archive.softwareheritage.org/api/1/`. No authentication; the client sends no credentials.
- Anonymous limit 120 requests per hour; the client defaults to 1/30 second pace and concurrency 1.
- List routes page with RFC 5988 `Link` headers whose `next` value is an absolute URL carrying the cursor (`page_token`, `last_visit`, `next_branch`); `_next_cursor` returns it and the walk sends it as the next request.
- Origin search reports the total in `X-Total-Count`; the client reads it into `Page.total`.
- Errors are plain HTTP statuses with JSON bodies (`{"error": ..., "reason": ...}`); 404 raises `NotFoundError`.
- Routes take the bare hash; the client strips `swh:1:<type>:` prefixes.
- The vault `POST` (cook), save creation for one origin, bulk save creation, and add-forge creation are writes and stay out of scope; the graph API (`graph.softwareheritage.org`) needs a token and is not covered.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/softwareheritage`. To check behavior against the real API, run the example scripts in `packages/bibliofabric/examples/softwareheritage/` (they pace themselves to 0.5 requests per second).

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the sync twins under `tests/_sync/` before every pytest run, and they are not committed. Tests without I/O live directly under `tests/` and run once (`test_parsing.py`, `test_settings.py`). Tests use pytest-httpx: responses are registered with `add_response(json=...)` plus `Link`/`X-Total-Count` headers, and the outgoing shape is asserted through `httpx_mock.get_requests()`. Real payload fixtures live in `tests/fixtures/`, trimmed from live archive responses.

## Known gaps

- The graph API on `graph.softwareheritage.org` requires a token and is not covered.
- The vault cook (`POST /vault/{bundle}/{swhid}/`), single-origin save creation, bulk save creation, and add-forge creation are not implemented; read routes are.
- `/vault/directory/` and `/vault/revision/gitfast/` are deprecated upstream; `vault.status("gitfast", ...)` still works, but no dedicated method exists.
- `provenance.whereis`/`whereare` and `saves.bulk_request` answer 401 without a token; the shapes are wrapped from the documentation.
- The `/origins/` full listing does not report a total; `count()` on the plain listing walks the whole archive and is unusable at the anonymous pace.
