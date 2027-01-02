# bibliofabric.re3data: Project Guide

bibliofabric.re3data is an async + generated-sync Python client for the
re3data API, schema 4.0 (`https://www.re3data.org/api/v40`).

## Architecture

| Path | Contents |
|---|---|
| `_async/client.py` | `Re3dataClient(BaseApiClient)`: base URL `.../api/v40`, `Accept: application/xml`, `_parse_body` dispatches on the root element (`<list>` versus `<r3d:re3data>`) through `decode_xml`, and two resources as cached properties: `repositories` and `repository`. |
| `_async/resources.py` | `RepositoriesResource(Resource[RepositorySummary])` on `repositories`: `search`/`iterate`/`collect`/`first`; `get`, `exists`, `count`, `batch_get` are `unsupported_operation()`. `RepositoryResource(Resource[Repository])` on `repository`: `get`/`exists` inherited (404 raises `NotFoundError`); `search`, `iterate`, `count`, `batch_get` are `unsupported_operation()`. `_search_request` allows unfiltered requests (returning the full catalog) and expands comma-joined array filters into repeated `<name>[]` parameters. `first` drops the base's `page_size=1` default (the route has no page size). |
| `record.py` | `parse_repository_list(root)` and `parse_repository(root)`: element tree to plain dicts; namespaces stripped, attributes behind an `@` prefix, text-plus-attributes elements store text under `"text"`, repeated children collapse into lists. |
| `unwrapper.py` | `Re3dataUnwrapper` over the parsed dicts: `results()` reads `repositories`, `item()` returns the detail dict, `total()` and `next_cursor()` are `None` (no total, no paging), `meta()` is the envelope minus the records. |
| `models.py` | `RepositorySummary`, `Repository`, and 20 nested models (`extra="allow"`, `@`-aliases, SafeStr/SafeList). `_wrap_nested` normalizes single-record-where-list-is-usual elements and bare-text `LocalizedName` values. Dates accept only full `YYYY-MM-DD`; partial dates become `None`. `License` maps three wire key spellings through `AliasChoices`. |
| `filters.py` | `Re3dataFilters`: `countries`, `subjects`, `types` (each one value or a sequence). |
| `dialect.py` | `RE3DATA_API_BASE_URL`, `RE3DATA_DIALECT` (`query_param="query"`, no paging). |
| `config.py` | `Re3dataSettings` (`RE3DATA_` prefix), 2 requests per second, concurrency 1. |

## Conventions

- Base URL `https://www.re3data.org/api/v40` (schema 4.0); the list and
  detail routes are `repositories` and `repository` under it.

## Upstream facts

- The API ships three versions: `v40` (schema 4.0, filters), `v1` (schema
  2.2, no filters at all: query parameters are ignored), and `beta` (schema
  2.2, old filter vocabulary). This client wraps `v40` only.
- `/api/v40/repositories` returns the full catalog at HTTP 200 when called
  without filters, silently ignores unknown filter keys at HTTP 200, and
  serves every match in one response: no paging, no total, `Page.total` is
  `None`.
- Array filters repeat one parameter per value (`countries[]=NZL`);
  comma-joined values match nothing. Repeated values of one filter
  intersect. Countries are ISO 3166-1 alpha-3 (`NZL`), subjects are schema
  4.0 DFG notations (`11204`). About thirty more filters (`dataUploads[]`,
  `pidSystems[]`, and so on) travel through raw `params=`.
- Detail bodies carry partial dates on some records (`1987`); only full
  dates parse, the rest become `None`.
- Every error answers `text/xml` `<response>...`; an unknown id answers 404
  and maps to `NotFoundError`.
- The live route list (`/api/doc.json`): v40 list + detail, beta list +
  detail, v1 list + detail, `/api/opensearch/suggest`, and
  `/api/opensearch/opensearch.xml`. The client covers the two v40 routes.

## Testing

- Offline tests use trimmed real XML payloads in `tests/re3data/conftest.py`
  (`LIST_XML`, `DETAIL_XML`, `MINIMAL_XML`) and pytest-httpx; pure parsing
  tests live in `test_parsing.py`, request-shape tests in
  `tests/_async/test_request_shape.py`.
- Test settings pass `_env_file=None`; the client has no credential fields.
