# bibliofabric.openapc: Project Guide

The OpenAPC client (`bibliofabric.openapc`) reads the versioned release
archive that OpenAPC publishes on Zenodo: the release list, the newest or a
pinned release, the release zip, and the five harvest CSVs inside it. The
release family rides the Zenodo REST API, so the client composes
`bibliofabric.zenodo` instead of speaking HTTP itself.

## Architecture

A thin facade over the Zenodo client plus one pure archive reader. Async I/O
modules under `_async/` are the single source of truth; `scripts/unasync.py`
generates the `_sync/` twins (`OpenapcSyncClient`, `ReleasesSyncResource`,
`FilesSyncResource`):

```
OpenapcClient / OpenapcSyncClient     # _async/client.py -> _sync/client.py
 |- releases: ReleasesResource        # _async/releases.py (cached_property)
 `- files: FilesResource              # _async/files.py (cached_property)
```

The client sends no requests of its own. It builds a `ZenodoClient` from its
settings (pass `zenodo=` to inject one; the caller keeps ownership of an
injected client), and every HTTP call goes through
`bibliofabric.zenodo.RecordsResource` — which owns the pacing (2 req/s, the
`search` class for the two search routes only; the versions route counts as
`default`), the retries, and the error mapping. Because the class name
`ZenodoClient` crosses unit boundaries, it is listed in `CORE_CLASS_NAMES`
of `scripts/unasync.py`, like `BaseApiClient`.

| File(s) | Role |
|---|---|
| `_async/client.py` | `OpenapcClient` facade; `aclose()` closes the built Zenodo client only. |
| `_async/releases.py` | `ReleasesResource`: `latest()` follows the concept-record redirect to the newest version; `list(page=, page_size=)` pages the `versions` route into `OpenapcRelease` models; `resolve(version=, record_id=)` pins a release. The `versions` route needs a version id, so the first call anchors on the concept record (cached). `resolve` matches a version exactly, falls back to a *unique* prefix (`v5.17.1` pins `v5.17.1-0-0`), rejects ambiguity, and picks the newest of duplicate version strings (they exist: `v4.134.4-4-3` was published twice). A pinned `record_id` is checked against the family (`conceptrecid`) before use. |
| `_async/files.py` | `FilesResource`: `download_archive(release, dest)` streams the release zip through `records.download_file` (atomic write, retries); `download_file` covers extra files; `open_archive` returns a `ReleaseArchive`. |
| `archive.py` | Pure `ReleaseArchive`: resolves the five CSVs inside the downloaded zip, `file_bytes(entity)` holds one CSV at a time, `iter_rows(entity)` streams dicts keyed by the header. Raises `APIError` at open time when the layout does not match, `ConfigurationError` for an unknown entity. |
| `config.py` | `OpenapcSettings(ZenodoSettings)`, env prefix `OPENAPC_`; the Zenodo transport defaults (2 req/s, concurrency 5, search class) and the optional `api_token` carry over, plus `concept_id` (default 6883472, `10.5281/zenodo.6883472`). |
| `dialect.py` | `RELEASE_FILES` (entity -> path under `data/`), `DATA_DIR`. |
| `models/` | `OpenapcRelease` (record id, version, date, file key) and `OpenapcReleaseFile`; `from_zenodo` maps a `ZenodoRecord`. Pure, shared by both variants. |
| `unwrapper.py`, `filters.py` | Do not exist: no route of this client is searched or unwrapped. |

## Conventions

- The client has no base URL of its own: every call goes through
  `bibliofabric.zenodo`, whose settings pin `https://zenodo.org/api` and
  own the pacing, retries, and error mapping.

## Upstream facts

- Every release so far ships exactly one file: the repository zip
  `OpenAPC/openapc-de-<version>.zip` (~120 MB in v5.17.2-1-0). `file_key`
  is `None` for a record with several files, and `download_archive` raises
  `ConfigurationError` then.
- The zip holds a full repository snapshot below one top-level directory
  named after the release commit (`OpenAPC-openapc-de-<commit>/`); the CSVs
  sit under its `data/` directory at the same relative paths as the
  `master` branch (`data/apc_de.csv`, `data/transformative_agreements/...`,
  `data/additional_costs.csv`, `data/bpc.csv`).
- Release versions are frequent (970 by 2026-12-09, several per week) and
  the version strings are semver-like with a `-<n>-<n>` suffix
  (`v5.17.2-1-0`); a `-fixed` suffix happens. The `versions` route pages at
  25 per page without a token, newest first.
- The five CSVs keep the `master`-branch headers verbatim on 2026-12-09
  (verified against both sources). Cells stay raw strings: OpenAPC writes
  missing values as `NA` and booleans as `TRUE`/`FALSE`; nothing is
  cleaned or coerced here.
- Zenodo search rejects `version:` queries (400), so pins always walk the
  version pages.

## Development

Commands live at the workspace root (see the root `AGENTS.md`).
Package-specific bits: regenerate twins with
`uv run python scripts/unasync.py`, run the suite with
`uv run pytest packages/bibliofabric/tests/openapc`, and check against the
live source with `packages/bibliofabric/examples/openapc/releases.py`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the
sync twins in `tests/_sync/` before every pytest run, and they are not
committed. Tests without I/O (`test_archive.py`, `test_models.py`) live
directly under `tests/` and run once; `test_sync_in_event_loop.py` only
makes sense for the sync variant. The zip fixtures are built at test time
(`write_release_zip`), the record payloads are trimmed real API answers in
`tests/fixtures/`.

## Known gaps

- Only the five harvest CSVs are resolved; the hundreds of per-institution
  files in `data/` stay untouched inside the zip.
- `ReleaseArchive` reads zip members without CRC-repair behaviour; a
  truncated download surfaces as a `zipfile` error on read.
- Writes are out of scope; OpenAPC accepts submissions on GitHub, not
  through Zenodo.
