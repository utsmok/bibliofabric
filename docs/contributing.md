---
title: "Contributing"
---

# Contributing

The `bibliofabric` repository hosts one distribution: the `bibliofabric` core
and one client subpackage per API (`bibliofabric.openalex`,
`bibliofabric.openaire`, `bibliofabric.crossref`, and more) under
`packages/bibliofabric/`. Requires Python 3.12+ and
[uv](https://docs.astral.sh/uv/).

## Set up your environment

Run everything from the repository root:

```bash
git clone https://github.com/YOUR_USERNAME/bibliofabric.git
cd bibliofabric
uv sync --all-packages --all-groups
uv run pre-commit install
```

The `uv sync` command installs `bibliofabric` in editable mode along with
the `dev` (`pytest`,
`pytest-asyncio`, `pytest-httpx`, `ruff`, `ty`, `unasync`) and `docs`
(`mkdocs`, `mkdocs-material`, `mkdocstrings`) dependency groups. The
`pre-commit install` command installs the hook that runs
`scripts/unasync.py --check` on every commit, so a stale `_sync/` source twin
fails the commit instead of a red CI run.

## Async sources and generated `_sync/` twins

Async modules under `packages/bibliofabric/src/bibliofabric/` (the core and
every client subpackage) and under `packages/bibliofabric/tests/` are the
single source of truth. Never hand-edit generated `_sync/` files.

The twins under `src/` are committed. Regenerate them after an `_async` edit;
the pre-commit hook and CI fail on stale output:

```bash
uv run python scripts/unasync.py            # regenerate every twin
uv run python scripts/unasync.py --check    # fail on a stale or orphaned source twin
```

The twins of the tests are not committed. Git ignores
`packages/bibliofabric/tests/**/_sync/`, and the root `conftest.py`
regenerates them at the start of every pytest run. `uv run pytest` therefore
works on a fresh clone, and a sync test cannot drift from its `_async/`
source.

See [Writing a client with sync support](bibliofabric/authoring-sync.md) for
the sync-twin rules.

## Quality gates

Every pull request must pass the same gates CI runs:

```bash
uv run python scripts/unasync.py --check
uv run ruff check
uv run ruff format --check
uv run ty check packages/bibliofabric/src packages/bibliofabric/tests packages/bibliofabric/examples tests scripts/unasync.py conftest.py
uv run pytest
uv run mkdocs build --strict
```

Useful local helpers:

| Command | What it does |
|---|---|
| `uv run ruff check --fix` / `uv run ruff format` | Apply lint fixes and formatting. |
| `uv run pytest packages/bibliofabric/tests/<client>` | Run one client's offline unit suite (`pytest-httpx`). |
| `uv run pytest tests` | Run the repository-level tests (public exports, `scripts/unasync.py`, docs drift). |
| `uv run pytest -m live_api` | Run live API smoke tests (deselected by default; reads credentials from `.env` files that are git-ignored). |
| `uv run mkdocs serve` | Preview the documentation site locally. |

The `dev` group pins `ty` and `ruff` versions so local checks match CI.

## Conventions

- Use `uv` for all commands (`uv run`, `uv sync`); never bare `python` or `pip`.
- Add type hints on all public signatures; `ty` must pass with zero diagnostics
  and zero suppression comments (`# ty: ignore` / `# type: ignore`).
- Use stdlib `logging` with module loggers (no `loguru`); format debug logs
  with `%s` and redact credentials via `bibliofabric.utils.sanitize_url` and
  `sanitize_headers`.
- Validation failures raise `bibliofabric.ValidationError` with the offending
  payload attached.
- User-facing changes get a Keep a Changelog entry in
  `packages/bibliofabric/CHANGELOG.md`; the site's changelog page
  (`docs/changelog.md`) includes the same file, so one entry covers both.
- Write small, focused, conventional commits (`feat:`, `fix:`, `docs:`,
  `chore:`, ...), short and imperative, with no AI attribution.

## Client subpackages

Every client is a subpackage `bibliofabric.<module>` with its tests in
`packages/bibliofabric/tests/<module>/`. The
[client roster](roadmap/wave-1-libraries.md) lists what each one covers, and
the [deferred list](roadmap/deferred.md) records what each one leaves out.

In a test, build settings with every credential field explicit, for example
`OrcidSettings(_env_file=None, access_token=None)`. The `_env_file=None`
argument stops the `.env` file from loading, but it does not hide variables
that the shell exports, so the suite must pass in both situations.

## Writing documentation pages

The site keeps one page order: the overview (`docs/index.md`), the quick
start, [Using the clients](guide/index.md) (`docs/guide/`), one section per
client, Under the hood (`docs/bibliofabric/`), the roadmap
(`docs/roadmap/`), Migrating (`docs/migration.md`), and Contributing. Add
every new page to `mkdocs.yml`, because a page outside the nav is not part of
the site.

Each page keeps one mode. A client's `index.md` is a tutorial: it shows one
complete runnable async script, then the same calls with the sync client,
then the output the script actually printed in a `text` block, then a table
of what the client offers, then the example scripts, and then links. Guide
pages are how-to pages: their `##` headings name goals, their first code
block is complete, and their later blocks reuse the `client` from that first
block. Quirks pages are explanations. Reference pages hold `:::` blocks only.

Every Python block under `docs/` runs, and every output block shows the
output the script printed. Link to the guide pages instead of repeating
install steps, paging, search, or error handling.

The writing rules that matter most:

- Sentence-case headings, no decorative bold, no emoji.
- No em or en dashes; use a period, "and", or "to".
- Complete sentences with a verb; no fragments or symbol-speak.
- Plain words; avoid "leverage", "robust", "seamless", "landscape",
  "Additionally".

Check the written pages before you open a pull request:

```bash
uv run ruff format docs README.md   # also formats the Python blocks inside Markdown
uv run mkdocs build --strict        # fails on broken links and missing pages
```

## Submit a pull request

1. Branch from `main`.
2. Push your branch and open a pull request against
   [utsmok/bibliofabric](https://github.com/utsmok/bibliofabric).
3. Reference related issues (e.g. `Closes #123`).
