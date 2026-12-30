# bibliofabric.dspace: Project Guide

The Dspace client (`bibliofabric.dspace`) is an async + generated-sync Python client for the REST API of a DSpace 7 installation. The package also holds `parsing.py`, which serves the DOAB and OAPEN clients and predates the client.

## Architecture

One generic framework layer (bibliofabric) plus a DSpace-specific overlay. Async I/O modules under `_async/` are the single source of truth; `scripts/unasync.py` generates the `_sync/` twins (`DspaceSyncClient`, `ItemsSyncResource`, `BitstreamsSyncResource`). The resources live in the `_async/resources/` package, which the generator walks like any other folder.

```
DspaceClient / DspaceSyncClient        # _async/client.py -> _sync/client.py
 ├─ items                           # _async/resources/items.py -> _sync/resources/items.py (cached_property)
 └─ bitstreams                      # _async/resources/bitstreams.py -> _sync/resources/bitstreams.py (cached_property)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `DspaceClient(BaseApiClient)`. No credentials. `base_url` of the core client is `{installation}/server/api`; `installation_url` is the installation root. `_default_headers` pins `Accept: application/json`. |
| `_async/resources/items.py` | `ItemsResource`: a plain class like PMC's `OpenDataResource`, because the REST API has no route to search items. `find(value)` sends `pid/find?id=<pid>` with `follow_redirects=False` and reads the item at `Location` when the route answers a redirect; `get(uuid)`; `bundles(item)` and `files(item, bundle="ORIGINAL")` (a UUID or a `DspaceItem`) walk the HAL listing through `_links.next` until a page carries none. |
| `_async/resources/bitstreams.py` | `BitstreamsResource`: `get(uuid)` and `download(source, dest, verify=False)`. The download streams through the core `download()` with `Accept-Encoding: identity`, because the file store gzips on the fly. `verify=True` hashes the file with the declared algorithm; a mismatch removes the file and raises `APIError`. |
| `_sync/**` | Generated sync twins from `_async/**`; never edit by hand. |
| `config.py` | `DspaceSettings(BaseApiSettings)`, env prefix `DSPACE_`, `.env` support. `base_url` is required (no default installation); a field validator strips slashes and a trailing `/server/api`. `api_url(base_url)` joins the REST path. Defaults: 1 request per second, concurrency 5. |
| `ids.py` | Pure helpers ported from fetchpdf's `supplement_dspace.py`: `split_handle(value, base_url=None)` reads the installation and the handle out of a landing page URL, an `hdl.handle.net` URL, an `hdl:` value, a bare handle, or a Harvard DASH purl (one named mapping to `HARVARD_DASH_BASE_URL`); `pid_identifier(value)` returns `hdl:<handle>` or the bare DOI for `pid/find`. DOIs parse like handles, so they are ruled out first. |
| `models/` | Pydantic v2 models: `DspaceItem`, `DspaceBundle`, `DspaceFile` (the REST API's bitstream), `DspaceChecksum`, `DspaceMetadataValue`, `DspaceLink`; `extra="allow"`, `populate_by_name=True`, snake case with the wire name as alias. `_HalPage` is private and reads a listing page. |
| `parsing.py` | The parsing the DOAB and OAPEN clients share (`DspaceWork`, `parse_xoai_metadata`, `rest_metadata`, `rest_bitstreams`, `work_to_record`, and the other names). It predates the client and is not part of it; every old name stays importable from `bibliofabric.dspace`. |

## Conventions

- One installation per client, named by `DSPACE_BASE_URL` (the root, for example `https://dspace.mit.edu`); the REST API sits under `/server/api`.
- `pid/find` answers HTTP 302 with an absolute `Location`; the client follows it itself so the redirect stays testable.
- Listings page through `_links.next.href`; the page size stays whatever the server chose (20 by default).
- Errors raise; a 404 is `NotFoundError`, a non-JSON error status is `APIError`, the AWS WAF CAPTCHA page (HTTP 405 `text/html`) is `BlockedError`, a wrong payload is `ValidationError` with the payload attached.
- The download does not check the checksum unless asked (`verify=True`): the MIT file store served a file whose md5 differed from the registered one on 2026-12-29.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/dspace packages/bibliofabric/tests/test_dspace.py`. To check behavior against a real installation, run `DSPACE_BASE_URL=https://dspace.mit.edu uv run python packages/bibliofabric/examples/dspace/quickstart.py`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the sync twins under `tests/_sync/` before every pytest run, and they are not committed. Tests use pytest-httpx. The library compares query strings when it matches a registered URL, so `tests/conftest.py` holds the regexes `PID_FIND` and `CDN_ASSET` that match a route whatever its parameters. Settings are built in `conftest.py` with every field explicit. Real payload fixtures live in `tests/fixtures/` (recorded on dspace.mit.edu on 2026-12-29, trimmed; `load_fixture` moves them to `https://dspace.test`). The pure helpers are tested in `tests/test_ids.py`, outside `_async/` because they need no client.

## Known gaps

- The DOI form of `find()` was not measured live: MIT registers no DOIs as persistent identifiers and Harvard DASH answered an AWS WAF CAPTCHA page on 2026-12-29.
- The client reads items, bundles, bitstreams, and content. Search (`discover`), collections, communities, the `signedurl` route, and every write route stay outside it.
- Bitstreams with restricted access are not covered; every bitstream measured was public.
