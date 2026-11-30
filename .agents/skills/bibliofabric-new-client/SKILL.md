---
hide: true
name: bibliofabric-new-client
description: "Procedure for adding a new API client to bibliofabric as a subpackage named after its source (scaffold from the openalex pattern, live API semantics, sync twins, dedicated live sweep, docs and changelog registration)."
---

# Adding a client to bibliofabric

`bibliofabric` is one distribution in one repository (`utsmok/bibliofabric`,
a uv workspace with the single member `packages/bibliofabric`). A new client
is a new subpackage `packages/bibliofabric/src/bibliofabric/<module>/`, never
a new repository or package. Use when adding a new source client.
`packages/bibliofabric/src/bibliofabric/ror/` is the closest template for a
client built on the current framework, with the default headers hook and the
identifier normalizers; `openalex/` is the canonical shape.

## 1. Study, then scaffold

- Read the root `AGENTS.md`, `docs/bibliofabric/authoring-sync.md`,
  `docs/bibliofabric/writing-a-client.md`, and the closest existing client
  completely.
- The name is the source, in three spellings: the module in lower case
  (`ror`, `openalex`; `rxiv` for bioRxiv and medRxiv), the class prefix in
  CapWords (`RorClient`, `RorSettings`, `RorSyncClient`), and the settings
  environment prefix in upper case (`ROR_`). No invented names.
- Create `packages/bibliofabric/src/bibliofabric/<module>/` with: `_async/client.py` (`<Name>Client(BaseApiClient)`, resources as `functools.cached_property`), `_async/resources/` (one small module per entity subclassing the dialect-aware base), generated `_sync/` twins (from `uv run python scripts/unasync.py`), pure modules `config.py` (pydantic-settings, `<NAME>_` env prefix, settings resolved through the core `resolve_settings` helper), `dialect.py` (`QueryDialect` instances plus the resource base subclass with hook overrides), `unwrapper.py`, `filters.py` (pydantic filter models), `models/` (pydantic `extra="allow"`, all fields optional, SafeStr/SafeList coercion), `__init__.py` whose `__all__` lists every public name (no `__version__`; only `bibliofabric.__version__` exists), and an `AGENTS.md` with the facts of the client (architecture, upstream quirks, testing patterns).
- Tests live in `packages/bibliofabric/tests/<module>/` (`__init__.py`, `conftest.py`, `_async/` written with pytest-httpx). The root `conftest.py` generates the `_sync/` test twins before every pytest run; they are not committed and need no step of yours. Examples go to `packages/bibliofabric/examples/<module>/`, docs pages to `docs/<module>/`.
- Nothing is configured per client: no `pyproject.toml`, dev group, ruff or pytest config, lock file, license, or CI workflow. All of that is root-level. The root pytest `testpaths`, `tests/test_public_exports.py`, and the mkdocstrings path already cover every subpackage.
- Conventional commits, no AI attribution.
- Tests: build settings in a test with every credential field explicit (for example `_env_file=None, api_key=None`). `_env_file=None` does not hide variables exported in the shell.

## 2. Extract API semantics LIVE before finalizing models

- 400 validation-failure bodies enumerate the full valid filter list for a route — build filter models from them, not from docs alone.
- Verify with real requests: paging params (some APIs hard-reject unknown params; some ignore rows), cursor/exhaustion semantics, auth/polite-pool mechanism AND its observable proof (e.g. `x-rate-limit-*` header values differ per pool), batch-OR syntax (Crossref: pipe returns 0 results; repeated keys are OR), 404 body shapes (may be text/plain), single-item vs list route schema drift.
- Run one real smoke call per resource before declaring the model set done.
- A fixture from one record is not evidence for a model. Validate the models against a few hundred real records from broad queries (iterate with `on_error="skip"` and count the `failures`) before declaring them done. On 2026-11-28 the Europe PMC client rejected every real record that carried keywords, because its keyword model came from one record without them.
- Wrap every public read route, also when another route returns overlapping data (the POST variant of a search, a record-by-id route, an HTML page the client can parse). Walk the route list of the upstream documentation or OpenAPI document and name next to each route what covers it, before writing the deferred list.

## 3. Gates

- From the repository root: `uv sync --all-packages --all-groups`, `uv run python scripts/unasync.py`, `uv run python scripts/unasync.py --check`, `uv run pytest packages/bibliofabric/tests/<module>`, `uv run ruff check`, `uv run ruff format --check`, `uv run ty check packages/bibliofabric/src packages/bibliofabric/tests packages/bibliofabric/examples tests scripts/unasync.py conftest.py` (ty is the type checker, no mypy), and `uv run mkdocs build --strict`.
- Class renames of the generator stay inside a client: a class defined in the client's `_async` sources becomes `SyncX` (or `<Name>SyncClient`) only in that client's twins and its test twins.
- Known gotcha: runtime-valid but spec-invalid annotations (e.g. `TTLCache[str, Any]` with non-generic cachetools classes) pass pytest but fail newer ty — fix the annotation, not the pin.

## 4. Dedicated live sweep (owner-required standard, same bar for every client)

- Script a sweep run from the repository venv; budget requests explicitly and report usage.
- Persist-then-parse: write every raw payload to `/tmp/<module>_sweep_artifacts/` IMMEDIATELY on receipt, before any parsing — a report-stage crash must not destroy evidence.
- Cover: every resource's supported ops (get + search/list; assert-by-design where a route intentionally doesn't exist), scoped sub-resources, batch at its size boundary, cursor continuation (N pages, assert no duplicate ids), and raw-vs-parsed field compares (~5 documented fields on each of the richest models, comparing httpx-direct JSON against `model_validate` output). Confirm `extra="allow"` absorbs undocumented keys and coercions behave.
- Triage: client bug → fix in `packages/bibliofabric/src/bibliofabric/<module>/` + mocked regression test, commit (short imperative, no AI attribution); API quirk → append to the client's upstream-quirks docs page. Re-run the mocked suite green after every fix.
- Have a second reviewer run their own probe script — wrong assumptions in the sweep script are the usual false alarm (check get()-returns-model vs envelope semantics and the client's actual kwarg names first).

## 5. Wire-up and release

- `mkdocs.yml`: add the client's pages under `nav` → `Clients` (the mkdocstrings `paths` and `watch` already cover the whole source tree).
- Add a row to the client tables in `README.md`, `docs/index.md`, the root `AGENTS.md`, and `docs/roadmap/wave-1-libraries.md`; record what the client leaves out in `docs/roadmap/deferred.md`.
- Add a Keep a Changelog entry under `Unreleased` in `packages/bibliofabric/CHANGELOG.md`.
- The client ships with the next `bibliofabric` release; see the `bibliofabric-release` skill for the tag-driven release.
- Consumers (ut-metadata) add `bibliofabric` once; fix client-layer gaps in the package, never as local shims.
