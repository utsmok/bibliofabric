---
title: "PMC upstream quirks"
---

# Upstream quirks

Behavior of the live PMC ID Converter and Open Data bucket that shapes how
the client works, with the
[ID Converter API documentation](https://pmc.ncbi.nlm.nih.gov/tools/id-converter-api/)
(last modified 2025-06-10) and the `README.txt` of the bucket (last modified
2026-09-01) as the references. Every fact below was measured on 2026-12-29
unless another date is named.

## ID Converter

### One request takes 200 ids, and 201 lose the whole batch

The `ids` parameter takes at most 200 values. A request with 200 PMCIDs
answered `status: ok` with 200 records. The same request with one id more
answered HTTP 400 with `{"status": "error", "errors": [{"message": "Your
maximum number of identifiers for query param `ids` is 200.", "code":
"invalid"}]}` and no `records`; the body echoes the whole `ids` string. No
record of the batch is served. `ArticlesResource` caps every chunk at 200,
so a caller cannot reach this answer; a `batch_size` above 200 is clamped.

### `idtype` accepts four values, not `accid`

`idtype=accid` answers HTTP 400 with `invalid_choice`: "use one of:
('pmcid', 'pmid', 'mid', 'doi', 'auto')". The client sends one of the four
for every request. `pmcid` lets bare digits stand for a PMCID; without the
parameter bare digits are PMIDs, because the two share their number space.

### One id type per request

`ids=PMC7611378,27102758` answers HTTP 400 with `invalid_pmcids`. A single
malformed value (`not-an-id`) rejects the whole request the same way; it is
not reported per record. The client raises `ConfigurationError` for a batch
that mixes types before it sends anything.

### A miss is HTTP 200 with an error record

`ids=PMC99999999` answers `status: ok` and one record:
`{"pmcid": "PMC99999999", "requested-id": "PMC99999999", "status": "error",
"errmsg": "Identifier not found in PMC"}`. The record echoes the requested id
as `pmcid`, so a client that reads `pmcid` alone would report a hit. The
client drops records that carry `errmsg` from `batch_get()` and raises
`NotFoundError` from `get()`.

### `tool` and `email` are requested, not required

Without them the converter answers normally and puts "query param `email` is
missing." and "query param `tool` is missing." into `request.warnings`. The
client sends both by default and keeps the warnings in
`client.articles.last_warnings`. The route documents no API key; the
E-utilities key does not apply.

### `pmid` is a number, and `response-date` is not UTC

In the JSON output `pmid` is a number (`27102758`); the model stores it as
text. `response-date` read `2026-12-28 20:16:53` while UTC was
`2026-12-29 01:16`, so it is a local time of the server; the client keeps it
as text in the envelope metadata and parses nothing from it.

### The route ends in a slash

`.../api/v1/articles?ids=...` (no slash) answers 301 to the same URL with
`/articles/`. The client's base URL has no trailing slash and the resource
joins it with an empty path, which produces the slashed route.

### The old URL redirects

`https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/?ids=PMC7611378&format=json`
answers 301 to
`https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/?ids=PMC7611378&format=json`
and keeps the query string. A request to the old URL costs one extra round
trip. fetchpdf measured the same redirect before 2026-12-28 and recorded
that 48.7 percent of 1023 DOIs of a clinical corpus resolved to a PMCID in
six calls.

### Records keep the requested order and spelling

A batch of 200 came back in the order it was sent, and `requested-id` repeats
each id exactly as the client sent it (a DOI in the case the client used).
`pmid` was absent on 15 of the 200 records and `doi` on 21; the converter
omits a field rather than sending null. The client keys results by the id it
sent, which is the normalized spelling of the one the caller passed.

### `versions=yes` adds a list per record

`ids=PMC10000338&versions=yes&showaiid=yes` answers one record with `aiid`
(a number) and `versions`, a list of `{"aiid", "pmcid": "PMC10000338.1",
"doi", "current": false}` entries, one per version; an author manuscript
version adds `mid`. The documented embargo attributes (`live`,
`release-date`) appear in the XML examples; no embargoed article was in the
sample, so the client leaves them to the model's `extra` fields.

## Open Data bucket

### The bucket is anonymous and has no short index

`GET https://pmc-oa-opendata.s3.amazonaws.com/?list-type=2&delimiter=/`
answers without a credential or a signed request (`Server: AmazonS3`). The
root is not a short list: the first page holds 1000 common prefixes, all
per-record folders (`PMC10000000.1/` to `PMC10000996.1/`), and is truncated.
About 8 million article versions sit at the root, one folder each. With
`start-after=PMC99999999.9` three entries follow them: the prefixes
`inventory-reports/` and `metadata/`, and the object `README.txt`
(14,524 bytes, last modified 2026-09-01).

Keys sort as text, so a numeric id range is not contiguous:
`metadata/PMC13900.1.json` comes before `metadata/PMC13900000.1.json`. A
page of 1000 keys costs about 307 KB, and the whole `metadata/` prefix is
millions of keys. The client therefore wraps the per-record routes only.

### The large CSV list is the daily inventory

`inventory-reports/pmc-oa-opendata/metadata/` holds one folder per day
(32 folders, from `2026-11-28T01-00Z/` onwards, on 2026-12-29) and a
`hive/` prefix. Each folder has a `manifest.json` whose `files[].key` names
11 CSV parts of 19 to 33 MB each (`fileSchema`: `Bucket, Key,
LastModifiedDate, ETag`), one row per manifest object. The README says the
inventory is regenerated daily, lags the bucket, and is kept 30 days. The
client does not read it.

### The per-record listings

| Request | Answer |
|---|---|
| `?list-type=2&prefix=PMC11370360.&delimiter=/` | The common prefixes `PMC11370360.1/` and `PMC11370360.2/`; no `Contents`. |
| same for `PMC99999999.` | HTTP 200, `KeyCount` 0: an article outside the bucket is an empty listing. |
| `?list-type=2&prefix=PMC10009402.1/&max-keys=5` | 5 objects, `IsTruncated` true, a `NextContinuationToken`. |
| same with `continuation-token=<token>` | The remaining 3 objects, `IsTruncated` false. |
| `GET /PMC10009402.1/` | 404 `NoSuchKey`: a folder name is a key prefix, not an object. |
| `GET /metadata/PMC1.1.json` of a version that does not exist | 404 `NoSuchKey`; the client raises `NotFoundError`. |

Every object carries `Key`, `LastModified` (UTC, with milliseconds),
`ETag` (the md5 in double quotes), `ChecksumAlgorithm` `CRC32`,
`ChecksumType` `FULL_OBJECT`, `Size`, and `StorageClass` `STANDARD`. The
ETag of `PMC1817752.1/PMC1817752.1.pdf` equals the `md5` of the manifest's
`pdf_url`.

### The manifest URLs carry the md5

Every URL in a manifest has the shape
`s3://pmc-oa-opendata/PMC<n>.<version>/<name>?md5=<32 hex>`, and the README
says so: "All S3 URLs in the JSON include the MD5 digest of the object in
form of a URL parameter, md5." The bucket serves the same key over HTTPS at
`https://pmc-oa-opendata.s3.amazonaws.com/<key>`; the `md5` parameter must
not be sent along. The client strips it, and checks the downloaded file
against it.

Of 81 manifests read on 2026-12-29: `pdf_url` was absent on the 10 author
manuscripts and `media_urls` absent on 12; `license_code` was `CC BY` (48),
`CC BY-NC` (11), `TDM` (10), null (5), `CC BY-NC-ND` (4), `CC BY-NC-SA` (2),
`CC0` (1); `pmid` was null on 6 and `doi` null on 9 (the `PMC5xxxxxx`
records carry neither); `is_retracted` was false on all. The order of
`pdf_url`, `text_url`, and `xml_url` varies between manifests. The JSON
manifest also has a `mid` field (the `NIHMS` id of an author manuscript),
which the README does not list.

### The legacy FTP files are gone

fetchpdf's notes record that the `oa.fcgi` service still returned
`ftp://ftp.ncbi.nlm.nih.gov/pub/pmc/oa_package/...` links that answered 404
over FTP and HTTPS (the checks in that fetchpdf module are dated
2026-07-29), and that a readme dated 2026-04-10 announced the removal of all
legacy FTP files for August 2026.
The bucket `README.txt` of 2026-09-01 describes only the S3 layout
and names no FTP service. This client does not wrap `oa.fcgi`, the FTP
files, or the legacy `oa_comm` and `author_manuscript` prefixes; the
per-record folders and the inventory replaced them. These dates come from
fetchpdf's measurements, not from a request of this client's sweep.
