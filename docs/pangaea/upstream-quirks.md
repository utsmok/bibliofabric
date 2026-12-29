---
title: "PANGAEA upstream quirks"
---

# Upstream quirks

Behavior of the live PANGAEA hosts that shapes how the client works, with
the wiki page [Data Access and
Reuse](https://wiki.pangaea.de/wiki/Data_Access_and_Reuse) and
[OAI-PMH](https://wiki.pangaea.de/wiki/OAI-PMH) (last edited 2024-01-29) as
the references. Every fact below was measured on 2026-12-29 in a sweep of
85 requests to `doi.pangaea.de`, `ws.pangaea.de`, and `doi.org`. The sweep
found no embargo in the DataCite sense; PANGAEA calls the state a moratorium
and the last section says what one answers.

## The DOI landing

### One URL, many representations

`GET https://doi.pangaea.de/10.1594/PANGAEA.962980` answers by content
negotiation: `Accept: application/ld+json` gives the schema.org `Dataset`
as JSON-LD with the Croissant 1.0 context
(`application/ld+json; charset=UTF-8`, gzip); `Accept:
text/tab-separated-values` gives the data file; the metadata formats
`application/vnd.pangaea.metadata+xml`, `application/vnd.datacite.datacite+xml`,
`application/vnd.iso19139.metadata+xml`, `application/vnd.nasa.dif-metadata+xml`,
`application/x-bibtex`, `application/x-research-info-systems`, and
`text/x-bibliography` give metadata and citations. Each has a `format`
parameter twin (`metadata_panmd`, `metadata_datacite4`, `metadata_jsonld`,
`citation_bibtex`, `citation_text`, `citation_ris`). A `HEAD` request
answers a `Link` header with `cite-as`, `describedby`, `item`, `author`,
`license`, `type`, and `linkset` relations (signposting). The client wraps
the JSON-LD, the three citation styles, and the data; the other metadata
formats are on the deferred list.

### A lower-case DOI answers 301

`https://doi.pangaea.de/10.1594/pangaea.962980` answers 301 to the
upper-case URL, which costs a round trip. The client builds the upper-case
form itself from every id it accepts.

### An unknown number answers an HTML 404

`PANGAEA.52`, `PANGAEA.1000`, `PANGAEA.5488`, `PANGAEA.50000`, and
`PANGAEA.920000` answer 404 with a 9,975-byte HTML page titled "Dataset not
found" (`text/html;charset=utf-8`). There is no JSON error body. The client
maps it to `NotFoundError`.

### The DOI proxy does not serve this document

`https://doi.org/10.1594/PANGAEA.962980` with `Accept: application/ld+json`
answers 302 to `https://data.crosscite.org/10.1594%2FPANGAEA.962980`, which
answers `application/vnd.schemaorg.ld+json`: DataCite's generic JSON-LD,
built from the DataCite metadata. It has `license`, `spatialCoverage`,
`citation`, `keywords`, `datePublished`, and `publisher`, but no
`distribution`, no `size`, no `isAccessibleForFree`, no `conditionsOfAccess`,
no `variableMeasured`, no `temporalCoverage`, and no `conformsTo`, and its
`@id` lower-cases the DOI (`https://doi.org/10.1594/pangaea.962980`). So
`DoiClient.schema_org()` cannot list a PANGAEA download or flag a moratorium;
read the landing through this client instead.

### One field, two shapes

`creator` is a list of objects for several creators and one object for a
single creator (8 of the 40 records). `citation` is one object (14 records)
or a list (10), `funding` too, and `@reverse.isBasedOn` is one object. The
models wrap a single object into a list. `@type` is a string or a list of
strings. The models keep it as a list.

### Dates and coverage

`datePublished` is `YYYY-MM-DD` or a bare year (`2005`, `1994`), and absent
on unpublished records. `temporalCoverage` is one naive date-time
(`2013-06-04T02:03:00`) or `"<start>/<end>"`, with no time zone.
`spatialCoverage.geo` is `GeoCoordinates` with `latitude`, `longitude`, and
sometimes `elevation` (`"11.0m"`, or a range `"-4620.5m/3810.0m"`), or
`GeoShape` with `box` as `"<south> <west> <north> <east>"`. Of 40 records,
25 had a box, 12 a point, and 3 neither. `description` and `abstract`
carry the same text on 17 of the 24 records that have an abstract;
`keywords` is one string with semicolons.

### There is no size and no checksum in the record

`size` counts `data points` (a table), `datasets` (a publication series), or
`MBytes` (an uploaded file). No field of the record names a byte size or a
checksum of a download. The download host for uploads sends `Content-Length`
and `Accept-Ranges: bytes`, and an `ETag` of the nginx form
(`"6a2a7a17-3c22c4"`), which is not an md5. `download()` therefore checks
nothing afterwards.

## Downloads

### A table, a series, and an upload

A table dataset carries two `distribution` entries: the data as
`?format=textfile` (`text/tab-separated-values`, `@id` `data_matrix.tab`)
and an HTML view as `?format=html` (`text/html`). The textfile answers 200
with `Content-Disposition: attachment; filename=<slug>.tab` and starts with
a metadata header in `/* DATA DESCRIPTION: ... */` comment lines, then a
column header, then rows. A publication series carries one entry,
`?format=zip` (`application/zip`); the zip of `PANGAEA.910198` (7,351 bytes)
holds `datasets/*.tab` for each member and a `summary.txt`. An uploaded file
carries one absolute URL under `download.pangaea.de/dataset/<number>/files/<name>`
(`application/zip` or `application/gzip`).

### The parent series has no textfile

`?format=textfile` on a publication series answers HTTP 400 with an HTML
body ("TEXTFILE format is not available for collections") and, oddly,
`Content-Disposition: attachment; filename=Hollstein-etal_2019.tab`. The
zip is its only download, and `download()` refuses other media types with
`NotFoundError` before any request.

### An unknown format answers 400

`?format=netcdf` answers 400 "Invalid parameter for 'format': netcdf" as
HTML. Only the renditions the record lists exist.

### The moratorium flag

`isAccessibleForFree` is `false` with `conditionsOfAccess: "access rights
needed"` for a dataset under moratorium (`PANGAEA.996035`, published,
licence CC-BY-4.0, a normal `distribution`). Its textfile answers 401 with
`WWW-Authenticate: Bearer realm="https://www.pangaea.de/user/login.php"` and
an HTML body: "To access dataset 996035 you need to be authorized". The
record does not say when the moratorium ends; the `pan_md` metadata carries
`<md:entry key="moratoriumUntil" value="2027-01-31"/>`. The wiki documents a
session token of a PANGAEA login as a bearer token for such datasets of
your own account; the client sends `PANGAEA_TOKEN` that way. The same 401
answers for `conditionsOfAccess: "signup required"` (`PANGAEA.997487`,
`PANGAEA.996875`, both with `isAccessibleForFree: false`) and for
unpublished records.

### Unpublished records answer the landing

The landing serves records that are not yet published with HTTP 200 and a
full JSON-LD document, minus `identifier` and `datePublished`, with
`creativeWorkStatus` set to `in review`, `validated`, or `questionable`, and
`isAccessibleForFree: false` (`PANGAEA.999231`, `PANGAEA.925226`,
`PANGAEA.971429`). Their DOI is not registered, so `doi.org` does not resolve
them. The client's `doi` property is `None` for them.

### What an embargoed dataset answers

PANGAEA uses the word moratorium, not embargo, and the sweep found no
dataset whose metadata said embargo. The closest records answer as the two
previous sections describe: a moratorium dataset answers its record with the
flag and 401 for the data, and the panmd metadata names the end date. A
signup dataset answers the same 401 with no end date in its metadata. One
record's description mentions an embargo in prose (`PANGAEA.997487`, "Embargo
bis zum 1. Oktober 2028") while its flag says `signup required`; that text
is not a field, so the client does not parse it.

## The search index

### The route is an Elasticsearch instance

`https://ws.pangaea.de/es/pangaea/panmd/_search` answers POST bodies as
Elasticsearch does; the wiki lists it as a service, and pangaeapy's
`PanQuery` uses it. Each hit carries `_id` (the PANGAEA number), `_score`,
and `_source`: denormalized fields (`URI`, `agg-author`, `agg-pubYear`,
`agg-location`, `minDateTime`, `nDataPoints`, `sp-dataStatus`,
`sp-loginOption`, `techKeyword`, `oaiSet`), the full metadata as an 18 KB
`xml` string, and `xml-thumb`, a 2 KB `md:SearchResult` document with the
citation, the extent, and technical entries (`status`, `loginOption`,
`moratoriumUntil`, `hierarchyLevel`, `collectionChilds`, `mimeType`,
`filename`). The client leaves `xml` out of `_source` and reads the thumbnail.
`agg-location` and `agg-project` are a list or a single string; the models
wrap a string into a list.

### The query grammar is Lucene, and a slash is special

The body's `query.query_string.query` is parsed by Lucene's classic parser:
`foraminifera Mg/Ca` answers 400 `Failed to parse query` with "Lexical
error ... Encountered: <EOF> after : "/Ca"", both as a `q` parameter and in
a POST body; `foraminifera "Mg/Ca"` answers 15,858 hits. Field terms work
where the field is indexed: `sp-dataStatus:4` answers 441,084 hits, the
published records; `xml-thumb:"moratoriumUntil"` answers 400 because the
field is not indexed.

### The index holds unpublished records

Of 448,844 documents on 2026-12-29, `sp-dataStatus` 4 (`published`) had
441,084, 3 (`validated`) 2,132, 2 (`in review`) 5,282, and 1
(`questionable`) 346. `sp-loginOption` 1 (`unrestricted`) had 395,233, 3
(`access rights needed`) 53,494, and 2 (`signup required`) 117. A query
without a status term returns them all; add `AND sp-dataStatus:4` to keep
the published ones.

### The window is 10,000 and the error is a 500

`size=1000` answers 1000 hits. `from=10000` with `size=1` and `size=10001`
answer HTTP 500 with `Result window is too large, from + size must be less
than or equal to: [10000]` (not a 400). The dialect sets the window cap at
10,000, so `search()` and `iterate()` stop before the request.
`hits.total` is a plain number on this index, not the `{value, relation}`
object of newer releases; the unwrapper reads both.

## The OAI-PMH provider

### Errors answer HTTP 200

`verb=NoSuchVerb` answers 200 with `<error code="badVerb"/>`; a
`GetRecord` for `oai:pangaea.de:doi:10.1594/PANGAEA.999999` answers 200 with
`<error code="idDoesNotExist">Record ... does not exist.</error>`. The
harvester is mounted with no error status and maps the codes itself.

### Prefixes, sets, and page sizes

`ListMetadataFormats` lists eight prefixes: `oai_dc`, `pan_md`, `dif`,
`iso19139`, `iso19139.iodp`, `datacite3`, `datacite4`, `dara4`. `ListSets`
answers 303 sets in one page with no resumption token: keyword sets (`citable`
with 440,748 datasets, `supplement` with 13,893, many with a few), the
geographic sets `AntarcticCircle`, `ArcticCircle`, `EMODnet`, `SOOSmap`, and
virtual sets (`authorXXX`, `piXXX`, `journalXXX`, `basisXXX`, `campaignXXX`,
`methodXXX`, `geocodeXXX`, and `query~BASE64`, the url-safe base64 of a
UTF-8 PANGAEA query). `Identify` reports `earliestDatestamp`
`2015-01-01T00:00:00Z`, granularity `YYYY-MM-DDThh:mm:ssZ`, and
`deletedRecord` `transient`. `ListIdentifiers` serves 5,000 headers a page
with a resumption token that carries `expirationDate` and `cursor`;
`ListRecords` serves 50 records a page. A `GetRecord` in `pan_md` for
`PANGAEA.996035` is 36,884 bytes and carries the `moratoriumUntil` entry
quoted above. The identifier form is `oai:pangaea.de:doi:10.1594/PANGAEA.<number>`.
