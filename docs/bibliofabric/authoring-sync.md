---
title: Writing a client with sync support
---

# Writing a client with sync support

This page is the recipe for every client in `bibliofabric`: move the I/O code
into `_async/`, use the `_concurrency` primitives, and let `scripts/unasync.py`
generate the sync twins.

## 1. File layout

Only modules that do I/O move. Pure modules stay where they are and are
imported by both variants.

```
src/bibliofabric/<client>/
  client.py            -> _async/client.py               # moved (I/O)
  resources/*.py       -> _async/resources/…             # moved (I/O)
  _async/_concurrency.py          # hand-written async primitives (already exist in core)
  _sync/                          # GENERATED; do not edit
  config.py, dialect.py, models/, ids.py, ...   # stay put (pure)
  __init__.py                     # exports async and sync names
tests/<client>/
  _async/test_client.py           # moved; the source of truth for behavior
  _sync/                          # GENERATED copies, regenerated before every pytest run (not committed)
```

## 2. Rules for `_async` sources

Never import `asyncio` in an `_async` module. Use the primitives from the
core's `_concurrency` module (imported as `from ._concurrency
import ...` inside the package); the generator maps them to their sync twins:

| Write | Async behavior | Generated sync behavior |
|---|---|---|
| `sleep(seconds)` | `asyncio.sleep` | `time.sleep` |
| `Lock` | `asyncio.Lock` | `threading.Lock` |
| `Limiter(rate_limits, max_concurrency)` | per-class gates + shared semaphore | same, thread-safe |
| `run_bounded(fn, items, concurrency)` | semaphore + `gather` | `ThreadPoolExecutor`, order preserved, first error re-raised |
| `maybe_await(value)` | awaits awaitables | returns non-awaitable values unchanged, raises `TypeError` for awaitables |

Other rewrites the generator applies automatically: `async`/`await` removed,
`AsyncIterator` -> `Iterator`, `__aenter__` -> `__enter__`, `aclose` ->
`close`, `async_authenticate` -> `authenticate`, `httpx.AsyncClient` ->
`httpx.Client`, `AsyncRetrying` -> `Retrying`, and `_async` -> `_sync` in
module paths.

One rewrite needs a rule of its own. An `async for` loop whose body is
exactly one `yield <target>` statement and whose iterable is a call to
`self._emit(...)` collapses to `yield from self._emit(...)` in the twin,
because `yield from` has no async spelling. The generator binds the rewrite
to each loop individually through the AST: a loop with any other body is
copied over as a plain `for` loop and can never swallow a later loop that
does yield. `tests/test_unasync_script.py` covers the two-loop case.

## 3. Naming rule

The generator processes the package in units: the core (the modules directly
under `src/bibliofabric/` and the tests directly under `tests/`) and one unit
per client subpackage together with its tests. Class names use the suffix
style: `XClient` becomes `XSyncClient` (`OpenAlexClient` ->
`OpenAlexSyncClient`, `CrossrefClient` -> `CrossrefSyncClient`) and
`XResource` becomes `XSyncResource` (`WorksResource` -> `WorksSyncResource`).
Any other public class defined in an `_async` module takes a plain `Sync`
prefix; private classes (leading underscore) keep their name. The core
framework classes follow the same rule and are listed in
`CORE_CLASS_NAMES` in `scripts/unasync.py`, because a client unit names
them without defining them: `BaseApiClient` -> `BaseApiSyncClient`,
`Resource` -> `SyncResource`, and `OaiPmhResource` -> `OaiPmhSyncResource`.

A name that a unit imports but does not define is left alone, so a class of
one client never renames a token of another. The source and test twins of a
unit see the same renames. Beyond the `CORE_CLASS_NAMES` list, you configure
none of this; the generator derives it from the class definitions.

## 4. Update the subpackage `__init__.py` and imports

Import both variants from the subpackage root:

```python
from ._async.client import OpenAlexClient
from ._async.resources import WorksResource
from ._sync.client import OpenAlexSyncClient
from ._sync.resources import WorksSyncResource
```

In-repo code imports the core from the package root (`from bibliofabric import
BaseApiClient`), never `bibliofabric.client`.

## 5. Generate and verify

Run from the repository root:

```bash
uv run python scripts/unasync.py    # writes/refreshes every _sync/ twin
uv run ruff format --check && uv run ruff check
uv run pytest packages/bibliofabric/tests/<client>
uv run python scripts/unasync.py --check   # what CI and pre-commit run
```

Tests live in `tests/<client>/_async/` and must not import `asyncio` either;
write concurrency tests with `run_bounded` and the `_concurrency` primitives
so that the generated `tests/_sync/` copy runs unchanged. A test that only makes
sense for the sync variant (for example calling the sync client inside a
running event loop) lives in `tests/<client>/` outside `_async/` and is not
generated. The `tests/_sync/` copies are not committed: the root
`conftest.py` regenerates them before every pytest run, and `--check` does
not look at them.
