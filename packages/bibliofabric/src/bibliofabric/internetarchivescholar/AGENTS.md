# bibliofabric.internetarchivescholar: Project Guide

The Internet Archive Scholar client (`bibliofabric.internetarchivescholar`) is an async + generated-sync Python
client for the fatcat catalog that Internet Archive Scholar serves at
`https://scholar.archive.org/api/fatcat/v2` (OpenAPI 3.1.0 at `/openapi.json`, read 2026-12-29). A `work` groups
the versions of one paper, a `release` is one version, a `container` is the journal, a `file` is a document that
releases share, and a `creator` is a person. The full-text route answers a Wayback Machine capture URL with HTTP
302. The API needs no key; its write routes need an `X-API-Key` header and are not part of the client.

## Architecture

One generic framework layer (bibliofabric) plus a catalog overlay. Async I/O modules under `_async/` are the
single source of truth; `scripts/unasync.py` generates the `_sync/` twins (`InternetArchiveScholarSyncClient`,
`ReleasesSyncResource`, `WorksSyncResource`, `ContainersSyncResource`, `CreatorsSyncResource`,
`FilesSyncResource`, and `InternetArchiveScholarSyncResource` for the shared base):

```
InternetArchiveScholarClient / InternetArchiveScholarSyncClient   # _async/client.py -> _sync/client.py
 |- releases: ReleasesResource          # _async/resources/releases.py (cached_property)
 |- works: WorksResource                # _async/resources/works.py
 |- containers: ContainersResource      # _async/resources/containers.py
 |- creators: CreatorsResource          # _async/resources/creators.py
 `- files: FilesResource                # _async/resources/files.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `InternetArchiveScholarClient(BaseApiClient)` with `InternetArchiveScholarUnwrapper` and `NoAuth`. No credentials. Keyword-only `mailto=` puts a contact address in the `User-Agent`. `_default_headers` sends `Accept: application/json`. `_rate_class` puts requests to `web.archive.org` in the `wayback` class. `_map_error` turns a 404 whose `message` starts with `no release found` or `no fulltext for` into `ReleaseNotFoundError` or `NoFulltextError` (both `NotFoundError` subclasses from `exceptions.py`), carrying the text the Archive sent. `health()` reads `GET /api/fatcat/v2/health`. |
| `dialect.py` | `INTERNET_ARCHIVE_SCHOLAR_BASE_URL` (`https://scholar.archive.org`), `API_PATH` (`api/fatcat/v2`), `WEB_ARCHIVE_HOST`, the `id_type` sets of the lookup routes (`RELEASE_ID_TYPES`, `CONTAINER_ID_TYPES`, `FILE_ID_TYPES`, `CREATOR_ID_TYPES`, `WORK_ID_TYPES`), `REDIRECT_STATUSES`, `LIST_PAGE_SIZE` (100, the documented default of `limit`), `INTERNET_ARCHIVE_SCHOLAR_DIALECT` (no list route on an entity) and `INTERNET_ARCHIVE_SCHOLAR_LIST_DIALECT` (`limit` + `offset`, one-based pages). |
| `_async/resources/base.py` | `InternetArchiveScholarResource[E]`: `lookup(id_type, id_value, show_hidden=)` on `{path}/lookup` (answers the entity, HTTP 200) with a client-side check of `lookup_id_types`; `get(id, show_hidden=)`; `exists()` through `GET` because `HEAD` answers 405; `_related()` for the container and work of a release; `_page()` for the lists off an entity. `search`, `iterate`, `collect`, `first`, `count` raise `ConfigurationError`. `_ListResource[E]` serves one list route bound through `path=`. |
| `_async/resources/releases.py` | `ReleasesResource` (`api/fatcat/v2/release`): `lookup`, `by_doi` (lower-cases; a resolver URL parses), `by_pmid`, `lookup_fulltext(id_type, id_value)` (302 `Location` -> `FulltextCapture`, not followed), `fulltext(doi=, pmid=)` (asks by the lower-cased DOI, then by PMID only on `ReleaseNotFoundError`), `container(id)`, `work(id)`, `files(id, page=, page_size=, ...)` -> `Page[File]`, `contribs(id, ...)` -> `Page[ReleaseContrib]`, `download_capture(capture_url, dest)` (raw `id_` form, `Accept: */*`, `wayback` rate class, refuses a non-capture URL). |
| `_async/resources/works.py` | `WorksResource`: `lookup("legacy_ident", ident)`, `by_legacy_ident`, `get`, `releases(id, ...)` -> `Page[Release]`. |
| `_async/resources/containers.py` | `ContainersResource`: `lookup` (issnl, issne, issnp, wikidata_qid, legacy_ident), `get`, `releases(id, ...)`. |
| `_async/resources/creators.py` | `CreatorsResource`: `lookup` (orcid, legacy_ident), `by_orcid` (an orcid.org URL parses), `get`, `releases(id, ...)`. |
| `_async/resources/files.py` | `FilesResource`: `lookup` (sha1, sha256, md5, legacy_ident), `get`, `releases(id, ...)`. |
| `_sync/*.py` | Generated sync twins from `_async/*.py`; never edit by hand. |
| `unwrapper.py` | `InternetArchiveScholarUnwrapper`: a list answer is `{"items": [...], "count": <total>}` (`require_list`, `count` is the total across pages); an entity answer is the bare object; no cursor, meta is the envelope minus `items`. |
| `exceptions.py` | `ReleaseNotFoundError` (no release under the identifier; another identifier may find it) and `NoFulltextError` (release known, no archived copy); both subclass `NotFoundError` so existing `except NotFoundError` callers keep working. |
| `wayback.py` | `raw_capture_url(url)` inserts the `id_` modifier of a `web.archive.org/web/<timestamp>/<url>` capture (a non-capture comes back unchanged); `parse_capture(url)` -> `(timestamp, original_url)`; `capture_time(timestamp)` -> aware `datetime` in UTC (a partial timestamp fills with January 1st and midnight). |
| `ids.py` | `legacy_ident(uuid)`: the lower-case RFC 4648 base32 of the uuid bytes (26 chars, no padding), the only `id_type` the work lookup accepts; raises `ConfigurationError` for a non-uuid. |
| `config.py` | `InternetArchiveScholarSettings(BaseApiSettings)`, env prefix `INTERNETARCHIVESCHOLAR_`, `.env` support. Defaults: 1 request per second, concurrency 2, rate class `wayback` at 0.125 requests per second (`WAYBACK_REQUESTS_PER_SECOND`), `uniform_pace_clears_rate_limits = True`. |
| `models/` | Pydantic v2 models (`Release` with `ReleaseExtid`, `ReleaseContrib`, `ReleaseAbstract`, `ReleaseRef`, `ReleaseCitation`; `Container`, `Work`, `Creator`, `File` with `FileUrl`; `FulltextCapture`), `extra="allow"`, SafeList/SafeStr from bibliofabric, datetimes and dates parsed. `Release.doi`/`pmid`/`pmcid` and `Release.extid(id_type)` read the extids; `File.capture_urls` lists the Wayback URLs; `FulltextCapture.captured_at` and `.raw_url`. |

## Conventions

- Base URL `https://scholar.archive.org`; every route is `api/fatcat/v2/<entity>/...`. No authentication for the read routes.
- An entity lookup answers HTTP 200 with the entity itself (not a 302); a miss answers 404 `application/json` `{"message": "..."}`.
- The full-text route answers 302 with a `Location` that is a Wayback capture URL; the two 404 messages are the two misses. DOIs are lower-cased before every lookup (`by_doi`, `fulltext`); `lookup` and `lookup_fulltext` send the value as given.
- The list routes answer `{"items": [...], "count": <total>}` with `limit` (documented default 100, minimum 1) and `offset`; the client maps one-based pages onto the offset and clamps a `page_size` above 100.
- Wayback downloads request the raw `id_` form with `Accept: */*` (never `application/json`, which gets the HTML viewer) in the `wayback` rate class.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits: regenerate sync twins with
`uv run python scripts/unasync.py`, run the suite with `uv run pytest packages/bibliofabric/tests/internetarchivescholar`.
To check behavior against the real API, run the example scripts in `packages/bibliofabric/examples/internetarchivescholar/`.

## Testing

`tests/_async/` is the source of truth; the root `conftest.py` generates the sync twins under `tests/_sync/` before
every pytest run, and they are not committed. Tests without I/O (`test_wayback.py`, `test_parsing.py`) live directly
under `tests/` and run once. pytest-httpx compares query parameters exactly, so every matcher is built with the
`url()` helper of `tests/conftest.py` (absolute URL plus its parameters); a matcher without a query matches only a
request without one. Real payload fixtures live in `tests/fixtures/` and were captured on 2026-12-29.

## Known gaps

- The lists of a large container or a prolific creator time out server-side whatever `limit` says (PLoS ONE, Josiah Carberry; 2026-12-29).
- Webcapture entities and routes, the six changelog feeds, `/stats`, and the four container statistics routes are not wrapped; see `docs/roadmap/deferred.md`.
- A capture is whatever the Archive crawled; `download_capture` does not check that the bytes are a PDF.
