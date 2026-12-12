# opentextbooklibrary agent notes

Architecture notes for working on `bibliofabric.opentextbooklibrary`, the
client for the Open Textbook Library API of the University of Minnesota
(Open Education Network). The OpenAPI 3.0 document is
`https://open.umn.edu/opentextbooks/api-docs/library.yml` (version 1.1); a
copy from 2026-12-12 is at `/tmp/otl_spec/library.yml` on the sweep machine.

## Architecture

- `_async/client.py`: `OpenTextbookLibraryClient(BaseApiClient)` with
  `textbooks` and `subjects` as cached properties. No credentials; every
  request carries `Accept: application/json`. The sync twin is generated.
- `_async/resources.py`: `OpenTextbookLibraryResource` adds the `.json`
  suffix to search and item paths, renames the `licenses` and `formats`
  filters to their `licenses[]` / `formats[]` wire keys, and expands
  comma-joined values into repeated parameters in `_search_request`
  (the re3data pattern).
- `_async/textbooks.py`: `TextbooksResource` with `by_subject()` (binds a
  second instance to the `subjects/{id}` path and calls `search()` on it)
  and `marc()` (a raw `GET textbooks/{id}.marc` returning `str`).
- `_async/subjects.py`: `SubjectsResource` with a paging-free dialect; the
  route serves every subject at once. `get`, `count`, and `batch_get` are
  `unsupported_operation` stubs.
- Pure modules: `config.py` (`OPENTEXTBOOKLIBRARY_` prefix, 2 requests per
  second, concurrency 4), `dialect.py` (`OTL_DIALECT`: `page` param, fixed
  10-record pages, `q`, `order_by`, no page size, no cursor, no select),
  `unwrapper.py` (the `{"data": ..., "links": {...}}` envelope),
  `filters.py` (`TextbookFilters`), `models/`, and `export.py`.
- `export.py` registers the `as_record` adapter: type `book`, authors are
  the contributors credited as `Author`, subject names become keywords,
  ISBNs come from `isbn10`/`isbn13`, and there is no DOI.

## Upstream facts that shaped the code

- A bare `licenses=X` parameter is silently ignored (200 with the
  unfiltered catalog); only `licenses[]=` filters. The client therefore
  always sends the `[]` form, even for one value.
- Unknown query parameters, unknown `order_by` values, and direction
  suffixes are silently ignored, never rejected.
- An unknown `collection_id` slug answers 404 with the HTML error page of
  the reading site, not JSON.
- Pages hold 10 records; a page past the end answers 200 with an empty
  `data` list and a `links.next` URL that keeps counting. Exhaustion is the
  empty page, or `links.total_count` reached.
- Field drift from the OpenAPI document: `accessibility_statement` (not
  `accessibility_summary`), format kind in `type` (not `format`),
  `visible_textbooks_count` inside textbook subject entries,
  `textbook_reviews_count` as integer (spec says string),
  `TextbookPublisher.year` as int on some records and str on others
  (coerced by `_number_to_str`), and the undocumented
  `TextbookContributor.title`.
- `overall_rating` on reviews runs 5 to 10 (half stars doubled).
- MARC: `/textbooks/{id}.marc` serves a plain-text MARC 21 rendering
  (`application/marc`); no MARCXML anywhere (406 with an empty HTML body).
  The `.json` extension pins JSON regardless of `Accept`.
- CSV (`/textbooks.csv`), RSS, and Atom representations exist but are out
  of scope for the client.

## Testing

- Fixtures are trimmed live payloads in `tests/opentextbooklibrary/fixtures/`.
- The request-shape tests assert the `.json` paths, the repeated `[]`
  filter syntax, the guards that raise before sending (`page_size`,
  `select`, `cursor`, `batch_get`), and the page walk that stops on the
  empty page. Note that two identical consecutive mock pages trip the
  core's repeated-page guard: make mock pages carry distinct records.
- `iterate()` is an async generator, so a guard raises only on the first
  `__anext__`; write `pytest.raises` around a comprehension, not the call.
- The full-catalog sweep of 2026-12-12 (about 2000 records, raw payloads in
  `/tmp/opentextbooklibrary_sweep_artifacts/`) validated the models with
  zero failures and every export conversion with zero failures.

## Regenerating twins

`uv run python scripts/unasync.py` from the repository root. The sync twins
of the client, resources, and tests are not committed and regenerate on
every pytest run.
