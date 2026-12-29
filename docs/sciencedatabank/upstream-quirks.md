---
title: "Science Data Bank upstream quirks"
---

# Upstream quirks

Behavior of the live Science Data Bank hosts that shapes how the client
works. The repository publishes no API document; the routes were read from
the network calls of its website (`https://www.scidb.cn`) on 2026-12-29, and
every fact below was measured on that date. The fetchpdf project measured
the same listing on 2026-11-13; where the two differ, both dates are named.
A sweep of 41 requests read the two hosts of the brief, one dataset end to
end, the misses, and the candidate public routes.

## Listing

### The route of the brief answers 404

`POST https://www.scidb.cn/api/gin-sdb-filetree/public/file/children` answers
404 with `text/plain` `404 page not found`. The website lists a folder with
`POST /api/gin-sdb-filetree/public/file/childrenFileListByPath`, the route
fetchpdf uses, and that is the route the client sends. Its body is
`{"dataSetId", "version", "path", "lastIndex", "pageSize"}`.

### The envelope carries the status, not the HTTP code

Every answer of the listing is HTTP 200. A success is
`{"code": 20000, "message": "成功", "messageEn": "Success", "data": [...]}`.
A body without `version` answered `code` 10002 (`参数有误`, a validation
message on the `Version` field) with `data: []`. The client raises
`APIError` with the code for any `code` other than 20000.

### A miss is an empty page

An unknown dataSetId, a wrong version (`V9` on a dataset with `V1` to
`V3`), and the root path `/` all answered `code` 20000 with `data: []`.
The listing cannot tell a miss from an empty folder, so `files()` returns an
empty list for both. Only a `version=None` walk whose `V1` is empty raises
`NotFoundError`.

### Pages end by length, and folders repeat the total

`pageSize 100` is honored. On a folder of 118 files, `lastIndex 0` returned
the entries with `index` 0 to 99 and `lastIndex 100` returned `index` 100 to
117. Every entry carries `parentFileCount` (118 there). The client pages
until a page holds fewer than 100 entries.

### Entries carry an md5, a size, and a full path

Every entry carries `id`, `datasetId`, `version`, `fileName`, `path`, `md5`,
`size`, `dir`, `link`, `index`, `parentFileCount`, `createTime`, and
`modifyTime`, plus `fcstr`, `suffix`, `url`, `from`, `accountId`,
`canPreview`, `canBot`, `md5ToCompute`, and `mod`, which stay in `extra`.
A file has `dir: false` and a 32-hex `md5`. A folder has `dir: true`,
`md5: ""`, `size: 0`, `fcstr: ""`, and a `path` (`/V1/07_公开数据仓库`)
that lists its children. A `link` entry points at an external resource in
`url` and has no stored file. Chinese file names arrive as they are; the
download's `Content-Disposition` percent-encodes them.

### dataSetIds are not only hex

DataCite landing URLs carried `eb551586f6154b4f9968eb4a6ad97dac`,
`OA_6d0019d3aaeb422ea89c9ed28361e628`, and the search rows carried
`DM3_a0edf91d8ea7ccde3a6f76fb6224d439` and `590917046896689152`. fetchpdf's
pattern `[0-9a-z]+` would miss two of the four; the client accepts
letters, digits, and an underscore.

### The rate limit is generous

The listing answered with `x-ratelimit-burst-capacity: 100`,
`x-ratelimit-replenish-rate: 50`, and `x-ratelimit-remaining: 99`. The client
defaults to 5 requests per second.

## Versions

DataCite wrote `version: "V3"` for `10.57760/sciencedb.018bv` on 2026-12-29
and `V1` for `sciencedb.01gqh`. fetchpdf's fixture of 2026-11-13 holds `V1`
for the same dataset, and its code also expects `1.0.0`-style values on
other records. The listing names its folders by the major version only
(`/V1`, `/V2`, `/V3`), and `listing_version` maps every spelling to it.
Older versions stay readable: `V1` and `V2` of `sciencedb.018bv` both listed
100 entries on the first page while DataCite named `V3` the current version,
and `V3` listed 116 files. The root `/` lists nothing for any version, so
the client finds the latest version by listing `V1`, `V2`, and so on.

## DOI resolution

### The repository has no public route from a DOI

`GET /api/sdb-dataset-service/dataset/details/{dataSetId}` answered
`code` 70001 `PERMISSION NO ACCESS` for a public dataset, also with the
website's `Referer` and `Origin` headers, and `code` 50001 `Data Not found`
for an unknown id. `GET /api/sdb-fileinfo-service/public/getFileInfo/{id}`
answered 70001. `POST /api/sdb-dataset-service/dataset/listNew` answered
`code` 20001 `User Not Login`. Every one is HTTP 200. The client resolves a
DOI through DataCite instead (`GET https://api.datacite.org/dois/{doi}`),
whose record holds the landing URL with the dataSetId and the version.

DataCite listed 33,417 DOIs under prefix `10.57760` on 2026-12-29.

### The 10.11922 DOIs are not at DataCite

`GET https://api.datacite.org/dois/10.11922/sciencedb.018bv` answered 404.
`GET https://api.datacite.org/prefixes/10.11922` answered 400 with
`undefined method 'uid' for an instance of Handle`, so the prefix is
registered as Handles outside DataCite. `resolve()` accepts such DOIs and
raises `NotFoundError`.

### The search route is public, but its query key is unknown

`POST /api/sdb-query-service/public/query.advance` with
`{"query": "CellularEye", "page": 1, "size": 10}` answered `code` 20000
with 10 dataset rows (`dataSetId`, `doi`, `version`, `size`, `titleEn`,
`author`, `keywords`), facet lists (`fileTypeList`, `rorList`,
`copyrightList`, `taxonomyList`), `total`, and `totalPages`. No row matched
the query, so the body's query key is another one. The client ships no
search until a request body is read from the website's search page.

## Downloads

### Three routes carry the name, one serves the bytes

`GET https://www.scidb.cn/api/sdb-download-service/download?fileId=` (the
route of the brief) answered 404 with the website's HTML page.
`GET /api/sdb-download-service/downloadFileMole?fileId=` (the route fetchpdf
builds) answered the inner tree of a `.tar.gz` as JSON, because it is the
preview route the website opens for archives, PDFs, and images. The website's
own download button links `https://china.scidb.cn/download?fileId=`, and its
`getAllUrl` route names `https://download.scidb.cn/download?fileId=` with
`path` and `fileName` beside it. Both hosts answered the bytes with
`content-disposition: attachment;filename=...` and honored `Range` (206).
The client downloads from `download.scidb.cn`.

### The declared md5 is the file's md5

`10.57760/sciencedb.01gqh` listed one file of 20,597 bytes with
`md5 37585db842aa6ed0e3d95f72dfb6d13b`. `download.scidb.cn` returned 20,597
bytes whose md5 is that value; the `ETag` was the same hex string. The
client checks the md5 after every download whose entry declares one.

## Rate and pace

The sweep sent 41 requests at most 2 per second and the example scripts 8
more; no request was refused. One full listing of `sciencedb.018bv` costs
one DataCite read and one request per 100 entries.
