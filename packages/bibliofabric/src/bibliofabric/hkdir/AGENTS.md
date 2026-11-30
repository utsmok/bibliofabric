# bibliofabric.hkdir: Project Guide

bibliofabric.hkdir is an async + generated-sync Python client for the DBH
kanalregister API on `kanalregister.hkdir.no`, which serves the
publication-channel tables 850 to 853 of the Norwegian Register for
Scientific Publication Channels.

## Architecture

One generic framework layer (bibliofabric) plus a kanalregister overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`HkdirSyncClient`,
`PublishersSyncResource`, and so on):

```
HkdirClient / HkdirSyncClient      # _async/client.py -> _sync/client.py
 ├─ publishers                     # table 850, Publisher
 ├─ journals                       # table 851, Journal
 ├─ publisher_levels               # table 852, PublisherLevel
 └─ journal_levels                 # table 853, JournalLevel
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `HkdirClient(BaseApiClient)`. No credentials; base URL `https://kanalregister.hkdir.no/api/krtabeller`. Default `NullUnwrapper`: the JSON query route answers a bare list of records. `_parse_body` reads a 204 no-body answer (zero matches) as an empty list. Exposes the four resources as cached properties. |
| `_async/base.py` | `HkdirResource[E]`: `search_method="POST"`, `_search_path` returns `hentJSONTabellData`, `_build_filter_params` serializes `DbhFilter`/`DbhFilterSet` (or a match-all clause when `None`; raw mappings raise), `_build_search_body` composes the DBH body (`tabell_id`, `api_versjon` 1, `variabler` `["*"]`, `sortBy` `[]`, `filter`). `count = unsupported_operation` (no totals), `batch_size = 0` (no multi-id route), `get()` runs an `item` clause on `id_variabel`, `exists()` goes through `get()`, `first()` drops the core's default `page_size=1` because the dialect has no page-size parameter, `download_csv()` streams `bulk-csv?rptNr=<id>` through the core atomic download, `search_csv()` POSTs `hentCSVTabellData` and yields typed records from the semicolon CSV. The UP028 noqa on the yield loop is load-bearing: the generated sync twin needs it. …
| `_async/resources.py` | The four resource classes; each names its `tabell_id`, `id_variabel`, and `model`. The two level resources stub `get()` (rows are keyed by channel id and year together) and use `Internasjonal tittel` as the match-all variable. |
| `dialect.py` | Base URL, the three route paths, and `HKDIR_DIALECT = QueryDialect()` with every paging parameter `None`: the API has no page, offset, cursor, sort, select, or free-text query parameter and reports no totals. |
| `config.py` | `HkdirSettings(BaseApiSettings)`, env prefix `HKDIR_`, `.env` support. Defaults: 1 request per second, concurrency 2 (HK-dir names no limit; the catalog caps it at 2 per second). |
| `filters.py` | `DbhFilter` (one clause: `variabel`, `filter` kind, `values`, `exclude`) with a `model_serializer` that nests `selection` the way the wire wants, and `DbhFilterSet` (a `RootModel` list of clauses). |
| `models.py` | `Publisher`, `Journal` (shared private `_ChannelBase`), `PublisherLevel`, `JournalLevel` (shared `_LevelBase`). Every field aliases its wire name (`"Tidsskrift id"`, `"ISBN-prefix"`). `extra="allow"` absorbs the per-year `Nivå <year>` columns; the `levels` property gathers them keyed by year and drops JSON-null years. Empty cells become `None`, `"0"`/`"1"` becomes `bool`, and a blank `År` becomes `None` (channels never assessed). |
| `table_csv.py` | `iter_table_csv(path, model)` reads comma-separated `bulk-csv` snapshots row by row; `iter_query_csv(text, model)` parses the `#`-preamble semicolon answers of `hentCSVTabellData`. Bad rows raise `bibliofabric.ValidationError` with the raw row. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |

## Upstream facts (verified live)

- Tables: 850 forlag (about 0.8 MB, 3.4k rows), 851 tidsskrift (about 15
  MB, 40k rows), 852 forlag level per year (2.7 MB, 55k rows), 853
  tidsskrift level per year (36 MB, 632k rows). All four are open data
  under the Norsk lisens for offentlige data (CC BY 4.0); HK-dir/DBH must
  be named as the source.
- The JSON query route answers a bare list; `statuslinje: "J"` would
  prepend a status record with a `status` key, so the client omits the
  key entirely.
- A query that matches no rows answers HTTP 204 with no body. The client
  overrides `_parse_body` to read a 204 as an empty list, so `get()`
  raises `NotFoundError` and `exists()` returns `False`.
- `Sist endret` carries two spellings: `Nov  2 2026  7:49AM` on the query
  routes, `09-Oct-2026 13:50:46` on `bulk-csv`. Models keep the string.
- A filter on an unknown variable answers HTTP 400 with `text/plain`
  echoing the request; a `bulk-csv` request for a table that is not a
  BULK table answers HTTP 501.
- Table 853 `bulk-csv` can exceed the gateway timeout once and succeed on
  a retry.
- `streamCsvData`/`streamJsonData` exist as same-data streaming variants
  and are not wrapped.

## Testing

`tests/hkdir/_async/` is the source of truth; the root `conftest.py`
generates the `_sync/` twins before every pytest run, and they are not
committed. `tests/hkdir/test_models.py` runs once (no I/O) and parses the
verbatim `bulk_850.csv` fixture; its module docstring carries the data
license. Tests use pytest-httpx with responses registered without URLs;
bodies are asserted through `httpx_mock.get_requests()`. Settings are
built with every field explicit and `_env_file=None`.

## Known gaps

- `count()` and `batch_get()` raise `ConfigurationError` everywhere: the
  API reports no totals and has no multi-id route.
- `get()` on the level tables raises: rows have no single-record route.
- `select=` raises `ConfigurationError`: the client always asks for
  `variabler: ["*"]` because the projection vocabulary of the DBH query
  language is not wrapped.
- `streamCsvData`/`streamJsonData` are not wrapped.
- The DBH statistics tables behind `dbh.hkdir.no/api/` (token-gated for
  small counts) are a different API surface and are not wrapped.
