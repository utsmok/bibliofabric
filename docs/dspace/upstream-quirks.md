---
title: "DSpace upstream quirks"
---

# Upstream quirks

Behavior of the live DSpace 7 REST API that shapes how the client works.
The reference is the
[DSpace 7 REST API documentation](https://dspace.lyrasis.org/use-dspace7/rest-api/).
Every fact below was measured on 2026-12-29 against
`https://dspace.mit.edu`, unless another host is named.

## `pid/find` answers a redirect, and sometimes a CAPTCHA page

`GET /server/api/pid/find?id=hdl:1721.1/179826` answered HTTP 302 with an
empty body and `Location: https://dspace.mit.edu/server/api/core/items/1bc875f2-9484-42aa-8bf3-6b9988dfb295`.
The `Location` is absolute. `ItemsResource.find` sends the first request
with `follow_redirects=False` and reads the item at `Location` itself. An
unknown handle (`hdl:1/000000000`) answered HTTP 404 with no content type
and an empty body, which raises `NotFoundError`.

One of three identical `pid/find` requests about twenty seconds apart
answered HTTP 405 with `text/html; charset=UTF-8`, 2107 bytes: an AWS WAF
"Human Verification" page served by CloudFront, which asks for a JavaScript
CAPTCHA. The other two answered 302. The same request sent with a browser
`User-Agent` was not tried against MIT. The client maps any non-JSON error
status to `APIError`, so a CAPTCHA page never reaches the models. The 405
came in a run with 0.6 seconds between requests; three later runs with one
second between requests saw none. The default pace is one per second.

`https://dash.harvard.edu` answered the same CAPTCHA page to both probes of
that day, with the default and with a browser `User-Agent`. Harvard DASH
was not reachable from this network without a browser, so the sweep ran
against MIT.

## DOIs are not persistent identifiers on every installation

The `id` parameter of `pid/find` documents handles. The five MIT items of
the sweep carry `dc.identifier.uri` (`http://hdl.handle.net/1721.1/...`)
and no `dc.identifier.doi`; their published DOIs sit in
`dc.relation.isversionof`. The DOI form of `find()` was therefore not
measured live. It sends the bare DOI and raises `NotFoundError` when the
installation does not resolve it.

## Listings page through HAL links

The bundles of an item and the bitstreams of a bundle answer one HAL page:
`_embedded` holds the records under the name of the relation (`bundles`,
`bitstreams`), `page` holds `number`, `size`, `totalPages`, and
`totalElements`, and `_links` holds the page links. The default page size is
20. A page that is not the last one carries `_links.next` and `_links.last`;
the last page carries `_links.prev` and `_links.first` and no `next`.
With `size=1` on a bundle of two bitstreams, page 0 carried `next` with
`?page=1&size=1`, and page 1 carried no `next`. The client walks `_links.next`
until a page carries none, which keeps the page size the server chose.

A listing of one page carries a `_links` object with `self` alone. There is
no top-level `totalElements`; it lives inside `page`.

## The bitstream detail equals the embedded entry

`GET /server/api/core/bitstreams/{uuid}` answered the same object as the
entry in the bundle's `bitstreams` listing (compared as parsed JSON). The
object carries `uuid`, `name`, `bundleName`, `sizeBytes`, `checkSum`
(`checkSumAlgorithm: MD5`, `value`), `sequenceId`, `metadata`, and `_links`
with `content`, `signedurl`, `bundle`, `format`, `thumbnail`, and `self`.
`handle` is `null` for every bitstream measured.

## The content route redirects to another host

`GET /server/api/core/bitstreams/{uuid}/content` answered HTTP 302 to a
signed CloudFront URL on `cf003.cdn.4science.cloud`, valid for a few
seconds: a second request to the same signed URL a minute later answered
HTTP 403. `download` follows the redirect inside the one call, through the
core `download()`, which sends each hop itself and drops every credential
header when the origin changes.

The file store gzips on the fly: with `Accept-Encoding: gzip` it answered
`content-encoding: gzip` and `transfer-encoding: chunked`; with
`Accept-Encoding: identity` it answered `content-length`. `download` sends
`identity`, so the bytes on disk are the stored bytes and a later checksum
comparison makes sense.

## The registered checksum does not always match the stored file

Bitstream `89909215-3608-4532-8b70-895d4e160566` (`Corrigendum.pdf`) on MIT
declares `sizeBytes: 157621` and `MD5 b7b367dcc465306c74412677a7d6c255`. The
file store served 101264 bytes with MD5 `4f4154f72803e552f1182c2560703dae`,
the same with `identity` and with `gzip`, and the same through the client.
The stored object was last modified on 2026-12-21. The cause is unknown;
the file may have been rewritten after the checksum was registered. This is
why `download` checks the checksum only with `verify=True`: a check on every
download would refuse a file the repository serves to its own users.

## A 404 carries a JSON body

`GET /server/api/core/items/00000000-0000-0000-0000-000000000000` answered
HTTP 404 with `application/json;charset=UTF-8` and
`{"timestamp", "status": 404, "error": "Not Found", "message": "An exception
has occurred", "path"}`. The `pid/find` 404 above carried no body at all.
Both raise `NotFoundError`.

## Handles come in more spellings than one

A handle has a dotted prefix (`1721.1/107991` at MIT) or a numeric one
(`1/10976353` at Harvard DASH). It appears as `http://hdl.handle.net/<handle>`
in `dc.identifier.uri` of some items and as `{base}/handle/<prefix>/<suffix>`
in others, on the same installation. Harvard DASH names its items by a purl
(`nrs.harvard.edu/urn-3:HUL.InstRepos:<id>`) whose host is not the
repository; the DASH handle is `1/<id>`. `split_handle` maps that purl to
`https://dash.harvard.edu` as one named mapping. A DOI parses like a handle
(`10.1038/nplants`), so the helper rules DOIs out first.
