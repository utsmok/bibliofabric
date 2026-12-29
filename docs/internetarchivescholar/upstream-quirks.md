---
title: "Internet Archive Scholar upstream quirks"
---

# Upstream quirks

Behavior of the live fatcat catalog of Internet Archive Scholar
(`https://scholar.archive.org/api/fatcat/v2`) and of the Wayback Machine
(`https://web.archive.org`), with the date of each check. Unless a line
names another date, the check ran on 2026-12-29.

## The route list

`https://scholar.archive.org/api/fatcat/v2/openapi.json` answers an
OpenAPI 3.1.0 document (title `NinjaAPI`, 47 paths, no server entry). It
lists every route, the parameter enums, and component schemas for the
entities. A path without the `/api/fatcat` prefix
(`https://scholar.archive.org/v2/release/lookup`) answers an HTML 404; the
routes live under `/api/fatcat/v2/` only.

Read routes (no key): `health`; `release/lookup` (`id_type` one of `doi`,
`pmid`, `pmcid`, `wikidata_qid`, `core_id`, `ark`, `arxiv`, `dblp`,
`doaj`, `hdl`, `isbn13`, `jstor`, `mag`, `legacy_ident`);
`release/lookup/fulltext` (same `id_type` set); `release/{ident}`,
`/container`, `/work`, `/files`, `/contribs`, `/webcaptures`;
`work/lookup` and `work/{ident}`, `work/{ident}/releases`;
`container/lookup` (`issnl`, `issne`, `issnp`, `wikidata_qid`,
`legacy_ident`), `container/{ident}`, `/releases`, `/stats`,
`/preservation_by_year`, `/preservation_by_volume`,
`/preservation_by_type`; `creator/lookup` (`orcid`, `legacy_ident`),
`creator/{ident}`, `/releases`; `file/lookup` (`sha1`, `sha256`, `md5`,
`legacy_ident`), `file/{ident}`, `/releases`; `webcapture/lookup`,
`webcapture/{ident}`, `/release`; `changelog/{releases,creators,containers,
works,files,webcaptures}` (`start`, `window` default `P1D`); `stats`.

Write routes (header `X-API-Key`): `POST` and `PUT` of every entity, the
bulk creates (`/releases`, `/containers`, `/creators`, `/files`,
`/webcaptures`), every `DELETE`, and `POST /file/{ident}/url`.

## The full-text route answers 302

`GET /release/lookup/fulltext?id_type=doi&id_value=10.1371/journal.pone.0000308`
with `Accept: application/json`, redirects not followed, answers HTTP 302
with an empty body and
`Location: https://web.archive.org/web/20171112043533/https://core.ac.uk/download/pdf/12211618.pdf`.
The same capture answered on 2026-11-21. The `Location` is the answer, so
a client must not follow the redirect.

The `Location` can already carry the raw modifier: PMCID `PMC4221854` and
PMID `23903748` answered
`https://web.archive.org/web/20250702210425id_/https://static-content.springer.com/esm/art%3A10.1038%2Fnature12373/MediaObjects/41586_2013_BFnature12373_MOESM63_ESM.pdf`.
That target is a supplementary file of the article, not the article PDF:
a capture is whatever the Archive crawled under the release.

## The two 404s of the full-text route

Told apart only by the `message` of a JSON body with
`content-type: application/json; charset=utf-8`:

| Request | Body | Client error |
|---|---|---|
| `id_type=doi&id_value=10.1021/acs.jmedchem.4c00001` | `{"message": "no release found with doi of 10.1021/acs.jmedchem.4c00001"}` | `ReleaseNotFoundError` |
| `id_type=doi&id_value=10.1016/j.cell.2024.01.001` | `{"message": "no fulltext for doi:10.1016/j.cell.2024.01.001"}` | `NoFulltextError` |
| `id_type=pmid&id_value=99999999999` | `{"message": "no release found with pmid of 99999999999"}` | `ReleaseNotFoundError` |
| `id_type=arxiv&id_value=1706.03762` | `{"message": "no release found with arxiv of 1706.03762"}` | `ReleaseNotFoundError` |

The first message names the identifier type with `of`, the second with a
colon. Measured 2026-11-21 (the DOI pair) and 2026-12-29.

## DOIs are lower-cased

The lookup routes are case-sensitive and the catalog stores DOIs in lower
case. `10.1371/JOURNAL.PONE.0000308` answers the full-text route with 404
`no release found with doi of 10.1371/JOURNAL.PONE.0000308`, while the
lower-case spelling answers 302. Measured 2026-11-21 and 2026-12-29.

## The entity lookups answer the entity, not a redirect

`GET /release/lookup?id_type=doi&id_value=...`, `container/lookup`,
`creator/lookup`, `file/lookup`, and `work/lookup` answer HTTP 200 with the
entity body, the same bytes as the entity's own route (checked for
`container/lookup` against `container/{id}`). A bare `release/lookup`
without both parameters answers 422
`{"detail": [{"type": "missing", "loc": ["query", "id_type"], "msg": "Field required"}, ...]}`.
An `id_type` outside the enum answers 422 with `Input should be 'doi',
'pmid', ...` in `detail[0].msg`.

## The misses of the entity routes

| Request | Body |
|---|---|
| `GET /release/lookup?id_type=doi&id_value=<unknown>` | `{"message": "no release found with doi of <X>"}` |
| `GET /release/00000000-0000-0000-0000-000000000000` | `{"message": "no release with id 00000000-0000-0000-0000-000000000000"}` |
| `GET /work/00000000-0000-0000-0000-000000000000` | `{"message": "no work with id 00000000-0000-0000-0000-000000000000"}` |
| `GET /container/00000000-0000-0000-0000-000000000000` | `{"message": "no container with id 00000000-0000-0000-0000-000000000000"}` |

## `legacy_ident` is base32 of the uuid

`work/lookup` accepts only `id_type=legacy_ident`; every other value
answers 422 `Input should be 'legacy_ident'`. The ident is the lower-case
RFC 4648 base32 spelling of the entity's 16 uuid bytes, 26 characters
without padding: `duey2uzvnfce5k3tqmetrpi4we` and
`1d098d53-3569-444e-ab73-830938bd1cb1` name the same work, and
`release/lookup?id_type=legacy_ident` accepts the same spelling.

The server decodes the whole string as base32, so `w` + 25 `a` answers
`no work with id b0000000-0000-0000-0000-000000000000`. The 27-character
form with the type prefix of the old fatcat idents (`wduey2uzvnfce5k3tqmetrpi4we`)
answers HTTP 500 with an HTML page (`Server Error (500)`).

## HEAD answers 405

`HEAD /release/{id}` answers 405 with `Allow: GET, DELETE`. `exists()`
reads the record with `GET`.

## The list routes

Every list answers `{"items": [...], "count": <total>}`, where `count` is
the total across pages (the releases of the placeholder container
`8d1db7a8-e989-4ed9-b483-04eedd5bb099` with `limit=3` answered 3 items
with `count: 6`). The documented defaults are `limit=100` (minimum 1) and
`offset=0`; `show_hidden` is a boolean defaulting to false.

- `release/{id}/files` embeds the full release records in every file (43 KB
  for three files of the PLoS ONE release).
- The six changelog feeds return at most 50 items per window:
  `changelog/releases?limit=200` and `changelog/works?limit=120` both
  answered 50 items with `count: 50`.
- Two lists answered nothing within the timeout: the releases of the
  container PLoS ONE (283,135 releases per its stats route) at 30 s and
  again at 60 s, and the releases of the creator Josiah Carberry at 60 s,
  both with `limit=3` or `5`. `limit` does not bound the server work.

## `health` and `stats`

`GET /health` answers 200 with an empty body. `GET /stats` answers
`{"release": {"total": 0, "refs_total": 0}, "papers": {...},
"container": {"total": 224112}}`: the release total reads 0 without a
key. `container/{id}/stats` answers counts (`total`, `in_web`,
`in_kbart`, `is_preserved`, `preservation: {bright, dark, none, total}`,
`release_type: {...}`).

## The Wayback Machine

The fetchpdf project measured the Wayback Machine on 2026-11-21; the
client sweep repeated the first two checks on 2026-12-29.

- The raw form of a capture
  (`https://web.archive.org/web/20171112043533id_/https://core.ac.uk/download/pdf/12211618.pdf`)
  requested with nothing but a `User-Agent` (and the default `Accept: */*`)
  answers 200 `application/pdf`, 87,963 bytes starting with `%PDF-1.4`,
  with `x-archive-orig-*` headers and a `memento-datetime`.
- The plain capture URL with `Accept: application/json` answers 200
  `text/html`: the Wayback viewer page (8,985 bytes), not the file. The
  Wayback Machine decides between a capture and its viewer by how the
  request looks, and anything that names a representation gets the viewer.
  With `Accept: application/pdf` the plain form returns the viewer too;
  with the default `*/*` it returns the PDF.
- The Wayback Machine throttles by refusing connections: no 429 and no
  `Retry-After`. On 234 captures, at one request per second 125 downloads
  were refused; at one request every 8 seconds 1 of 125. The client keeps
  the `wayback` rate class at 0.125 requests per second.
- Playback of one capture is not dependable enough to ask once: one
  escholarship.org capture answered 404 and 200 by turns (2026-11-21).

## Licence

The fatcat metadata is in the public domain. A capture is an archived copy
of the original file and keeps that file's licence.

## No rate-limit headers

Every answer of `scholar.archive.org` carries `server: nginx` and security
headers (`x-frame-options`, `x-content-type-options`, `referrer-policy`,
`cross-origin-opener-policy`) and no `x-rate-limit-*` or `retry-after`.
