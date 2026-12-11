# bibliofabric.jct: Project Guide

bibliofabric.jct is an async + generated-sync Python client for the
published transformative-agreement data of the cOAlition S Journal Checker
Tool (JCT): the agreement index and one journal-and-institution sheet per
agreement, both CC0 CSV exports of published Google Sheets.

## Architecture

One generic framework layer (bibliofabric) plus a JCT overlay. Async I/O
modules under `_async/` are the single source of truth; `scripts/unasync.py`
generates the `_sync/` twins (`JctSyncClient`, `AgreementsSyncResource`,
`SheetsSyncResource`):

```
JctClient / JctSyncClient
 ├─ agreements   # the Transformative Agreement Index: list, download
 └─ sheets       # one agreement sheet per Data URL: fetch, download
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `JctClient(BaseApiClient)`. No credentials; base URL `https://api.journalcheckertool.org`, to which the client sends nothing today (see below). Default `NullUnwrapper`; `_default_headers` sends `Accept: text/csv, */*`. Exposes `agreements` and `sheets` as cached properties. |
| `_async/resources.py` | Two plain classes over `BaseApiClient` (no `Resource[E]`: the exports are single files, not paged JSON routes). `AgreementsResource.fetch()` fetches `JCT_INDEX_URL` and returns an `AgreementIndex` (`url`, `content` bytes, validated rows); `list()` reads its rows from `fetch()`, so both are one request; `sheets.fetch(url)` returns an `AgreementSheet` with `content` (exact bytes) and `rows` from one request. Both resources pass sheet URLs as absolute URLs, which `BaseApiClient._resolve_url` forwards unchanged; `download()` goes through the core atomic download. Every fetch sets `follow_redirects=True` explicitly, like the core `download()` does, because Google answers with `307`. |
| `models.py` | `AgreementIndex` (`url`, `content: bytes`, `rows`), `AgreementIndexEntry` (the six documented index columns), `AgreementSheetRow` (the nine documented sheet columns), `AgreementSheet` (`url`, `content: bytes`, `rows`). Every CSV field is a verbatim `str` with alias to the wire column and default `""`: empty cells stay empty, dates stay strings, ROR IDs stay URLs. Parsing and normalization stay with the caller. |
| `sheet_csv.py` | The readers. `_iter_csv_rows` decodes (`utf-8-sig`, `errors="replace"`), checks the required columns, pads short rows, drops overlong ones, skips fully empty rows, and validates each record with `validate_model`. `iter_index_rows` requires the five columns journal-browser checks (`Relationship` is read but optional); `iter_sheet_rows` additionally renames a pandas-style `<Required>.<digits>` header cell (`Journal Name.0`) to the plain column when the plain one is absent. Missing columns or a headerless body raise `ValidationError` with the raw header attached. |
| `dialect.py` | `JCT_API_BASE_URL` (the documented JSON API host, unused today) and `JCT_INDEX_URL` (the published index CSV the transformative-agreements page links). |
| `config.py` | `JctSettings(BaseApiSettings)`, env prefix `JCT_`. Defaults: 1 request per second, concurrency 2 (the published-CSV routes document no rate limit; journal-browser paces the same load at one per second with jitter), `follow_redirects=True` (Google `307`s to a `googleusercontent.com` host; the core default is `False`). |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |

## Conventions

- Base URL `https://api.journalcheckertool.org`, to which the client
  sends nothing today: the index and the sheets are absolute
  published-CSV URLs (`JCT_INDEX_URL` and the index rows' `Data URL`).

## Upstream facts (verified live on 2026-12-09)

- The index held 605 rows for 547 ESAC IDs. 38 agreements list several
  rows under different `Relationship` values (`Hybrid & OA`, `Nature`,
  ...), each with its own sheet URL. 511 rows leave `Relationship`
  empty. One row (`iop2026tubitak`) has no `Data URL`.
- The documented JSON routes (`/calculate`, `/ta`, `/tj/{issn}`,
  `/funder_language/{funder}`) are per-query compliance checks; none
  serves the index or the sheets. The site's own search page uses an
  undocumented `ta_search` route that returns agreement stubs
  (`esac_id`, `end_date`, `data_url`) for a known ISSN or ROR and `[]`
  without one, so it cannot replace the index either.
- Sheets carry the nine documented columns; the `asme2025delft` sheet
  names the journal column `Journal Name.0`. Rows pair a journal half
  (columns 1-5) with an institution half (columns 6-9), and either half
  can be empty: the `iwa2024eifl` sheet pairs 15 journals with the
  institutions on the first rows and lists its remaining 153
  institutions with an empty journal half. ROR IDs are full URLs,
  `C/A Only` is `yes` on every live index row, and most rows leave the
  print ISSN and both `Last Seen` dates empty.
- Google answers every published-CSV request with a `307` redirect and
  throttles bursts of them; sheets are small (the largest of a 14-sheet
  sample was 2171 rows / 137 KB), so reading one sheet into memory is
  fine.

## Testing

`tests/jct/_async/` is the source of truth; the root `conftest.py`
generates the `_sync/` twins before every pytest run, and they are not
committed. pytest-httpx responses are registered in request order
without URLs: a `307` with a `Location` header, then the CSV body, so
the redirect hop is part of what the tests pin. Settings are built with
every field explicit and `_env_file=None`. The fixtures under
`tests/jct/fixtures/` are verbatim exports fetched on 2026-12-09 (the
index header plus four rows including a relationship-group duplicate
and the URL-less row, the `asme2025delft` sheet with its suffixed
header, and the `iwa2024eifl` sheet); the data is CC0. The pure reader
and model tests live at `tests/jct/` level and run once;
`test_sync_in_event_loop.py` covers the sync client inside a running
loop and is not copied by the generator.

## Known gaps

- The JSON compliance routes are not wrapped: this client is the
  agreement data, and the routes do not serve it.
- `ta_search` is not wrapped (undocumented, and it cannot enumerate the
  index).
- No `iterate()` on the index: it is one file of about 600 rows and
  returns as a list.
- Row values are never normalized or parsed; callers strip, parse
  dates, normalize ISSNs, and judge `ca_only` themselves.
