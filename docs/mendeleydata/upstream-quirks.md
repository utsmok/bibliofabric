---
title: "Mendeley Data upstream quirks"
---

# Upstream quirks

Behavior of the live Mendeley Data public API
(`https://data.mendeley.com/public-api`) and its OAI-PMH repository
(`https://data.mendeley.com/oai`), with the date of the check. The site's
API documentation at `https://data.mendeley.com/api/docs/` carries an
OpenAPI 3.0.3 document of the gateway `https://api.data.mendeley.com`
(263 operations, read 2026-12-29). That document describes a different
surface: every operation inherits an OAuth2 requirement and the gateway
answers 401 without a token. The anonymous public API is the JSON API the
website calls; it has no document of its own.

## Errors arrive in a body with status 200

The API keeps the HTTP status at 200 and writes the error into the body.
Checked 2026-12-28 and 2026-12-29:

| Request | Body |
|---|---|
| `GET /datasets/zzzzzzzzzz` (unknown dataset) | `{"error": {"message": "error - dataset not found", "status": 404}}` |
| `GET /datasets/{id}?version=99` | `{"error": {"message": "error - dataset not found", "status": 404}}` |
| `GET /datasets/{id}/files?folder_id=root&version=99` | `{"error": 404}` |
| `GET /datasets/{id}/files/{unknown_file_id}` | `{"error": 404}` |
| `GET /datasets/{id}/files` without `folder_id` or without `version` | `{"error": 400}` |
| `GET /datasets/{id}/files?folder_id=nofolder&version=1` | `{"error": 400}` |

An unknown folder id answers 400, not 404. The client reads every JSON
answer once and raises the error the body names: `NotFoundError` for 404,
`ConfigurationError` for 400, `WithheldError` for 451 (the OpenAPI
document lists it for an embargoed or blocked dataset; not observed),
`RateLimitError` for 429, `AuthError` for 401 and 403, and `APIError` for
any other status. The error carries the body and the response.

## HEAD answers 200 for an unknown dataset

`HEAD /datasets/{id}` answers 200 with an empty body for an unknown id as
well (2026-12-29). The client's `exists()` reads the record with `GET`
and returns `False` on a 404 body.

## The DOI stays out of the path

The dataset routes take the bare lowercase id. A DOI in the path
(`10.17632%2F<id>.<version>`) answers HTTP 400 `text/plain` `Bad Request`
(2026-12-29). An upper-case id answers the record. `get_by_doi()` splits
the DOI into the dataset id and the version with
`normalize_mendeley_data_doi()` and sends `?version=<version>`; the
versioned DOI `10.17632/<id>.<version>` and the unversioned
`10.17632/<id>` both parse.

## Only the latest record carries files

`GET /datasets/{id}` answers the latest version with `files` across every
folder. `GET /datasets/{id}?version=1` for an older version answers the
record without a `files` key and with `"size": 0` (2026-12-29), while
`GET /datasets/{id}/files?folder_id=root&version=1` lists its files. The
`files` field of the model defaults to `[]`; use `files()` or `iter_files()`
for an older version.

## The single-file route serves the latest version only

`GET /datasets/{id}/files/{file_id}` answers the metadata of a file of the
latest version (`?version=2` and no parameter both work). The id of a file
of an older version answers `{"error": 404}`, with and without the version
parameter (2026-12-29). `file()` therefore raises `NotFoundError` for such
a file; read it from the files list of its version instead.

## The files route ignores `$limit`

`GET /datasets/{id}/files?folder_id=<id>&version=<v>` accepts `$start`
and `$limit` (the website sends `$limit=1000`). `$start` is an offset and
`$limit` changes nothing: on 2026-12-29 a folder of 174 files answered 174
files for `$limit` 5, 100, and 1000, with and without the vendor
`Accept` header, and 74 files for `$start=100`. The answer is a bare array
without a total. `files()` sends neither parameter and returns the whole
folder; the `root` folder id addresses the files outside every folder.

## Folders list a tree

`GET /datasets/{id}/folders/{version}` answers a bare array of
`{"id", "name", "parent_id", "created_date"}` (2026-12-29: 13 folders for
one dataset, all under one parent). `created_date` has no time zone.

## Two routes answer one file URL

`GET /datasets/{id}/files/{file_id}/file_downloaded` and `.../file_viewed`
answer HTTP 200 with `{"status": "OK", "url": "https://...s3..."}`
(2026-12-29), not the 307 the OpenAPI document lists. Both answered the
same object URL for one file. A further call of the download route left
the dataset's download count at 68, the value read before it, so the route
did not add a download at once; the count may update later. `file_url()`
returns the URL and `download_file()` streams it.

## Dates change shape between routes

`versions[].publish_date` is a full timestamp inside the dataset record
(`2026-11-09T15:02:18.025Z`) and a date on the versions route
(`2024-09-24`), both seen 2026-12-29. `MendeleyDataVersion.publish_date`
parses into `datetime` or `date`. `download_expiry_time` carries
nanoseconds and stays a string.

## Not routed on the public API

`GET /datasets` (list), `GET /search`, `GET /datasets/{id}/metadata`,
`GET /datasets/{id}/zip`, `GET /datasets/{id}/zip/file_downloaded`,
`GET /datasets/publics/{id}/folders`, and
`GET /featured-sections/public/sections` answer 404 `text/html`
`Cannot GET /public-api/...` (2026-12-29). The documented versions of
these routes live on the gateway and answer 401 without a bearer token.
Use the OAI-PMH repository to list datasets.

## The website's own API

The dataset pages call `/api/datasets-v2/datasets/{id}?fields=...` on the
same host for a record without files (2026-12-29: 200 with
`fields=repository`, 400 `text/plain` without). The route is undocumented
and the client leaves it alone.

## The OAI-PMH repository

Checked 2026-12-29. `Identify` names the repository `Mendeley Data` with
the admin address `data-queries@mendeley.com`, `earliestDatestamp`
`1971-01-01T11:00:00Z`, and granularity `YYYY-MM-DDThh:mm:ssZ`.
`ListMetadataFormats` offers `datacite`, `oai_datacite`, and `oai_dc`.
`ListSets` answers `noSetHierarchy`. `ListRecords` serves 50 records per
page with a resumption token and identifies records as
`oai:data.mendeley.com/<id>.<version>`. A bad verb answers HTTP 200 with
an `error` element, so the harvester runs with `error_status=None`.

## Embargo

Two datasets of a 50-dataset sample carried an `embargo_date` in the past
(2019-07-29 and 2026-09-30); both answered the record normally with
`available: true` and files (2026-12-29). A dataset under a current
embargo was not found, so the answer for a version under embargo or
moratorium was not checked.

## Rate limit

The source publishes no limit for the public API. The client defaults to
two requests per second.
