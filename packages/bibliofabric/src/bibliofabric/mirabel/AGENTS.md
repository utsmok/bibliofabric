# bibliofabric.mirabel: Project Guide

bibliofabric.mirabel is an async + generated-sync Python client for the
Mir@bel API (`https://reseau-mirabel.info/api`, version 1.6).

## Architecture

One generic framework layer (bibliofabric) plus a Mir@bel-specific overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`MirabelSyncClient`,
`TitresSyncResource`, and so on):

```
MirabelClient / MirabelSyncClient   # _async/client.py -> _sync/client.py
 ├─ titres                           # _async/resources.py (cached_property)
 ├─ revues
 ├─ editeurs
 ├─ acces
 ├─ themes
 └─ mes                              # _async/mes.py (partner routes)
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `MirabelClient(BaseApiClient)`. No credentials required; `partner_key` in settings unlocks the `/mes/` routes and partner-scoped fields. Base URL `https://reseau-mirabel.info/api`. `default_headers` sends `Accept: application/json`. Exposes the six resources as cached properties. |
| `dialect.py` | `MIRABEL_DIALECT` (offset paging in fixed 1000-record windows, `offset_param="offset"`, no page-size, query, sort, or select parameter) and `MIRABEL_UNPAGED_DIALECT` (no paging at all, one complete answer). Also `TITRES_WINDOW_SIZE` and `MAX_FILTER_IDS` (200 identifiers per id-list filter). |
| `_async/resources.py` | `MirabelResource[E]` base with `get()` that follows merged-id redirects by reading the JSON body `{code, nouvelid, url}` (3xx statuses) and re-requesting `nouvelid`, up to three hops. `TitresResource` (search, windows, `batch_get` by comma-joined `id`), `RevuesResource`, `EditeursResource` (plus `by_idref`), `AccesResource` (`by_revue`/`by_titre`, criterion required, partner key passthrough), `ThemesResource` (`search()` for the whole tree plus the three `by_*` anchored routes). Unsupported operations are `unsupported_operation` stubs. |
| `_async/mes.py` | `MesResource`, a plain class (not a `Resource[E]`) like `OaiPmhResource`, for the three partner routes. Requires `MIRABEL_PARTNER_KEY` or a per-call `partner_key=`. Written from the published spec; never called live because no key is available. |
| `unwrapper.py` | `MirabelUnwrapper`: list answers are bare arrays, detail answers bare objects; `total()` and `next_cursor()` always return `None`. |
| `filters.py` | `TitreFilters`, `AccesRevueFilters`, `AccesTitreFilters` (`extra="forbid"`, since unknown query parameters answer 400 upstream). The dialects set `bool_param_style="one_zero"` because the API rejects `true`/`false` booleans with HTTP 400 and expects `1`/`0`. |
| `config.py` | `MirabelSettings(BaseApiSettings)`, env prefix `MIRABEL_`, defaults 1 request per second, concurrency 2 (upstream asks for at most 2 per second), plus `partner_key`. |
| `models/` | Pydantic v2 models (`Titre`, `Revue`, `Editeur`, `EditeurDetail`, `Acces`, `Theme`, `ThemeParRevue`, `Redirection`, `AccesChanges`, nested parts), `extra="allow"`, SafeList/SafeStr. |

## Conventions

- Every answer is bare JSON; no route reports totals, so `count()` is
  `unsupported_operation` everywhere and `Page.total` stays `None`.
- `/titres` answers 1000 records per call; `iterate()` walks `offset`
  windows of 1000 until an empty page (the API reports no totals, and the
  core walk also stops when a page repeats the previous one).
- Boolean filters serialize as `1`/`0` (`bool_param_style="one_zero"` in
  both dialects; `mes.py` formats its plain parameters through the shared
  `serialize_bool` with the same style).
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the repository root (see the root `AGENTS.md`). Package-specific
bits: regenerate sync twins with `uv run python scripts/unasync.py`, run the
suite with `uv run pytest packages/bibliofabric/tests/mirabel`, and verify
against the real API with the scripts in `packages/bibliofabric/examples/mirabel/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the
sync twins in `tests/_sync/` before every pytest run, and they are not
committed. `tests/test_models.py` is hand-written, lives directly under
`tests/`, and runs once. Tests use pytest-httpx with responses registered
without URLs; the outgoing path (asserted without the `/api` prefix) and
params are asserted through `httpx_mock.get_requests()`. Real payload
fixtures live in `tests/fixtures/`, trimmed from live answers.

## Known gaps

- The three `/mes/` routes are wrapped from the published OpenAPI
  description and are unverified: no partner key is available.
- Merged-id redirect bodies (3xx plus `{nouvelid}`) are handled in code but
  no live merged id was found during verification, so the path is covered
  by mocked tests only.
- There is no dump or bulk export; Mir@bel publishes none. Full harvests of
  `/titres` run as windowed searches (about 200 windows for the current
  corpus).
- Platform (ressource) listing exists only as the `ressourceid` filter on
  `/mes/titres`; there is no public route that lists resources.
