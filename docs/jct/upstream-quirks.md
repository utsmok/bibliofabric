---
title: JCT upstream quirks
---

# JCT upstream quirks

Where the live exports of 2026-12-09 differ from what the pages at
`journalcheckertool.org` document.

## The agreement data has no JSON route

The [API docs](https://journalcheckertool.org/apidocs) document four JSON
routes, and every one of them is a compliance query for one
journal-funder-institution combination. The client's `calculate()`
(see [the calculate route](index.md#the-calculate-route)) calls the first
of them; the other three stay unused:

| Route | Answer |
|---|---|
| `GET /calculate?issn=&funder=&ror=` | the full compliance calculation with per-route results and cards |
| `GET /ta?issn=&ror=` | the transformative-agreement check for one ISSN and ROR pair; the `log` of a hit carries the `ta_id` (ESAC ID) and `end_date` |
| `GET /tj/{issn}` | whether one ISSN is a transformative journal (a plain-text `TJ Not Found` with HTTP 200 when it is not) |
| `GET /funder_language/{funder}[/{lang}]` | the language pack of one funder |

The agreement index and the per-agreement sheets exist only as CSV
exports. The `ta_search` route that backs the site's own
[search page](https://journalcheckertool.org/ta-search) returns agreement
stubs (`jct_id`, `esac_id`, `end_date`, `data_url`) for a known ISSN or
ROR, answers `[]` without a query, and carries no `Relationship`,
`C/A Only` or `Last Reviewed` fields, so it cannot replace the index.

## The index lists one row per relationship group

The page documents the `Relationship` column as "a short name for that
relationship" for agreements "where the TA defines multiple classes of
relationship between institutions and journals". On 2026-12-09 the live
index held 605 rows for 547 ESAC IDs: 38 agreements list twice or three
times with relationship names such as `Hybrid & OA` and `Nature`, each
row pointing at its own sheet. 511 of the 605 rows leave the column
empty. journal-browser's harvest dedupes by ESAC ID and therefore reads
only the first sheet of such an agreement; the client returns every row
and leaves the dedupe to the caller.

## One index row has no sheet

`iop2026tubitak` (verified 2026-12-09) carries `End Date` and
`Last Reviewed` but an empty `Data URL`. A sheet fetch for it raises
`ConfigurationError`. Skip index rows without a `Data URL` before
fetching.

## Sheets carry a duplicated header column

Agreement sheets exported from a source with a duplicated header column
name the copy with a pandas-style suffix: the `asme2025delft` sheet
ships `Journal Name.0` where `Journal Name` is expected. When the plain
column is absent, the reader fills it in from the suffixed one; an
exact column always wins.

## Sheet rows pair one journal half with an institution half

The page says to split the sheet between columns 5 and 6. In practice a
row carries a journal half, an institution half, or both: the
`iwa2024eifl` sheet pairs its 15 journals with the institutions on the
first rows and lists its remaining 153 institutions on rows with an
empty journal half. Count journals and institutions independently per
row, the way `harvest/jct.py` of journal-browser does.

## Every row is a verbatim string

Dates arrive as ISO strings (`2026-12-31`) or as empty strings, the
`C/A Only` column holds `yes` for every live row, ROR IDs arrive as
full URLs (`https://ror.org/02e2c7k09`), and a journal without a print
ISSN leaves that cell empty. The models keep every cell verbatim;
parsing dates, normalizing ISSNs and judging `ca_only` stay with the
caller.

## Redirects and throttling

Google answers every published-CSV request with a `307` redirect to a
`googleusercontent.com` host that serves the body, so `follow_redirects`
defaults to `True` in `JctSettings` (the core default is `False`).
Google throttles bursts of published-CSV fetches; journal-browser's
harvest paces the same load at about one request per second with jitter,
and the client paces at one uniform request per second by default with
jittered exponential retries on `429`/`5xx` and `Retry-After` honoured.

## No rate limit is documented

The published-CSV routes document no rate limit. The client's defaults
(one request per second, concurrency 2) mirror the DOAJ and HK-dir
clients, which also face undocumented shared quotas.
