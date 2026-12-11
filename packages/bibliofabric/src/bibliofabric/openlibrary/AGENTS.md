# bibliofabric.openlibrary: Project Guide

The Open Library client (`bibliofabric.openlibrary`) is an async +
generated-sync Python client for the Open Library read API
(`https://openlibrary.org`), a public catalog of books with no key.

## Architecture

One generic framework layer (bibliofabric) plus an Open Library overlay.
Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins (`OpenLibrarySyncClient`,
`WorksSyncResource`, and so on).

| File(s) | Role |
|---|---|
| `_async/client.py` | `OpenLibraryClient(BaseApiClient)`. No credentials. Keyword-only `mailto=` adds the contact address to the `User-Agent` (identified requests get the documented 3 requests per second instead of 1). Redirects follow by default because `/isbn/{isbn}.json` redirects to the edition record. `_rate_class` sends covers-host requests to the `covers` rate class. Exposes `works`, `editions`, `authors`, `books`, `subjects`, and `covers` as cached properties. |
| `_async/resources.py` | `OpenLibraryResource[E]`: `_item_path` appends `.json` and `_normalize_id` accepts the bare OLID, the record path, and the full URL. `WorksResource` and `AuthorsResource` search through `_search_path` returning the `/search.json` and `/search/authors.json` routes; `editions(work_id)` and `works(author_id)` page the `entries` list routes through a bound private `_EditionsListResource`/`_AuthorWorksListResource`. `EditionsResource` (path `/books`) and `BooksResource` (path `/isbn`, ISBN-10/13 normalized through `normalize_isbn`) only `get` and `exists`; `SubjectsResource` searches `/search/subjects.json` and `get(name)` reads `/subjects/{name}.json` with the subject slug as id. |
| `_async/covers.py` | `CoversResource`: URL builders (`by_isbn`, `by_cover_id`, `by_edition_olid`, `by_author_id`, and `cover_url()` for a record) and `download(url, dest)` through the core download helper. Builders send nothing; sizes are `S`, `M`, `L`. |
| `dialect.py` | Constants and two `QueryDialect`s: the search dialect (`q`, `page` from 1, `limit`, max 10000) and the entries dialect for the `entries` list routes (`page` from 1, `limit`, default 50). |
| `unwrapper.py` | `OpenLibraryUnwrapper`: `results()` reads `docs` (search) or `entries` (list routes); `total()` reads `numFound`/`num_found`/`size`; `item()` returns the record; `meta()` keeps the envelope minus the records. |
| `filters.py` | `WorkFilters` (title, author, author_key, subject, place, person, time, publisher, language, publish_year, isbn, ia, has_fulltext, public_scan) and `AuthorFilters`/`SubjectFilters` (`q`); all `extra="allow"`. |
| `config.py` | `OpenLibrarySettings` (`OPENLIBRARY_` prefix). Defaults: 1 request per second, 1 concurrent request (the documented anonymous tier), `covers` class at 0.5 requests per second, `follow_redirects=True`. No credentials. |
| `ids.py` | `normalize_olid()` (bare OLID from any spelling) and `normalize_subject_slug()` (lower case, underscores, strips `/subjects/`). |
| `models/` | Pydantic v2 models (`Work`, `Edition`, `Author`, `Subject`, `SubjectWork`, and parts), `extra="allow"`, SafeStr/SafeList. `common.SafeText` flattens text objects (`{"type": "/type/text", "value": …}`) to strings; `common.KeyList` accepts both `[{"key": …}]` and bare strings. The search documents and the full records share one model per resource (search documents carry an extra field vocabulary, all optional). |

## Conventions

- Base URL `https://openlibrary.org`; the covers builders point at the
  separate covers host `https://covers.openlibrary.org` and send
  nothing.

## Upstream facts

- Search (`/search.json`, `/search/authors.json`, `/search/subjects.json`)
  wraps records in `docs` and reports `numFound` (repeated as `num_found`).
  Pages start at 1 with `limit` (the API default is 100); `q` is the query.
- The list routes `/works/{id}/editions.json` and `/authors/{id}/works.json`
  wrap records in `entries` with the total in `size`; they page with
  `page` and `limit`. The author-works route answers HTTP 500 with HTML on
  `offset`.
- Single routes return the record directly. `/works/{id}.json`,
  `/authors/{id}.json`, and `/books/{olid}.json` answer 404 with
  `{"error": "notfound", "key": …}` for unknown ids, which maps to
  `NotFoundError`. `/isbn/{isbn}.json` redirects (302) to the edition
  record and 404s with an HTML page for an unknown ISBN.
- `/subjects/{name}.json` always answers 200; an unknown subject carries
  an empty `works` list and `work_count` 0.
- Rate limits (documented at `openlibrary.org/developers/api`): 1 request
  per second anonymous, 3 per second for requests whose `User-Agent`
  names the application and a contact address. The covers service is a
  separate host with its own limits. Bulk data belongs in the monthly
  dumps, not the API.
- Edition records carry `created`/`last_modified` as `{"type":
  "/type/datetime", "value": "…"}`; work records in the works-of-subject
  list carry authors as `[{"key": …, "name": …}]`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates
the sync twins under `tests/_sync/` before every pytest run, and they are
not committed. Tests use pytest-httpx with trimmed real payloads in
`tests/fixtures/`; settings pass `_env_file=None` and the client has no
credential fields. The example scripts in
`packages/bibliofabric/examples/openlibrary/` are the live checks.
