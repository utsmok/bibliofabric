---
title: "iCite upstream quirks"
---

# Upstream quirks

Behavior of the live iCite API that shapes how the client works, observed
on the deployment at `https://icite.od.nih.gov/api`. Where a quirk affects
bibliofabric.icite, the behavior of the client is noted.

## Missing and malformed PMIDs answer the full dump

A request without the `pmids` parameter, and a request whose value iCite
cannot parse into ids (`pmids=abc`, a path segment such as `/pubs/0` that
is not a positive PMID), answers with the first 1000 publications ordered
by PMID, with status 200. The same fallback serves unknown path segments:
`/pubs/core` and `/pubs/zzzbogus` behave like `/pubs` without parameters.
A client that cannot tell a filtered answer from the dump silently reports
wrong records. bibliofabric.icite accepts bare PubMed ids only and raises
`ConfigurationError` for anything else before sending a request.

## Unknown parameters are ignored

`fields`, `exclude_fields`, `legacy_vs_current`, and `format=xml` answer
with the identical full JSON record set; the current deployment honors none
of them. `format=csv` is the one exception: it returns CSV instead of
JSON. bibliofabric.icite sends no such parameters and reads JSON only, so
it needs no field selection and no legacy-versus-current switch.

## Batches die on the URL length, not on an id count

The gateway answers 413 (Request Entity Too Large) once the request line
passes about 4 KB, which happens near 450 eight-digit PMIDs; there is no
API-side batch limit. bibliofabric.icite chunks batches at 300 ids per
request, which stays below the limit even for nine-digit PMIDs.

## Unknown PMIDs vanish silently

A batch of 200 PMIDs with two that iCite does not know answers 198
records, with no error entry and no marker. The single-record route is
just as quiet: an unknown PMID answers 200 with `{"data": []}`. iCite has
no "not found" status to read. bibliofabric.icite raises `NotFoundError`
from the empty single-record answer and leaves unknown ids out of batch
results.

## No paging, no search

The route takes PMIDs and nothing else: no query language, no page,
offset, cursor, sort, or page-size parameter. The parameterless answer is
a fixed window of the first 1000 records by PMID, not a listing the client
should expose, so bibliofabric.icite offers only `get()`,
`batch_get_by_pmid()`, and `exists()`.

## Rate limits are undocumented

The API sends no rate-limit headers and NIH publishes no limit. The client
defaults to 2 requests per second and 3 concurrent requests.
